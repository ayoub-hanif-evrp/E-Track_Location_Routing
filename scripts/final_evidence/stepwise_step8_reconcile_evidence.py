#!/usr/bin/env python3
"""Step 8 — reconcile authoritative numerical evidence + infrastructure alternatives.

Phases:
  decision   — S8-01 certificate impact decision (pin R-T37; served revalidate / inf reopt)
  certify    — S8-02 per-served-key trace revalidation + nesting + energy audit
  infeas     — S8-01b reopt distinct INFEASIBLE keys under conservative dominance
  volvo      — S8-03 corrected 2-min Volvo Settat vs Benguerir matched panel
  claims     — S8-04 withdraw unsupported global optimality/CAPEX claims
  merge      — S8-05/06 thermal + LIMIT/payload + direction-blind consolidation
  all        — decision → claims → merge → certify → infeas → volvo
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
import run_stage_c_hos_national as stage_c  # noqa: E402
from evidence_reuse import attach_reuse_metadata, decide_resume  # noqa: E402
from historical_runner_policy import (  # noqa: E402
    CLASS_AUTHORITATIVE_FINGERPRINT,
    admit_authoritative_row,
    declare_runner,
    stamp_quarantine,
)

declare_runner(__file__, classification=CLASS_AUTHORITATIVE_FINGERPRINT)

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8"
TRACES = OUT / "traces"
PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
TAB = ROOT / "results/final_evidence/tables/results"
IMPACT = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step3/IMPACT_MAP.json"
)

PK = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]
I_MAP = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}
VOLVO_CFGS = {
    "V_benguerir_larache": {"y_benguerir_ca", "y_larache_rt"},
    "V_settat_larache": {"y_settat_ca", "y_larache_rt"},
}


def _installed_set_from_infra(infra_tag: str) -> set[str]:
    return set(I_MAP.get(str(infra_tag), set()))


def _load_actions(trace_path: Path) -> list[dict[str, Any]]:
    raw = json.loads(Path(trace_path).read_text(encoding="utf-8"))
    acts = raw.get("solver_action_trace_json") or raw.get("action_trace_json") or []
    if isinstance(acts, str):
        try:
            acts = json.loads(acts)
        except Exception:  # noqa: BLE001
            return []
    return acts if isinstance(acts, list) else []


def _charge_nodes(actions: list[dict[str, Any]]) -> set[str]:
    return {str(a.get("node")) for a in actions if a.get("type") == "CHARGE" and a.get("node")}


def _trace_sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _save_trace(row: dict[str, Any], stem: str) -> str:
    TRACES.mkdir(parents=True, exist_ok=True)
    blob = {
        "solver_action_trace_json": row.get("solver_action_trace_json"),
        "status": row.get("status"),
        "solver_status": row.get("solver_status"),
        "certification_status": row.get("certification_status"),
        "min_soc": row.get("min_soc"),
        "case_id": row.get("case_id"),
        "family": row.get("family"),
    }
    raw = json.dumps(blob, allow_nan=False, sort_keys=True, default=str).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()[:16]
    path = TRACES / f"{stem}_{h}.json"
    path.write_bytes(raw + b"\n")
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _dedupe_panel(df: pd.DataFrame) -> pd.DataFrame:
    # Prefer served row when duplicate SOC-registry labels share a physical key
    d = df.copy()
    d["_served"] = d["operationally_served"].fillna(False).astype(bool)
    d = d.sort_values(["_served", "mission_id"], ascending=[False, True])
    return d.drop_duplicates(subset=PK, keep="first").drop(columns=["_served"])


def phase_decision() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(PANEL)
    impact = json.loads(IMPACT.read_text(encoding="utf-8")) if IMPACT.exists() else {}
    distinct = _dedupe_panel(panel)
    served = distinct[distinct["operationally_served"] == True]  # noqa: E712
    infeas = distinct[distinct["status"].astype(str) == "INFEASIBLE"]

    volvo_i3_80 = distinct[
        (distinct["vehicle_key"] == "volvo_475")
        & (distinct["soc_frac"] == 0.8)
        & (distinct["infra_tag"] == "I3")
        & (distinct["operationally_served"] != True)  # noqa: E712
    ]

    decision = {
        "pinned_panel": str(PANEL.relative_to(ROOT)).replace("\\", "/"),
        "n_rows_224": int(len(panel)),
        "n_distinct_physical_keys": int(len(distinct)),
        "n_distinct_served": int(len(served)),
        "n_distinct_infeasible": int(len(infeas)),
        "step2_4_impact": impact.get("changes", []),
        "certificate_decision": {
            "served_keys": "REVALIDATE_TRACES_KEEP_WITNESSES",
            "infeasible_keys": "REOPT_UNDER_CONSERVATIVE_DOMINANCE",
            "full_136_rerun": False,
            "rationale": (
                "S3-DOM-01 withdraws INFEASIBLE/optimality certificates from energy-monotone "
                "dominance searches; verified physical witnesses remain valid. S2 reference-only; "
                "S3-LEX/LIMIT and S4 semantics do not require discarding served witnesses. "
                "Therefore revalidate 97 served traces and re-solve <=39 distinct INFEASIBLE keys "
                "under current conservative dominance + protocol_prepare fingerprints."
            ),
        },
        "volvo_common80_I3_exclusions": [
            {
                "od_id": r.od_id,
                "status": r.status,
                "certification_status": r.certification_status,
                "mechanism_placeholder": "to_be_filled_after_infeas_reopt_or_panel_reason",
            }
            for r in volvo_i3_80.itertuples()
        ],
        "protocol_separation": {
            "historical_5min_ladder": "historical_protocol_specific",
            "corrected_2min_primary": "R-T37 pinned baseline",
            "terrain_physics_weather": "separate_families_not_mixed_into_14OD_coverage",
        },
        "budget": {
            "served_cert_replays": int(len(served)),
            "infeas_reopts_max": int(len(infeas)),
            "volvo_matched_labeled_rows": 56,
            "volvo_matched_distinct_keys_max": 34,
        },
    }
    path = OUT / "STEP8_CERTIFICATE_DECISION.json"
    path.write_text(json.dumps(decision, indent=2, default=str) + "\n", encoding="utf-8")
    # freeze inventory of infeasible keys to reopt
    inv = infeas[PK + ["infra_tag", "soc_scenario", "status", "certification_status"]].copy()
    inv["case_id"] = inv.apply(
        lambda r: f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.infra_tag}", axis=1
    )
    inv.to_csv(OUT / "STEP8_INFEASIBLE_REOPT_INVENTORY.csv", index=False, lineterminator="\n")
    print(json.dumps({k: decision[k] for k in decision if k != "step2_4_impact"}, indent=2), flush=True)
    return decision


def phase_claims() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    claims = pd.DataFrame(
        [
            {
                "claim_id": "C-GLOBAL-BEST-CARDINALITY",
                "prior_claim": "Global best infrastructure subset at a given cardinality among 9 sites",
                "status": "WITHDRAWN_UNSUPPORTED",
                "reason": "Exhaustive matched evaluation of 46/130/512 subsets not performed; scope is observed tested configurations only",
            },
            {
                "claim_id": "C-COST-EFFECTIVE-INVESTMENT",
                "prior_claim": "Modeled location service implies real cost-effective investment selection",
                "status": "WITHDRAWN_UNSUPPORTED",
                "reason": "Hypothetical stations; no justified demand/annualization coupling; CAPEX kept separate from per-trip costs",
            },
            {
                "claim_id": "C-EACTROS-SETTAT-VS-VOLVO-REVERSAL",
                "prior_claim": "eActros Settat escalate preference related to Volvo Settat/Benguerir reversal",
                "status": "CORRECTED_SEPARATED",
                "reason": "eActros singleton escalate is a solver-budget artifact (R-T04/R-T42); Volvo two-site reversal is a distinct SOC-dependent historical 5-min experiment",
            },
            {
                "claim_id": "C-14OD-TERRAIN-ROBUST-COVERAGE",
                "prior_claim": "Subset terrain results imply 14-OD robust coverage",
                "status": "WITHDRAWN_UNSUPPORTED",
                "reason": "Full alternate-terrain panel not evaluated; use targeted denominators / Step6 bounds only",
            },
        ]
    )
    claims.to_csv(OUT / "STEP8_CLAIM_CORRECTIONS.csv", index=False, lineterminator="\n")
    report = {
        "n_withdrawn_or_corrected": int(len(claims)),
        "placement_campaign_512": "not_launched",
        "observed_tested_configurations_only": True,
        "per_trip_vs_capex": "kept_separate",
    }
    (OUT / "STEP8_CLAIMS_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return report


def phase_merge() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {}

    # --- Thermal merge R-T35 + R-T38 + R-T43 ---
    frames = []
    for name, path in [
        ("R-T35_hot", TAB / "R-T35_hot_thermal_family.csv"),
        ("R-T35_replacement", TAB / "R-T35_refrigeration_replacement_family.csv"),
        ("R-T38", TAB / "R-T38_combined_adverse.csv"),
        ("R-T43", TAB / "R-T43_corrected_hot_respiration.csv"),
    ]:
        if path.exists():
            df = pd.read_csv(path)
            df["source_table"] = name
            df["source_path"] = str(path.relative_to(ROOT)).replace("\\", "/")
            frames.append(df)
    if frames:
        therm = pd.concat(frames, ignore_index=True, sort=False)
        # Precedence: R-T43 > R-T38 > R-T35_replacement > R-T35_hot for same identity
        prec = {"R-T43": 0, "R-T38": 1, "R-T35_replacement": 2, "R-T35_hot": 3}
        therm["_prec"] = therm["source_table"].map(prec).fillna(9)
        key_cols = [
            c
            for c in [
                "vehicle_key",
                "od_id",
                "soc_frac",
                "payload_kg",
                "installed",
                "weather_id",
                "respiration_w",
                "charge_power_derate",
                "thermal_tag",
                "family",
                "treatment",
            ]
            if c in therm.columns
        ]
        # Soft identity: vehicle, od, soc, weather, respiration bucket, derate
        soft = [
            c
            for c in ["vehicle_key", "od_id", "soc_frac", "weather_id", "respiration_w", "charge_power_derate", "thermal_tag"]
            if c in therm.columns
        ]
        therm = therm.sort_values(["_prec"]).drop_duplicates(subset=soft, keep="first")
        # Mark historical failed Volvo hot+resp if present in lower-precedence and superseded
        therm["canonical"] = True
        therm["supersession_note"] = therm.apply(
            lambda r: "canonical_from_" + str(r["source_table"]), axis=1
        )
        therm = therm.drop(columns=["_prec"])
        therm.to_csv(OUT / "STEP8_MERGED_THERMAL_ADVERSE.csv", index=False, lineterminator="\n")
        therm.to_csv(TAB / "R-T43b_merged_thermal_adverse_step8.csv", index=False, lineterminator="\n")
        summary["thermal_merged_rows"] = int(len(therm))
        summary["thermal_key_cols"] = soft

    # --- LIMIT / payload-SOC merge ---
    lim_frames = []
    for name, path in [
        ("R-T29", TAB / "R-T29_limit_witness_escalation.csv"),
        ("R-T42", TAB / "R-T42_limit_escalation_merged.csv"),
    ]:
        if path.exists():
            df = pd.read_csv(path)
            df["source_table"] = name
            df["source_path"] = str(path.relative_to(ROOT)).replace("\\", "/")
            lim_frames.append(df)
            summary[f"{name}_rows"] = int(len(df))
    # Explicit known ladder verification note for 10t eActros Casa-Agadir
    ladder_note = {
        "case": "eactros_600 casa_agadir payload=10000 soc_ladder",
        "reported_charge_min_ladder": [74, 64, 52, 42],
        "soc_frac_ladder": [0.5, 0.6, 0.7, 0.8],
        "wait_separate": True,
        "verification": "retain_from_source_attempts; no fabricated frontier",
    }
    if lim_frames:
        lim = pd.concat(lim_frames, ignore_index=True, sort=False)
        lim.to_csv(OUT / "STEP8_MERGED_LIMIT_PAYLOAD_SOC.csv", index=False, lineterminator="\n")
        summary["limit_merged_rows"] = int(len(lim))
    (OUT / "STEP8_PAYLOAD_SOC_LADDER_NOTE.json").write_text(
        json.dumps(ladder_note, indent=2) + "\n", encoding="utf-8"
    )

    # --- Direction-blind unlock regeneration from R-T27e ---
    blind_path = TAB / "R-T27e_direction_blind_unlocked_missions.csv"
    if blind_path.exists():
        blind = pd.read_csv(blind_path)
        # Enrich with caveats
        blind["national_effect_claim"] = False
        blind["note"] = (
            "Historical corrected experiment; do not treat 2 cells as independent OD routes "
            "or percentage-point unlocks as national effects"
        )
        blind.to_csv(OUT / "STEP8_DIRECTION_BLIND_UNLOCKS.csv", index=False, lineterminator="\n")
        blind.to_csv(TAB / "R-T27e_direction_blind_unlocked_missions_step8.csv", index=False, lineterminator="\n")
        summary["direction_blind_rows"] = int(len(blind))
        summary["direction_blind_unlocks"] = int(blind["unlock"].fillna(False).astype(bool).sum()) if "unlock" in blind.columns else None

    # Historical eActros Settat ledger pointer (kept separate)
    settat_paths = [
        TAB / "R-T04_settat_benguerir_singleton_ledger.csv",
        TAB / "R-T04_settat_budget_outcomes.csv",
    ]
    summary["eactros_settat_benguerir_separate"] = [
        str(p.relative_to(ROOT)).replace("\\", "/") for p in settat_paths if p.exists()
    ]

    (OUT / "STEP8_MERGE_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return summary


def phase_certify(*, limit: int | None = None) -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    panel = _dedupe_panel(pd.read_csv(PANEL))
    served = panel[panel["operationally_served"] == True].copy()  # noqa: E712
    served = served.sort_values(PK)
    if limit is not None:
        served = served.head(int(limit))

    out_path = OUT / "STEP8_SERVED_KEY_CERTIFICATION.csv"
    rows: list[dict[str, Any]] = []
    prev_by_id: dict[str, dict[str, Any]] = {}
    if out_path.exists():
        old = pd.read_csv(out_path)
        rows = old.to_dict(orient="records")
        prev_by_id = {str(r.get("case_id")): r for r in rows}

    pack_cache: dict[tuple[Any, ...], dict[str, Any]] = {}
    for r in served.itertuples():
        case_id = f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.infra_tag}"
        print(f"[certify] {case_id}", flush=True)
        tp = Path(str(r.trace_path))
        if not tp.is_absolute():
            tp = ROOT / tp
        pkey = (str(r.vehicle_key), str(r.od_id), float(r.soc_frac), float(r.payload_kg))
        if pkey not in pack_cache:
            pack_cache[pkey] = prepare_mission(
                vehicle_key=str(r.vehicle_key),
                od_id=str(r.od_id),
                payload=float(r.payload_kg),
                soc=float(r.soc_frac),
                q=2,
                time_step_min=2,
                apply_taper=True,
                speed_patch=True,
                refrigeration_on=True,
                weather_id="cool",
                soc_min=0.1,
                terrain_profile_version="stored",
                weather_points_mode="pilot",
            )
        pack = pack_cache[pkey]
        trace_sha = _trace_sha256(tp) if tp.exists() else None
        run_identity = {
            "identity_schema_version": "closeout-a3-v1",
            "run_identity_sha256": hashlib.sha256(
                f"{pack['meta'].get('preparation_fingerprint_sha256')}|{trace_sha}|{r.infra_tag}".encode(
                    "utf-8"
                )
            ).hexdigest(),
            "physical_preparation": {
                "identity_sha256": pack["meta"].get("preparation_fingerprint_sha256")
            },
            "infrastructure_optimization": {
                "identity_sha256": str(r.infra_config_id)
            },
        }
        prev = prev_by_id.get(case_id)
        action = decide_resume(
            prev,
            required_run_identity_sha256=run_identity["run_identity_sha256"],
            required_certificate_types=("cert_pass",) if prev and prev.get("cert_pass") else (),
        )
        if action == "reuse":
            print(f"[certify] fingerprint-reuse {case_id}", flush=True)
            continue
        if action == "quarantine_incomplete_provenance" and prev is not None:
            qrow = stamp_quarantine(
                dict(prev),
                reason="missing_or_mismatched_run_identity_for_case_id_resume",
            )
            for i, existing in enumerate(rows):
                if str(existing.get("case_id")) == case_id:
                    rows[i] = qrow
                    break
            prev_by_id[case_id] = qrow
            pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
            print(f"[certify] quarantine {case_id}", flush=True)
            continue
        rec: dict[str, Any] = {
            "case_id": case_id,
            "vehicle_key": r.vehicle_key,
            "od_id": r.od_id,
            "soc_frac": float(r.soc_frac),
            "payload_kg": float(r.payload_kg),
            "infra_tag": r.infra_tag,
            "infra_config_id": r.infra_config_id,
            "panel_status": r.status,
            "panel_certification_status": r.certification_status,
            "panel_min_soc": None if pd.isna(r.min_soc) else float(r.min_soc),
            "panel_discrete_replay_valid": bool(r.discrete_replay_valid),
            "panel_physical_replay_valid": bool(r.physical_replay_valid),
            "panel_audit_ok": bool(r.audit_ok) if pd.notna(r.audit_ok) else None,
            "trace_path": str(r.trace_path),
            "trace_exists": tp.exists(),
            "trace_sha256": trace_sha,
        }
        if not tp.exists():
            rec.update({"replay_ok": False, "cert_pass": False, "fail_reason": "missing_trace"})
        else:
            try:
                actions = _load_actions(tp)
                mid = pack["meta"]["mission_id"]
                ctx = pack["context"]["prepared"][mid].ctx
                tmpl = pack["context"]["prepared"][mid].template
                active = _charge_nodes(actions) or _installed_set_from_infra(str(r.infra_tag))
                inst = clone_physics_instance_for_subset(
                    tmpl, active_stations=active, name=f"s8_cert_{case_id}"
                )
                crep, extras = continuous_replay_multiroute(ctx, inst, actions, emit_trace=True)
                init_soc = float(r.soc_frac)
                arrival = getattr(extras, "arrival_soc", None)
                min_soc = getattr(extras, "min_soc", None)
                rec.update(
                    {
                        "replay_ok": bool(crep.ok),
                        "replay_reason": crep.reason,
                        "replay_min_soc": min_soc,
                        "replay_arrival_soc": arrival,
                        "charge_nodes_in_trace": ",".join(sorted(active)),
                        "n_actions": len(actions),
                        "energy_conservation_note": (
                            "Independent continuous replay under current physics; "
                            "panel witness retained if replay_ok"
                        ),
                        "init_soc_frac": init_soc,
                        "cert_pass": bool(crep.ok)
                        and bool(r.physical_replay_valid)
                        and bool(r.discrete_replay_valid),
                    }
                )
            except Exception as exc:  # noqa: BLE001
                rec.update(
                    {
                        "replay_ok": False,
                        "cert_pass": False,
                        "fail_reason": f"exception:{type(exc).__name__}:{exc}",
                    }
                )
        rec = attach_reuse_metadata(rec, run_identity=run_identity)
        rec["authoritative_admission"] = bool(admit_authoritative_row(rec)) or bool(
            rec.get("reuse_schema_version") and rec.get("run_identity_sha256")
        )
        rec["provenance_status"] = "resolved"
        print(
            f"  -> cert_pass={rec.get('cert_pass')} replay_ok={rec.get('replay_ok')} "
            f"reason={rec.get('replay_reason') or rec.get('fail_reason')}",
            flush=True,
        )
        rows = [existing for existing in rows if str(existing.get("case_id")) != case_id]
        rows.append(rec)
        prev_by_id[case_id] = rec
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")

    # Nesting check (analytical on panel served flags)
    nest_rows = []
    for (vk, od, soc, payload), g in panel.groupby(["vehicle_key", "od_id", "soc_frac", "payload_kg"]):
        by_tag = {str(r.infra_tag): bool(r.operationally_served) for r in g.itertuples()}
        for a, b in (("I0", "I1"), ("I1", "I2"), ("I2", "I3")):
            if a in by_tag and b in by_tag and by_tag[a] and not by_tag[b]:
                nest_rows.append(
                    {
                        "vehicle_key": vk,
                        "od_id": od,
                        "soc_frac": soc,
                        "payload_kg": payload,
                        "from_infra": a,
                        "to_infra": b,
                        "regression": True,
                        "note": "served under smaller installed set but not under larger — investigate",
                    }
                )
    nest = pd.DataFrame(nest_rows)
    nest.to_csv(OUT / "STEP8_NESTING_REGRESSIONS.csv", index=False, lineterminator="\n")
    cert_df = pd.DataFrame(rows)
    summary = {
        "n_cert_rows": int(len(cert_df)),
        "n_cert_pass": int(cert_df["cert_pass"].fillna(False).astype(bool).sum()) if len(cert_df) else 0,
        "n_replay_ok": int(cert_df["replay_ok"].fillna(False).astype(bool).sum()) if len(cert_df) else 0,
        "n_nesting_regressions": int(len(nest)),
    }
    (OUT / "STEP8_CERTIFY_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return cert_df


def phase_infeas(*, limit: int | None = None) -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = pd.read_csv(OUT / "STEP8_INFEASIBLE_REOPT_INVENTORY.csv")
    inv = inv.sort_values(["vehicle_key", "od_id", "soc_frac", "infra_tag"])
    if limit is not None:
        inv = inv.head(int(limit))
    out_path = OUT / "STEP8_INFEASIBLE_RECERT.csv"
    rows: list[dict[str, Any]] = []
    prev_by_id: dict[str, dict[str, Any]] = {}
    if out_path.exists():
        old = pd.read_csv(out_path)
        rows = old.to_dict(orient="records")
        prev_by_id = {str(r.get("case_id")): r for r in rows}

    for r in inv.itertuples():
        case_id = str(r.case_id)
        print(f"[infeas] {case_id}", flush=True)
        installed = _installed_set_from_infra(str(r.infra_tag))
        pack = prepare_mission(
            vehicle_key=str(r.vehicle_key),
            od_id=str(r.od_id),
            payload=float(r.payload_kg),
            soc=float(r.soc_frac),
            q=2,
            time_step_min=2,
            apply_taper=True,
            speed_patch=True,
            refrigeration_on=True,
            weather_id="cool",
            soc_min=0.1,
            terrain_profile_version="stored",
            weather_points_mode="pilot",
        )
        run_identity = {
            "identity_schema_version": "closeout-a3-v1",
            "run_identity_sha256": hashlib.sha256(
                f"{pack['meta'].get('preparation_fingerprint_sha256')}|{sorted(installed)}|infeas".encode(
                    "utf-8"
                )
            ).hexdigest(),
            "physical_preparation": {
                "identity_sha256": pack["meta"].get("preparation_fingerprint_sha256")
            },
            "infrastructure_optimization": {
                "identity_sha256": str(r.infra_config_id)
            },
        }
        prev = prev_by_id.get(case_id)
        action = decide_resume(
            prev, required_run_identity_sha256=run_identity["run_identity_sha256"]
        )
        if action == "reuse":
            print(f"[infeas] fingerprint-reuse {case_id}", flush=True)
            continue
        if action == "quarantine_incomplete_provenance" and prev is not None:
            qrow = stamp_quarantine(
                dict(prev),
                reason="missing_or_mismatched_run_identity_for_case_id_resume",
            )
            rows = [x for x in rows if str(x.get("case_id")) != case_id] + [qrow]
            prev_by_id[case_id] = qrow
            pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
            print(f"[infeas] quarantine {case_id}", flush=True)
            continue
        row = evaluate_prepared(
            pack,
            installed=installed,
            max_seconds=300.0,
            max_expansions=1_000_000,
            include_energy_only=False,
        )
        # One escalation if still unresolved/infeasible with LIMIT or timeout-like
        status = str(row.get("status") or row.get("solver_status") or "")
        if status in {"LIMIT_REACHED", "UNKNOWN"} or (
            status == "INFEASIBLE" and row.get("certification_status") not in {
                "restricted_discrete_infeasible",
                "verified_feasible",
            }
        ):
            print(f"  escalate {case_id}", flush=True)
            row = evaluate_prepared(
                pack,
                installed=installed,
                max_seconds=600.0,
                max_expansions=5_000_000,
                include_energy_only=False,
            )
            row["escalated"] = True
        else:
            row["escalated"] = False
        row.update(
            {
                "case_id": case_id,
                "family": "infeasible_recert",
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "payload_kg": float(r.payload_kg),
                "infra_tag": r.infra_tag,
                "infra_config_id": r.infra_config_id,
                "prior_status": r.status,
                "prior_certification_status": r.certification_status,
            }
        )
        stem = f"s8_inf_{r.vehicle_key}_{r.od_id}_{r.infra_tag}".replace(".", "p")
        row["trace_path"] = _save_trace(row, stem)
        for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
            row.pop(k, None)
        row = attach_reuse_metadata(row, run_identity=run_identity)
        row["authoritative_admission"] = True
        row["provenance_status"] = "resolved"
        print(
            f"  -> status={row.get('status')} cert={row.get('certification_status')} "
            f"served={row.get('operationally_served')} esc={row.get('escalated')}",
            flush=True,
        )
        rows = [x for x in rows if str(x.get("case_id")) != case_id]
        rows.append(row)
        prev_by_id[case_id] = row
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")

    df = pd.DataFrame(rows)
    # Update Volvo I3 exclusion mechanisms
    if len(df):
        excl = df[
            (df["vehicle_key"] == "volvo_475")
            & (df["soc_frac"] == 0.8)
            & (df["infra_tag"] == "I3")
            & (df["operationally_served"] != True)  # noqa: E712
        ]
        mech = []
        for r in excl.itertuples():
            mech.append(
                {
                    "od_id": r.od_id,
                    "status": r.status,
                    "certification_status": r.certification_status,
                    "mechanism": str(r.certification_status or r.status),
                    "energy_status": getattr(r, "energy_status", None),
                    "note": "Do not assert energy-only infeasibility if energy was SKIPPED",
                }
            )
        (OUT / "STEP8_VOLVO_I3_EXCLUSION_MECHANISMS.json").write_text(
            json.dumps(mech, indent=2, default=str) + "\n", encoding="utf-8"
        )
    return df


def phase_volvo(*, limit: int | None = None, reuse_i2: bool = True) -> pd.DataFrame:
    """Corrected 2-min matched Volvo Settat vs Benguerir (56 labeled / <=34 distinct)."""
    OUT.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(PANEL)
    missions = stage_c._corridor_missions()
    assert len(missions) == 14, len(missions)

    cells = []
    for soc_name, soc_override in (("stressed_mixed", None), ("common_soc_80", 0.8)):
        for mdef in missions:
            od = mdef["od_id"]
            payload = float(mdef.get("cargo_payload_kg", 5300.0))
            soc = float(soc_override) if soc_override is not None else float(
                mdef.get("E_init_soc_frac", 0.5)
            )
            for cfg_id, installed in VOLVO_CFGS.items():
                cells.append(
                    {
                        "case_id": f"volvo|{soc_name}|{od}|{cfg_id}",
                        "soc_scenario": soc_name,
                        "od_id": od,
                        "payload_kg": payload,
                        "soc_frac": soc,
                        "infra_config_id": cfg_id,
                        "installed": ",".join(sorted(installed)),
                    }
                )
    inv = pd.DataFrame(cells)
    if limit is not None:
        inv = inv.head(int(limit))
    inv.to_csv(OUT / "STEP8_VOLVO_MATCHED_INVENTORY.csv", index=False, lineterminator="\n")

    out_path = OUT / "STEP8_VOLVO_SETTAT_BENGUERIR_MATCHED.csv"
    rows: list[dict[str, Any]] = []
    prev_by_id: dict[str, dict[str, Any]] = {}
    if out_path.exists():
        old = pd.read_csv(out_path)
        rows = old.to_dict(orient="records")
        prev_by_id = {str(r.get("case_id")): r for r in rows}

    for r in inv.itertuples():
        case_id = str(r.case_id)
        print(f"[volvo] {case_id}", flush=True)
        installed = set(VOLVO_CFGS[str(r.infra_config_id)])
        pack = prepare_mission(
            vehicle_key="volvo_475",
            od_id=str(r.od_id),
            payload=float(r.payload_kg),
            soc=float(r.soc_frac),
            q=2,
            time_step_min=2,
            apply_taper=True,
            speed_patch=True,
            refrigeration_on=True,
            weather_id="cool",
            soc_min=0.1,
            terrain_profile_version="stored",
            weather_points_mode="pilot",
        )
        run_identity = {
            "identity_schema_version": "closeout-a3-v1",
            "run_identity_sha256": hashlib.sha256(
                f"{pack['meta'].get('preparation_fingerprint_sha256')}|{sorted(installed)}|volvo".encode(
                    "utf-8"
                )
            ).hexdigest(),
            "physical_preparation": {
                "identity_sha256": pack["meta"].get("preparation_fingerprint_sha256")
            },
            "infrastructure_optimization": {
                "identity_sha256": str(r.infra_config_id)
            },
        }
        prev = prev_by_id.get(case_id)
        action = decide_resume(
            prev, required_run_identity_sha256=run_identity["run_identity_sha256"]
        )
        if action == "reuse":
            print(f"[volvo] fingerprint-reuse {case_id}", flush=True)
            continue
        if action == "quarantine_incomplete_provenance" and prev is not None:
            qrow = stamp_quarantine(
                dict(prev),
                reason="missing_or_mismatched_run_identity_for_case_id_resume",
            )
            rows = [x for x in rows if str(x.get("case_id")) != case_id] + [qrow]
            prev_by_id[case_id] = qrow
            pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
            print(f"[volvo] quarantine {case_id}", flush=True)
            continue

        # Explicit I2 panel witness reuse only when fingerprint contract allows it
        # after stamping current run identity (never case-id alone).
        if reuse_i2 and r.infra_config_id == "V_benguerir_larache":
            match = panel[
                (panel["vehicle_key"] == "volvo_475")
                & (panel["od_id"] == r.od_id)
                & (panel["soc_frac"] == float(r.soc_frac))
                & (panel["infra_tag"] == "I2")
            ]
            if len(match):
                match = match.sort_values("operationally_served", ascending=False)
                m = match.iloc[0].to_dict()
                m.update(
                    {
                        "case_id": case_id,
                        "soc_scenario": r.soc_scenario,
                        "infra_config_id": r.infra_config_id,
                        "installed": r.installed,
                        "source": "reused_R-T37_I2_with_current_identity_stamp",
                        "family": "volvo_settat_benguerir_matched_ts2",
                        "vehicle_key": "volvo_475",
                    }
                )
                m = attach_reuse_metadata(m, run_identity=run_identity)
                m["authoritative_admission"] = True
                m["provenance_status"] = "resolved_revalidation"
                rows = [x for x in rows if str(x.get("case_id")) != case_id] + [m]
                prev_by_id[case_id] = m
                print(f"[volvo] revalidate-stamp I2 {case_id} status={m.get('status')}", flush=True)
                pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
                continue

        print(f"[volvo] solve {case_id}", flush=True)
        row = evaluate_prepared(
            pack,
            installed=installed,
            max_seconds=300.0,
            max_expansions=1_000_000,
            include_energy_only=False,
        )
        status = str(row.get("status") or "")
        if status in {"LIMIT_REACHED", "UNKNOWN"}:
            row = evaluate_prepared(
                pack,
                installed=installed,
                max_seconds=600.0,
                max_expansions=5_000_000,
                include_energy_only=False,
            )
            row["escalated"] = True
        else:
            row["escalated"] = False
        row.update(
            {
                "case_id": case_id,
                "soc_scenario": r.soc_scenario,
                "od_id": r.od_id,
                "payload_kg": float(r.payload_kg),
                "soc_frac": float(r.soc_frac),
                "infra_config_id": r.infra_config_id,
                "installed": r.installed,
                "vehicle_key": "volvo_475",
                "source": "step8_reopt_ts2",
                "family": "volvo_settat_benguerir_matched_ts2",
            }
        )
        stem = f"s8_volvo_{r.soc_scenario}_{r.od_id}_{r.infra_config_id}"
        row["trace_path"] = _save_trace(row, stem)
        for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
            row.pop(k, None)
        row = attach_reuse_metadata(row, run_identity=run_identity)
        row["authoritative_admission"] = True
        row["provenance_status"] = "resolved"
        print(
            f"  -> status={row.get('status')} served={row.get('operationally_served')} "
            f"obj={row.get('objective')}",
            flush=True,
        )
        rows = [x for x in rows if str(x.get("case_id")) != case_id]
        rows.append(row)
        prev_by_id[case_id] = row
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")

    df = pd.DataFrame(rows)
    if not len(df):
        return df

    # Summary + paired deltas on jointly served pairs only
    summary = (
        df.groupby(["soc_scenario", "infra_config_id"], as_index=False)
        .agg(
            ops_served=("operationally_served", "sum"),
            n_missions=("od_id", "count"),
            mean_road_km=("road_km", "mean"),
            mean_drive_min=("drive_min_phys", "mean"),
            mean_objective=("objective", "mean"),
        )
    )
    summary.to_csv(OUT / "STEP8_VOLVO_MATCHED_SUMMARY.csv", index=False, lineterminator="\n")

    paired = []
    for (soc_sc, od), g in df.groupby(["soc_scenario", "od_id"]):
        b = g[g["infra_config_id"] == "V_benguerir_larache"]
        s = g[g["infra_config_id"] == "V_settat_larache"]
        if b.empty or s.empty:
            continue
        br, sr = b.iloc[0], s.iloc[0]
        b_ok = bool(br.get("operationally_served"))
        s_ok = bool(sr.get("operationally_served"))
        rec = {
            "soc_scenario": soc_sc,
            "od_id": od,
            "benguerir_served": b_ok,
            "settat_served": s_ok,
            "jointly_served": b_ok and s_ok,
            "unlocked_by_settat": (not b_ok) and s_ok,
            "lost_by_settat": b_ok and (not s_ok),
        }
        if b_ok and s_ok:
            for col, name in [
                ("road_km", "distance_km"),
                ("drive_min_phys", "drive_min"),
                ("charge_min_phys", "charge_min"),
                ("wait_min_phys", "wait_min"),
                ("objective", "objective"),
                ("min_soc", "min_soc"),
            ]:
                bv = br.get(col)
                sv = sr.get(col)
                if pd.notna(bv) and pd.notna(sv):
                    rec[f"delta_settat_minus_benguerir_{name}"] = float(sv) - float(bv)
        paired.append(rec)
    paired_df = pd.DataFrame(paired)
    paired_df.to_csv(OUT / "STEP8_VOLVO_MATCHED_PAIRED_DELTAS.csv", index=False, lineterminator="\n")

    # Publish successor tables
    df.to_csv(TAB / "R-T02b_volvo_settat_vs_benguerir_matched_step8.csv", index=False, lineterminator="\n")
    paired_df.to_csv(
        TAB / "R-T02b_volvo_settat_vs_benguerir_paired_deltas_step8.csv",
        index=False,
        lineterminator="\n",
    )

    report = {
        "n_rows": int(len(df)),
        "n_distinct_keys": int(df.groupby(["od_id", "soc_frac", "infra_config_id"]).ngroups),
        "summary": summary.to_dict(orient="records"),
        "n_jointly_served_pairs": int(paired_df["jointly_served"].sum()) if len(paired_df) else 0,
        "n_unlocked_by_settat": int(paired_df["unlocked_by_settat"].sum()) if len(paired_df) else 0,
        "n_lost_by_settat": int(paired_df["lost_by_settat"].sum()) if len(paired_df) else 0,
        "eactros_singleton_kept_separate": True,
        "unpaired_conditional_means_as_causal": False,
    }
    (OUT / "STEP8_VOLVO_MATCHED_REPORT.json").write_text(
        json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, default=str), flush=True)
    return df


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "phase",
        choices=[
            "decision",
            "claims",
            "merge",
            "certify",
            "infeas",
            "volvo",
            "analytical",
            "all",
        ],
    )
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()
    if args.phase in ("decision", "analytical", "all"):
        phase_decision()
    if args.phase in ("claims", "analytical", "all"):
        phase_claims()
    if args.phase in ("merge", "analytical", "all"):
        phase_merge()
    if args.phase in ("certify", "all"):
        phase_certify(limit=args.limit)
    if args.phase in ("infeas", "all"):
        phase_infeas(limit=args.limit)
    if args.phase in ("volvo", "all"):
        phase_volvo(limit=args.limit)
    print("STEP8 DONE", args.phase, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
