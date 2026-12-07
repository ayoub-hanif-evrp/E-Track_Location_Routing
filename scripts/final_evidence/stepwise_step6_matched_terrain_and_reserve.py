#!/usr/bin/env python3
"""Step 6 — matched terrain robustness + reserve/q-grid diagnosis.

Phases:
  screen   — offline exposure/margin screen of 136 baseline keys + freeze inventory
  replay   — fixed-itinerary cross-profile replay (stored OPTIMAL traces under MA30/MA90)
  reopt    — matched reoptimization for frozen inventory (resumable)
  reserve  — <=4 reserve first-failure diagnostics + q-grid
  bounds   — intersection/union bounds tables from available evidence
  all      — screen → replay → reopt → reserve → bounds
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
from morocco_etruck.optimization.multiroute_adapter import (  # noqa: E402
    clone_physics_instance_for_subset,
)
from morocco_etruck.optimization.multiroute_replay import (  # noqa: E402
    continuous_replay_multiroute,
)
from evidence_reuse import attach_reuse_metadata, decide_resume  # noqa: E402
from historical_runner_policy import (  # noqa: E402
    CLASS_AUTHORITATIVE_FINGERPRINT,
    declare_runner,
    stamp_quarantine,
)

declare_runner(__file__, classification=CLASS_AUTHORITATIVE_FINGERPRINT)

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step6"
TRACES = OUT / "traces"
PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
STEP5_DIAG = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step5"
    / "AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json"
)
M2 = ROOT / "results/final_evidence/experiments/referee_2026_11_29/m2_dem_processed.csv"

PRIMARY_ODS = ("casa_agadir", "agadir_casa", "casa_marrakech")
ALT_TERRAINS = ("glo30_ma30", "glo30_ma90")
INFRA_ORDER = ("I0", "I1", "I2", "I3")
I_MAP = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}


def _load_actions(trace_path: Path) -> list[dict[str, Any]]:
    raw = json.loads(Path(trace_path).read_text(encoding="utf-8"))
    acts = raw.get("solver_action_trace_json") or []
    if isinstance(acts, str):
        try:
            acts = json.loads(acts)
        except Exception:  # noqa: BLE001
            return []
    return acts if isinstance(acts, list) else []


def _arc_ids(actions: list[dict[str, Any]]) -> set[str]:
    return {str(a.get("arc_id")) for a in actions if a.get("type") == "DRIVE" and a.get("arc_id")}


def _charge_nodes(actions: list[dict[str, Any]]) -> set[str]:
    return {str(a.get("node")) for a in actions if a.get("type") == "CHARGE" and a.get("node")}


def _installed_set(cell: Any) -> set[str]:
    if cell is None or (isinstance(cell, float) and math.isnan(cell)):
        return set()
    s = str(cell).strip()
    if not s or s.lower() == "nan":
        return set()
    return {x.strip() for x in s.split(",") if x.strip()}


def _save_trace(row: dict[str, Any], stem: str) -> str:
    TRACES.mkdir(parents=True, exist_ok=True)
    blob = {
        "solver_action_trace_json": row.get("solver_action_trace_json"),
        "status": row.get("status"),
        "solver_status": row.get("solver_status"),
        "certification_status": row.get("certification_status"),
        "physical_failure_reason": row.get("physical_failure_reason"),
        "min_soc": row.get("min_soc"),
        "terrain_profile_version": row.get("terrain_profile_version"),
        "q": row.get("q"),
        "soc_min": row.get("soc_min"),
    }
    raw = json.dumps(blob, allow_nan=False, sort_keys=True, default=str).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()[:16]
    path = TRACES / f"{stem}_{h}.json"
    path.write_bytes(raw + b"\n")
    return str(path.relative_to(ROOT)).replace("\\", "/")


def phase_screen() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(PANEL)
    df["installed_eff"] = df["installed"].fillna("").astype(str)
    fail_arcs = {"4cdd8ccfa29a6839", "de460fd517a844be", "f3860037def5a311"}
    if STEP5_DIAG.exists():
        diag = json.loads(STEP5_DIAG.read_text(encoding="utf-8"))
        for r in diag.get("rows", []):
            fv = r.get("first_violation") or {}
            if fv.get("arc_id"):
                fail_arcs.add(str(fv["arc_id"]))

    # Distinct physical keys in baseline panel
    phys = (
        df[["vehicle_key", "od_id", "soc_frac", "installed_eff", "infra_tag", "soc_registry",
            "operationally_served", "status", "certification_status", "min_soc", "soc_min",
            "trace_path", "charge_min_phys"]]
        .copy()
    )
    # Prefer one row per physical identity (vehicle/od/soc/installed)
    phys_u = phys.drop_duplicates(["vehicle_key", "od_id", "soc_frac", "installed_eff"])
    n_phys = int(len(phys_u))

    exposure_rows = []
    for r in phys_u.itertuples():
        hit: list[str] = []
        n_arcs = 0
        tp = Path(str(r.trace_path)) if pd.notna(r.trace_path) else None
        if tp is not None and tp.is_file() and bool(r.operationally_served):
            acts = _load_actions(tp)
            aids = _arc_ids(acts)
            n_arcs = len(aids)
            hit = sorted(aids & fail_arcs)
        margin_pp = None
        if pd.notna(r.min_soc) and pd.notna(r.soc_min):
            margin_pp = 100.0 * (float(r.min_soc) - float(r.soc_min))
        exposure_rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "installed_eff": r.installed_eff,
                "infra_tag": r.infra_tag,
                "soc_registry": r.soc_registry,
                "operationally_served": bool(r.operationally_served),
                "status": r.status,
                "certification_status": r.certification_status,
                "min_soc": None if pd.isna(r.min_soc) else float(r.min_soc),
                "margin_pp": margin_pp,
                "near_boundary_lt_2pp": bool(margin_pp is not None and margin_pp < 2.0),
                "near_boundary_lt_5pp": bool(margin_pp is not None and margin_pp < 5.0),
                "n_drive_arcs": n_arcs,
                "exposed_step5_fail_arcs": hit,
                "exposed": bool(hit),
            }
        )
    exp_df = pd.DataFrame(exposure_rows)
    exp_path = OUT / "STEP6_SCREENING_136KEYS.csv"
    exp_df.to_csv(exp_path, index=False, lineterminator="\n")

    exposed_ods = sorted(set(exp_df.loc[exp_df["exposed"], "od_id"].tolist()))
    expansion_ods = sorted(set(exposed_ods) - set(PRIMARY_ODS))
    # Predeclared expansion trigger: OD exposes Step-5 failing arcs outside primary ladder.
    expansion_triggers = {
        "rule": "OD exposes Step5 failing/parent arcs in a served stored itinerary",
        "triggered_ods": expansion_ods,
        "action": "include OD in optional expansion inventory; primary ladder remains mandatory",
    }

    # Primary matched inventory: all baseline physical keys on primary ODs × alt terrains
    primary = exp_df[exp_df["od_id"].isin(PRIMARY_ODS)].copy()
    inv_rows = []
    for r in primary.itertuples():
        for ver in ALT_TERRAINS:
            inv_rows.append(
                {
                    "inventory_id": f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.installed_eff or 'none'}|{ver}",
                    "phase": "primary_matched_reopt",
                    "vehicle_key": r.vehicle_key,
                    "od_id": r.od_id,
                    "soc_frac": float(r.soc_frac),
                    "soc_registry": r.soc_registry,
                    "installed": r.installed_eff,
                    "infra_tag_representative": r.infra_tag,
                    "terrain_profile_version": ver,
                    "baseline_served": bool(r.operationally_served),
                    "baseline_exposed": bool(r.exposed),
                    "baseline_margin_pp": r.margin_pp,
                    "priority": 1 if r.exposed or (r.margin_pp is not None and r.margin_pp < 5) else 2,
                }
            )
    # Optional expansion inventory (predeclared, not auto-executed beyond documentation)
    for r in exp_df[exp_df["od_id"].isin(expansion_ods)].itertuples():
        for ver in ALT_TERRAINS:
            inv_rows.append(
                {
                    "inventory_id": f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.installed_eff or 'none'}|{ver}",
                    "phase": "expansion_triggered_reopt",
                    "vehicle_key": r.vehicle_key,
                    "od_id": r.od_id,
                    "soc_frac": float(r.soc_frac),
                    "soc_registry": r.soc_registry,
                    "installed": r.installed_eff,
                    "infra_tag_representative": r.infra_tag,
                    "terrain_profile_version": ver,
                    "baseline_served": bool(r.operationally_served),
                    "baseline_exposed": bool(r.exposed),
                    "baseline_margin_pp": r.margin_pp,
                    "priority": 3,
                }
            )

    inv_df = pd.DataFrame(inv_rows).drop_duplicates(["inventory_id"])
    inv_path = OUT / "STEP6_MATCHED_PANEL_INVENTORY.csv"
    inv_df.to_csv(inv_path, index=False, lineterminator="\n")

    # Fixed-itinerary replay inventory: served primary OD keys only
    replay_src = primary[primary["operationally_served"] == True]  # noqa: E712
    replay_rows = []
    for r in replay_src.itertuples():
        for ver in ALT_TERRAINS:
            replay_rows.append(
                {
                    "replay_id": f"replay|{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.installed_eff or 'none'}|{ver}",
                    "vehicle_key": r.vehicle_key,
                    "od_id": r.od_id,
                    "soc_frac": float(r.soc_frac),
                    "installed": r.installed_eff,
                    "terrain_profile_version": ver,
                    "stored_trace_path": None,  # filled from panel join below
                }
            )
    # attach a concrete stored trace path from panel
    served_panel = df[(df["operationally_served"] == True) & (df["od_id"].isin(PRIMARY_ODS))]
    trace_map = {
        (r.vehicle_key, r.od_id, float(r.soc_frac), str(r.installed_eff)): str(r.trace_path)
        for r in served_panel.itertuples()
    }
    for rr in replay_rows:
        rr["stored_trace_path"] = trace_map.get(
            (rr["vehicle_key"], rr["od_id"], float(rr["soc_frac"]), str(rr["installed"]))
        )
    replay_df = pd.DataFrame(replay_rows).drop_duplicates(["replay_id"])
    replay_path = OUT / "STEP6_FIXED_ITINERARY_REPLAY_INVENTORY.csv"
    replay_df.to_csv(replay_path, index=False, lineterminator="\n")

    # Reserve diagnosis inventory (predeclared <=4 keys)
    reserve_keys = [
        {"vehicle_key": "eactros_600", "od_id": "casa_agadir", "soc_frac": 0.5, "installed": "y_benguerir_ca", "why": "stressed approach near 15% discrete floor"},
        {"vehicle_key": "eactros_600", "od_id": "casa_marrakech", "soc_frac": 0.5, "installed": "y_benguerir_ca", "why": "historical physical approach SOC below 15%"},
        {"vehicle_key": "volvo_475", "od_id": "casa_agadir", "soc_frac": 0.8, "installed": "y_benguerir_ca", "why": "only R-T34 success at 15% reserve"},
        {"vehicle_key": "volvo_475", "od_id": "marrakech_agadir", "soc_frac": 0.8, "installed": "", "why": "min SOC ~14.5% at 10% reserve"},
    ]
    reserve_path = OUT / "STEP6_RESERVE_DIAGNOSIS_INVENTORY.json"
    reserve_path.write_text(json.dumps({"max_keys": 4, "keys": reserve_keys}, indent=2) + "\n", encoding="utf-8")

    n_infra_tagged = int(
        df[["vehicle_key", "od_id", "soc_frac", "infra_tag"]].drop_duplicates().shape[0]
    )
    summary = {
        "n_baseline_panel_rows": int(len(df)),
        "n_distinct_infra_tagged_keys_baseline_136": n_infra_tagged,
        "n_distinct_installed_deduped_physical_keys": n_phys,
        "n_primary_physical_keys_installed_deduped": int(
            primary.drop_duplicates(["vehicle_key", "od_id", "soc_frac", "installed_eff"]).shape[0]
        ),
        "n_primary_reopt_cells": int(inv_df[inv_df["phase"] == "primary_matched_reopt"].shape[0]),
        "n_expansion_reopt_cells": int(inv_df[inv_df["phase"] == "expansion_triggered_reopt"].shape[0]),
        "n_fixed_itinerary_replays": int(len(replay_df)),
        "exposed_ods": exposed_ods,
        "expansion_triggers": expansion_triggers,
        "dedupe_note": "Reopt inventory dedupes I1/I2/I3 when installed_effective identical; baseline 136 counts infra_tag labels",
        "artifacts": {
            "screening_csv": str(exp_path.relative_to(ROOT)).replace("\\", "/"),
            "inventory_csv": str(inv_path.relative_to(ROOT)).replace("\\", "/"),
            "replay_inventory_csv": str(replay_path.relative_to(ROOT)).replace("\\", "/"),
            "reserve_inventory_json": str(reserve_path.relative_to(ROOT)).replace("\\", "/"),
        },
        "budget_note": "Standard 300s/1e6 expansions; one escalation <=600s/5e6 per unresolved material key",
    }
    (OUT / "STEP6_SCREENING_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return summary


def phase_replay() -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = pd.read_csv(OUT / "STEP6_FIXED_ITINERARY_REPLAY_INVENTORY.csv")
    out_path = OUT / "STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv"
    rows: list[dict[str, Any]] = []
    done = set()
    if out_path.exists():
        old = pd.read_csv(out_path)
        rows = old.to_dict(orient="records")
        done = {str(r.get("replay_id")) for r in rows}

    # Cache prepared contexts by (vehicle, od, soc, terrain)
    prep_cache: dict[tuple, Any] = {}
    for r in inv.itertuples():
        rid = str(r.replay_id)
        if rid in done:
            print(f"[replay] skip {rid}", flush=True)
            continue
        print(f"[replay] {rid}", flush=True)
        if not r.stored_trace_path or not Path(str(r.stored_trace_path)).is_file():
            rows.append({"replay_id": rid, "replay_ok": False, "replay_reason": "missing_stored_trace"})
            pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
            continue
        actions = _load_actions(Path(str(r.stored_trace_path)))
        key = (str(r.vehicle_key), str(r.od_id), float(r.soc_frac), str(r.terrain_profile_version))
        if key not in prep_cache:
            prep_cache[key] = prepare_mission(
                vehicle_key=str(r.vehicle_key),
                od_id=str(r.od_id),
                payload=5300.0,
                soc=float(r.soc_frac),
                q=2,
                time_step_min=2,
                apply_taper=True,
                speed_patch=True,
                refrigeration_on=True,
                weather_id="cool",
                soc_min=0.1,
                terrain_profile_version=str(r.terrain_profile_version),
                weather_points_mode="pilot",
            )
        pack = prep_cache[key]
        mid = pack["meta"]["mission_id"]
        ctx = pack["context"]["prepared"][mid].ctx
        tmpl = pack["context"]["prepared"][mid].template
        charge_nodes = _charge_nodes(actions)
        # If itinerary had no charge, keep empty active set.
        inst = clone_physics_instance_for_subset(
            tmpl, active_stations=set(charge_nodes), name=f"s6_replay_{rid}"
        )
        crep, extras = continuous_replay_multiroute(ctx, inst, actions, emit_trace=True)
        first = None
        for i, a in enumerate(extras.action_trace or []):
            if a.get("violation") is not None:
                first = {"i": i, "arc_id": a.get("arc_id"), "violation": a.get("violation")}
                break
        row = {
            "replay_id": rid,
            "vehicle_key": r.vehicle_key,
            "od_id": r.od_id,
            "soc_frac": float(r.soc_frac),
            "installed": r.installed,
            "terrain_profile_version": r.terrain_profile_version,
            "stored_trace_path": r.stored_trace_path,
            "replay_ok": bool(crep.ok),
            "replay_reason": crep.reason,
            "min_soc": extras.min_soc,
            "arrival_soc": extras.arrival_soc,
            "first_violation": json.dumps(first, allow_nan=False) if first else None,
            "E_traction_kwh": extras.E_traction_kwh,
            "E_regen_credit_kwh": extras.E_regen_credit_kwh,
            "E_aux_drive_kwh": extras.E_aux_drive_kwh,
            "E_refrig_drive_kwh": extras.E_refrig_drive_kwh,
        }
        print(
            f"  -> ok={row['replay_ok']} reason={row['replay_reason']} min_soc={row['min_soc']}",
            flush=True,
        )
        rows.append(row)
        done.add(rid)
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
    return pd.DataFrame(rows)


def phase_reopt(*, include_expansion: bool = False, limit: int | None = None) -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = pd.read_csv(OUT / "STEP6_MATCHED_PANEL_INVENTORY.csv")
    if not include_expansion:
        inv = inv[inv["phase"] == "primary_matched_reopt"]
    inv = inv.sort_values(["priority", "od_id", "vehicle_key", "soc_frac", "terrain_profile_version"])
    if limit is not None:
        inv = inv.head(int(limit))

    out_path = OUT / "STEP6_MATCHED_TERRAIN_REOPT.csv"
    rows: list[dict[str, Any]] = []
    done = set()
    if out_path.exists():
        old = pd.read_csv(out_path)
        rows = old.to_dict(orient="records")
        done = {str(r.get("inventory_id")) for r in rows}

    for r in inv.itertuples():
        iid = str(r.inventory_id)
        if iid in done:
            print(f"[reopt] skip {iid}", flush=True)
            continue
        print(f"[reopt] {iid}", flush=True)
        installed = _installed_set(r.installed)
        pack = prepare_mission(
            vehicle_key=str(r.vehicle_key),
            od_id=str(r.od_id),
            payload=5300.0,
            soc=float(r.soc_frac),
            q=2,
            time_step_min=2,
            apply_taper=True,
            speed_patch=True,
            refrigeration_on=True,
            weather_id="cool",
            soc_min=0.1,
            terrain_profile_version=str(r.terrain_profile_version),
            weather_points_mode="pilot",
        )
        row = evaluate_prepared(
            pack,
            installed=installed,
            max_seconds=300.0,
            max_expansions=1_000_000,
            include_energy_only=False,
        )
        row["inventory_id"] = iid
        row["phase"] = r.phase
        row["vehicle_key"] = r.vehicle_key
        row["od_id"] = r.od_id
        row["soc_frac"] = float(r.soc_frac)
        row["installed"] = r.installed
        row["terrain_profile_version"] = r.terrain_profile_version
        row["baseline_served"] = bool(r.baseline_served)
        row["priority"] = int(r.priority)
        installed_label = str(r.installed) if pd.notna(r.installed) and str(r.installed).strip() else "none"
        stem = (
            f"s6_{r.vehicle_key}_{r.od_id}_s{int(round(100*float(r.soc_frac)))}"
            f"_{r.terrain_profile_version}_{installed_label.replace(',', '-')}"
        )
        row["trace_path"] = _save_trace(row, stem)
        for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
            row.pop(k, None)
        print(
            f"  -> solver={row.get('solver_status')} cert={row.get('certification_status')} "
            f"served={row.get('operationally_served')} min_soc={row.get('min_soc')} "
            f"reason={row.get('physical_failure_reason')}",
            flush=True,
        )
        rows.append(row)
        done.add(iid)
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
    return pd.DataFrame(rows)


def phase_reserve() -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = json.loads((OUT / "STEP6_RESERVE_DIAGNOSIS_INVENTORY.json").read_text(encoding="utf-8"))
    out_path = OUT / "STEP6_RESERVE_FIRST_FAILURE.csv"
    rows: list[dict[str, Any]] = []
    prev_by_id: dict[str, dict[str, Any]] = {}
    if out_path.exists():
        old = pd.read_csv(out_path)
        rows = old.to_dict(orient="records")
        prev_by_id = {str(r.get("case_id")): r for r in rows}

    # Find stored OPTIMAL traces for fixed-itinerary 15% replay
    panel = pd.read_csv(PANEL)
    panel["installed_eff"] = panel["installed"].fillna("").astype(str)

    for key in inv["keys"]:
        for q in (2, 1):
            for mode in ("reopt_15pct", "fixed_replay_15pct"):
                case_id = (
                    f"{key['vehicle_key']}|{key['od_id']}|{key['soc_frac']}|"
                    f"{key['installed'] or 'none'}|q{q}|{mode}"
                )
                print(f"[reserve] {case_id}", flush=True)
                installed = _installed_set(key.get("installed"))
                pack = prepare_mission(
                    vehicle_key=str(key["vehicle_key"]),
                    od_id=str(key["od_id"]),
                    payload=5300.0,
                    soc=float(key["soc_frac"]),
                    q=int(q),
                    time_step_min=2,
                    apply_taper=True,
                    speed_patch=True,
                    refrigeration_on=True,
                    weather_id="cool",
                    soc_min=0.15,
                    terrain_profile_version="stored",
                    weather_points_mode="pilot",
                )
                run_identity = {
                    "identity_schema_version": "closeout-a3-v1",
                    "run_identity_sha256": pack["meta"].get("preparation_fingerprint_sha256"),
                    "physical_preparation": {
                        "identity_sha256": pack["meta"].get("preparation_fingerprint_sha256")
                    },
                    "infrastructure_optimization": {
                        "identity_sha256": hashlib.sha256(
                            json.dumps(sorted(installed), sort_keys=True).encode("utf-8")
                        ).hexdigest()
                    },
                }
                prev = prev_by_id.get(case_id)
                action = decide_resume(
                    prev,
                    required_run_identity_sha256=run_identity["run_identity_sha256"],
                )
                if action == "reuse":
                    print(f"[reserve] fingerprint-reuse {case_id}", flush=True)
                    continue
                if action == "quarantine_incomplete_provenance" and prev is not None:
                    qrow = stamp_quarantine(
                        dict(prev),
                        reason="missing_or_mismatched_run_identity_for_case_id_resume",
                    )
                    for i, r in enumerate(rows):
                        if str(r.get("case_id")) == case_id:
                            rows[i] = qrow
                            break
                    prev_by_id[case_id] = qrow
                    pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
                    print(f"[reserve] quarantine {case_id}", flush=True)
                    continue
                if mode == "reopt_15pct":
                    row = evaluate_prepared(
                        pack,
                        installed=installed,
                        max_seconds=300.0,
                        max_expansions=1_000_000,
                        include_energy_only=False,
                    )
                    stem = f"s6_reserve_{key['vehicle_key']}_{key['od_id']}_q{q}_reopt15"
                    row["trace_path"] = _save_trace(row, stem)
                    for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
                        row.pop(k, None)
                    row.update(
                        {
                            "case_id": case_id,
                            "mode": mode,
                            "q": q,
                            "soc_min_requested": 0.15,
                            "vehicle_key": key["vehicle_key"],
                            "od_id": key["od_id"],
                            "soc_frac": key["soc_frac"],
                            "installed": key.get("installed") or "",
                            "why": key.get("why"),
                        }
                    )
                    row = attach_reuse_metadata(row, run_identity=run_identity)
                    row["authoritative_admission"] = True
                    row["provenance_status"] = "resolved"
                else:
                    # Fixed itinerary from baseline 10% OPTIMAL if available
                    match = panel[
                        (panel["vehicle_key"] == key["vehicle_key"])
                        & (panel["od_id"] == key["od_id"])
                        & (panel["soc_frac"] == float(key["soc_frac"]))
                        & (panel["installed_eff"] == str(key.get("installed") or ""))
                        & (panel["operationally_served"] == True)  # noqa: E712
                    ]
                    if match.empty:
                        row = {
                            "case_id": case_id,
                            "mode": mode,
                            "q": q,
                            "replay_ok": False,
                            "replay_reason": "no_baseline_served_trace",
                            "vehicle_key": key["vehicle_key"],
                            "od_id": key["od_id"],
                            "soc_frac": key["soc_frac"],
                            "installed": key.get("installed") or "",
                            "why": key.get("why"),
                        }
                    else:
                        tp = Path(str(match.iloc[0]["trace_path"]))
                        actions = _load_actions(tp)
                        mid = pack["meta"]["mission_id"]
                        ctx = pack["context"]["prepared"][mid].ctx
                        tmpl = pack["context"]["prepared"][mid].template
                        inst = clone_physics_instance_for_subset(
                            tmpl,
                            active_stations=_charge_nodes(actions),
                            name=f"s6_reserve_replay_{case_id}",
                        )
                        crep, extras = continuous_replay_multiroute(
                            ctx, inst, actions, emit_trace=True
                        )
                        first = None
                        for i, a in enumerate(extras.action_trace or []):
                            if a.get("violation") is not None:
                                first = {
                                    "i": i,
                                    "arc_id": a.get("arc_id"),
                                    "violation": a.get("violation"),
                                    "soc_before": a.get("soc_before"),
                                    "soc_after": a.get("soc_after"),
                                }
                                break
                        row = {
                            "case_id": case_id,
                            "mode": mode,
                            "q": q,
                            "soc_min_requested": 0.15,
                            "vehicle_key": key["vehicle_key"],
                            "od_id": key["od_id"],
                            "soc_frac": key["soc_frac"],
                            "installed": key.get("installed") or "",
                            "why": key.get("why"),
                            "stored_trace_path": str(tp).replace("\\", "/"),
                            "replay_ok": bool(crep.ok),
                            "replay_reason": crep.reason,
                            "min_soc": extras.min_soc,
                            "arrival_soc": extras.arrival_soc,
                            "first_violation": json.dumps(first, allow_nan=False) if first else None,
                        }
                    row = attach_reuse_metadata(row, run_identity=run_identity)
                    row["authoritative_admission"] = True
                    row["provenance_status"] = "resolved"
                print(
                    f"  -> mode={mode} q={q} status={row.get('status') or row.get('replay_reason')} "
                    f"served={row.get('operationally_served')} replay_ok={row.get('replay_ok')}",
                    flush=True,
                )
                rows = [r for r in rows if str(r.get("case_id")) != case_id]
                rows.append(row)
                prev_by_id[case_id] = row
                pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
    return pd.DataFrame(rows)


def phase_bounds() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    # Combine historical M2 + new reopt if present
    frames = []
    if M2.exists():
        m2 = pd.read_csv(M2)
        m2["source"] = "m2_dem_processed_historical"
        frames.append(m2)
    reopt_path = OUT / "STEP6_MATCHED_TERRAIN_REOPT.csv"
    if reopt_path.exists():
        rr = pd.read_csv(reopt_path)
        rr["source"] = "step6_matched_reopt"
        frames.append(rr)
    replay_path = OUT / "STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv"
    replay = pd.read_csv(replay_path) if replay_path.exists() else pd.DataFrame()

    if not frames:
        out = {"error": "no reopt/m2 evidence yet"}
        (OUT / "STEP6_ROBUSTNESS_BOUNDS.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        return out

    allr = pd.concat(frames, ignore_index=True, sort=False)
    # Normalize served flag
    if "operationally_served" not in allr.columns:
        allr["operationally_served"] = (
            (allr.get("status") == "OPTIMAL")
            & (allr.get("physical_replay_valid") == True)  # noqa: E712
        )
    allr["installed_eff"] = allr["installed"].fillna("").astype(str)
    allr["soc_frac"] = allr["soc_frac"].astype(float)

    # Restrict to primary ODs for matched bounds
    allr = allr[allr["od_id"].isin(PRIMARY_ODS)].copy()

    # Physical key without terrain
    def pk(r):
        return f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.installed_eff}"

    # For each physical key, collect terrain outcomes
    by_key: dict[str, dict[str, Any]] = {}
    for r in allr.itertuples():
        k = pk(r)
        by_key.setdefault(
            k,
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "installed": r.installed_eff,
                "terrains": {},
            },
        )
        ver = str(getattr(r, "terrain_profile_version", "stored"))
        served = bool(getattr(r, "operationally_served", False))
        status = str(getattr(r, "status", ""))
        by_key[k]["terrains"][ver] = {
            "operationally_served": served,
            "status": status,
            "certification_status": getattr(r, "certification_status", None),
            "min_soc": None if pd.isna(getattr(r, "min_soc", float("nan"))) else float(r.min_soc),
            "source": getattr(r, "source", None),
        }

    rows = []
    for k, v in by_key.items():
        ters = v["terrains"]
        tested = [t for t in ("stored",) + ALT_TERRAINS if t in ters]
        served_set = {t for t in tested if ters[t].get("operationally_served")}
        infeas_set = {
            t
            for t in tested
            if str(ters[t].get("status")) == "INFEASIBLE"
            or str(ters[t].get("certification_status")) == "restricted_discrete_infeasible"
        }
        unresolved = {
            t
            for t in tested
            if t not in served_set and t not in infeas_set
        }
        # Robust intersection over tested alt+stored when all three present
        all_three = set(("stored",) + ALT_TERRAINS).issubset(ters.keys())
        intersection = bool(all_three and served_set.issuperset(("stored",) + ALT_TERRAINS))
        union = bool(served_set)
        rows.append(
            {
                "physical_key": k,
                **{kk: v[kk] for kk in ("vehicle_key", "od_id", "soc_frac", "installed")},
                "terrains_tested": ",".join(sorted(tested)),
                "served_terrains": ",".join(sorted(served_set)),
                "infeasible_terrains": ",".join(sorted(infeas_set)),
                "unresolved_terrains": ",".join(sorted(unresolved)),
                "robust_intersection_verified": intersection,
                "union_at_least_one_verified": union,
                "possible_intersection_excludes_any_infeasible": (
                    False if infeas_set else (True if all_three else None)
                ),
                "transition": (
                    "1→0"
                    if ("stored" in served_set and (set(ALT_TERRAINS) & infeas_set))
                    else (
                        "0→1"
                        if ("stored" in infeas_set and (set(ALT_TERRAINS) & served_set))
                        else (
                            "no_change_feasible"
                            if intersection
                            else (
                                "no_change_infeasible"
                                if set(ALT_TERRAINS).issubset(infeas_set) and "stored" in infeas_set
                                else "partial_or_unresolved"
                            )
                        )
                    )
                ),
            }
        )
    bounds_df = pd.DataFrame(rows)
    bounds_csv = OUT / "STEP6_ROBUSTNESS_BOUNDS.csv"
    bounds_df.to_csv(bounds_csv, index=False, lineterminator="\n")

    # Fixed-itinerary summary
    replay_summary = {}
    if not replay.empty:
        replay_summary = {
            "n": int(len(replay)),
            "n_ok": int(replay["replay_ok"].fillna(False).astype(bool).sum()),
            "n_fail": int((~replay["replay_ok"].fillna(False).astype(bool)).sum()),
            "fail_reasons": replay.loc[~replay["replay_ok"].fillna(False).astype(bool), "replay_reason"]
            .value_counts(dropna=False)
            .to_dict(),
        }

    summary = {
        "semantics": {
            "robust_intersection_verified": "served under every tested terrain including stored/MA30/MA90 when all present",
            "union_at_least_one_verified": "served under at least one tested terrain",
            "possible_intersection_excludes_any_infeasible": "False if restricted-infeasible in any tested terrain; True only if all three terrains present and none infeasible",
            "scope": "restricted discrete model + verified physical witnesses; no national extrapolation",
        },
        "n_physical_keys_scored": int(len(bounds_df)),
        "n_robust_intersection_verified": int(bounds_df["robust_intersection_verified"].sum()) if len(bounds_df) else 0,
        "n_union_verified": int(bounds_df["union_at_least_one_verified"].sum()) if len(bounds_df) else 0,
        "transitions": bounds_df["transition"].value_counts().to_dict() if len(bounds_df) else {},
        "fixed_itinerary_replay": replay_summary,
        "artifacts": {
            "bounds_csv": str(bounds_csv.relative_to(ROOT)).replace("\\", "/"),
        },
    }
    (OUT / "STEP6_ROBUSTNESS_BOUNDS.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "phase",
        choices=["screen", "replay", "reopt", "reserve", "bounds", "all"],
        nargs="?",
        default="screen",
    )
    ap.add_argument("--include-expansion", action="store_true")
    ap.add_argument("--limit", type=int, default=None, help="Limit reopt cells (debug/budget)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    if args.phase in ("screen", "all"):
        phase_screen()
    if args.phase in ("replay", "all"):
        phase_replay()
    if args.phase in ("reopt", "all"):
        phase_reopt(include_expansion=bool(args.include_expansion), limit=args.limit)
    if args.phase in ("reserve", "all"):
        phase_reserve()
    if args.phase in ("bounds", "all"):
        phase_bounds()
    print("STEP6 DONE", args.phase, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
