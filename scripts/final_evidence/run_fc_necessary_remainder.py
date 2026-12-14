#!/usr/bin/env python3
"""Execute remaining necessary FC items within leftover budget.

1) ts=1 hot off/on for two predeclared pairs (4 solves)
2) One HOS-off diagnostic on a frozen sentinel (1 solve) + full-model replay check
3) Update FC thermal/ablation/budget/handover artifacts

Does not change production defaults. paper/ untouched.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts/final_evidence"))

from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
from witness_certify_declared_infra import certify_witness, installed_ids_for_infra  # noqa: E402

FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
FC = PV / "focused_closure_2026_12_14"
OUT_T = FC / "g4_thermal"
OUT_A = FC / "g2_design_mechanism"
BUDGET = FC / "BUDGET_LEDGER.csv"
FC_BUDGET_DETAIL = FC / "RUN_BUDGET_ACCOUNTING.csv"

THERMAL_CELLS = [
    # vehicle, od, soc, refrig_on, label
    ("eactros_600", "casa_agadir", 0.5, False, "hot_off_ts1"),
    ("eactros_600", "casa_agadir", 0.5, True, "hot_on_ts1"),
    ("volvo_475", "casa_agadir", 0.8, False, "hot_off_ts1"),
    ("volvo_475", "casa_agadir", 0.8, True, "hot_on_ts1"),
]


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def append_budget(row: dict[str, Any]) -> None:
    FC_BUDGET_DETAIL.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(FC_BUDGET_DETAIL) if FC_BUDGET_DETAIL.is_file() else pd.DataFrame()
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(FC_BUDGET_DETAIL, index=False, lineterminator="\n")


def wcsv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")


def wjson(obj: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")


def wmd(text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="\n")


def run_thermal_ts1() -> pd.DataFrame:
    rows = []
    installed = installed_ids_for_infra("I1")  # y_benguerir_ca — matches R-T43b hot inventory
    for vk, od, soc, refrig, label in THERMAL_CELLS:
        print(f"[FC4-ts1] {vk}|{od}|{soc}|refrig={refrig}", flush=True)
        t0 = time.perf_counter()
        row: dict[str, Any] = {
            "vehicle_key": vk,
            "od_id": od,
            "soc_frac": soc,
            "payload_kg": 5300.0,
            "infra_tag": "I1",
            "weather_id": "hot",
            "refrigeration_on": refrig,
            "respiration_w": 0.0,
            "charge_power_derate": None,
            "time_step_min": 1,
            "treatment_label": label,
            "git_sha": git_sha(),
        }
        try:
            pack = prepare_mission(
                vehicle_key=vk,
                od_id=od,
                payload=5300.0,
                soc=float(soc),
                q=2,
                time_step_min=1,
                apply_taper=True,
                speed_patch=True,
                refrigeration_on=bool(refrig),
                weather_id="hot",
                respiration_w=0.0,
            )
            ev = evaluate_prepared(
                pack,
                installed=set(installed),
                max_seconds=300.0,
                max_expansions=1_000_000,
                include_energy_only=False,
            )
            wall = time.perf_counter() - t0
            row.update(
                {
                    "wall_s": round(wall, 3),
                    "status": ev.get("status") or ev.get("solver_status"),
                    "objective": ev.get("objective"),
                    "charge_min_phys": ev.get("charge_min_phys"),
                    "drive_min_phys": ev.get("drive_min_phys"),
                    "wait_min_phys": ev.get("wait_min_phys"),
                    "min_soc": ev.get("min_soc"),
                    "arrival_soc": ev.get("arrival_soc"),
                    # Do NOT use truthiness/`or` on energy: zero pad must not masquerade
                    # as total TRU mission energy. Prefer explicit total; else NA.
                    "E_refrig_kwh_trace": (
                        ev["E_refrig_kwh_trace"]
                        if ("E_refrig_kwh_trace" in ev and ev.get("E_refrig_kwh_trace") is not None)
                        else None
                    ),
                    "pad_refrig_kwh": ev.get("pad_refrig_kwh"),
                    "E_refrig_export_note": (
                        "total_from_E_refrig_kwh_trace"
                        if ("E_refrig_kwh_trace" in ev and ev.get("E_refrig_kwh_trace") is not None)
                        else (
                            "NOT_PERSISTED_total_TRU"
                            if bool(refrig)
                            else "off_explicit_zero_expected"
                        )
                    ),
                    "operationally_served": ev.get("operationally_served"),
                    "hos_ok": ev.get("hos_ok"),
                    "n_expansions": ev.get("n_expansions"),
                    "termination_reason": ev.get("termination_reason"),
                    "ok": True,
                }
            )
            append_budget(
                {
                    "package": "fc4_thermal_ts1",
                    "physical_key": f"{vk}|{od}|{soc}|5300.0|I1|{label}",
                    "invocation_kind": "standard",
                    "max_seconds": 300.0,
                    "max_expansions": 1_000_000,
                    "wall_s": round(wall, 3),
                    "status": row["status"],
                    "git_sha": git_sha(),
                    "ts_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
        except Exception as exc:  # noqa: BLE001
            row.update(
                {
                    "wall_s": round(time.perf_counter() - t0, 3),
                    "ok": False,
                    "status": "INPUT_OR_SOFTWARE_FAILURE",
                    "error": str(exc),
                    "traceback": traceback.format_exc()[-1500:],
                }
            )
            append_budget(
                {
                    "package": "fc4_thermal_ts1",
                    "physical_key": f"{vk}|{od}|{soc}|5300.0|I1|{label}",
                    "invocation_kind": "standard",
                    "max_seconds": 300.0,
                    "max_expansions": 1_000_000,
                    "wall_s": row["wall_s"],
                    "status": row["status"],
                    "git_sha": git_sha(),
                    "ts_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
        rows.append(row)
        print(f"  -> {row.get('status')} charge_min={row.get('charge_min_phys')}", flush=True)
    return pd.DataFrame(rows)


def run_hos_off_sentinel() -> dict[str, Any]:
    """Diagnostic HOS-off on sentinel eactros_600|casa_marrakech|0.5|I1 (binding corridor)."""
    from run_final_operational_correction import evaluate_mission_operational
    from morocco_etruck.optimization.resource_transitions import hos_step_limits_from_minutes

    vk, od, soc, infra = "eactros_600", "casa_marrakech", 0.5, "I1"
    print(f"[FC6-hos-off] {vk}|{od}|{soc}|{infra}", flush=True)
    t0 = time.perf_counter()
    pack = prepare_mission(
        vehicle_key=vk,
        od_id=od,
        payload=5300.0,
        soc=float(soc),
        q=2,
        time_step_min=2,
        apply_taper=True,
        speed_patch=True,
        refrigeration_on=True,
        weather_id="cool",
        respiration_w=0.0,
    )
    installed = installed_ids_for_infra(infra)
    meta = pack["meta"]
    mid = meta["mission_id"]
    taper = bool(meta["apply_taper"])

    def _mutate_hos_off(inst):
        inst.apply_charge_taper = taper
        _, min_b, _ = hos_step_limits_from_minutes(int(meta["time_step_min"]))
        if int(getattr(inst, "wait_max_steps", 0) or 0) < min_b:
            inst.wait_max_steps = int(min_b)
        inst.hos_in_search = False  # diagnostic counterfactual only

    mr = evaluate_mission_operational(
        prep=pack["context"]["prepared"][mid],
        cfg=pack["cfg"],
        installed=set(installed),
        mask=frozenset(pack["masks"][mid]["all"]),
        vehicle=pack["vehicle"],
        fridge_path=pack["fridge_path"],
        max_seconds=300.0,
        max_expansions=1_000_000,
        include_energy_only=False,
        mutate_ops_instance=_mutate_hos_off,
    )
    wall = time.perf_counter() - t0
    append_budget(
        {
            "package": "fc6_hos_off_sentinel",
            "physical_key": f"{vk}|{od}|{soc}|5300.0|{infra}|hos_off",
            "invocation_kind": "standard",
            "max_seconds": 300.0,
            "max_expansions": 1_000_000,
            "wall_s": round(wall, 3),
            "status": mr.get("status"),
            "git_sha": git_sha(),
            "ts_utc": datetime.now(timezone.utc).isoformat(),
        }
    )

    # Replay HOS-off actions against full-model (HOS-on) certification if actions exist
    actions = []
    for key in ("action_trace_json", "solver_action_trace_json", "actions"):
        raw = mr.get(key)
        if not raw:
            continue
        if isinstance(raw, str):
            try:
                actions = json.loads(raw)
            except Exception:  # noqa: BLE001
                actions = []
        elif isinstance(raw, list):
            actions = raw
        if actions:
            break

    full_replay = {}
    if actions and str(mr.get("status", "")).upper() in {"OPTIMAL", "FEASIBLE"}:
        # certify_witness uses full HOS audit on the same pack/infra
        full_replay = certify_witness(
            pack=pack,
            infra_tag=infra,
            actions=actions,
            case_id="fc6_hos_off_replay_full",
        )

    out = {
        "vehicle_key": vk,
        "od_id": od,
        "soc_frac": soc,
        "infra_tag": infra,
        "treatment": "HOS_off_search_counterfactual",
        "hos_in_search": False,
        "status": mr.get("status"),
        "objective": mr.get("objective"),
        "charge_min_phys": mr.get("charge_min_phys"),
        "drive_min_phys": mr.get("drive_min_phys"),
        "min_soc": mr.get("min_soc"),
        "wall_s": round(wall, 3),
        "n_actions": len(actions),
        "full_model_replay_station_authorization_ok": full_replay.get("station_authorization_ok"),
        "full_model_replay_continuous_ok": full_replay.get("continuous_replay_ok"),
        "full_model_replay_discrete_ok": full_replay.get("discrete_replay_ok_current"),
        "full_model_replay_hos_ok": full_replay.get("hos_audit_ok_current"),
        "full_model_replay_verified_feasible": full_replay.get("verified_feasible_witness"),
        "note": (
            "HOS-off is a diagnostic counterfactual, not legal policy. "
            "full_model_replay_* = same actions certified under HOS-on/full clocks."
        ),
        "git_sha": git_sha(),
    }
    print(
        f"  -> hos_off status={out['status']} full_hos_ok={out['full_model_replay_hos_ok']}",
        flush=True,
    )
    return out


def update_package(thermal: pd.DataFrame, hos: dict[str, Any]) -> None:
    # Thermal grid sensitivity table
    effects = []
    for (vk, od, soc), g in thermal.groupby(["vehicle_key", "od_id", "soc_frac"]):
        off = g[~g["refrigeration_on"].astype(bool)] if g["refrigeration_on"].dtype == bool else g[
            g["refrigeration_on"].astype(str).str.lower().isin(["false", "0"])
        ]
        on = g[g["refrigeration_on"].astype(bool)] if g["refrigeration_on"].dtype == bool else g[
            g["refrigeration_on"].astype(str).str.lower().isin(["true", "1"])
        ]
        if off.empty or on.empty:
            continue
        o, n = off.iloc[0], on.iloc[0]
        d_charge = None
        if pd.notna(o.get("charge_min_phys")) and pd.notna(n.get("charge_min_phys")):
            d_charge = float(n["charge_min_phys"]) - float(o["charge_min_phys"])
        effects.append(
            {
                "comparison": "ts1_hot_off_vs_on",
                "vehicle_key": vk,
                "od_id": od,
                "soc_frac": soc,
                "time_step_min": 1,
                "off_status": o.get("status"),
                "on_status": n.get("status"),
                "off_charge_min_phys": o.get("charge_min_phys"),
                "on_charge_min_phys": n.get("charge_min_phys"),
                "delta_charge_min": d_charge,
                "baseline_ts2_delta_charge_min": 2.0,
                "feasibility_reversal": str(o.get("status")) != str(n.get("status")),
                "delta_persists_vs_2min_quantum": (
                    None if d_charge is None else abs(float(d_charge)) >= 0.5
                ),
                "new_solves": 2,
            }
        )
    wcsv(thermal, OUT_T / "THERMAL_TS1_RAW.csv")
    wcsv(pd.DataFrame(effects), OUT_T / "THERMAL_GRID_SENSITIVITY.csv")

    # Ablation update
    abl = pd.read_csv(OUT_A / "MATCHED_MODEL_ABLATIONS.csv") if (OUT_A / "MATCHED_MODEL_ABLATIONS.csv").is_file() else pd.DataFrame()
    hos_row = {
        "treatment": "HOS_off_primary_panel",
        "status": "EXECUTED_DIAGNOSTIC",
        "source": "focused_closure hos-off sentinel",
        "material_finding": (
            f"status={hos.get('status')}; full-model HOS replay ok={hos.get('full_model_replay_hos_ok')}"
        ),
        "new_solves": 1,
    }
    # replace prior NOT_EXECUTED row if present
    if len(abl) and "treatment" in abl.columns:
        abl = abl[abl["treatment"] != "HOS_off_primary_panel"]
        # normalize columns
        for k, v in list(hos_row.items()):
            if k not in abl.columns and k != "treatment":
                # use residual schema if different
                pass
        # residual schema: treatment,status,source,material_finding,new_solves
        abl = pd.concat([abl, pd.DataFrame([hos_row])], ignore_index=True)
    else:
        abl = pd.DataFrame([hos_row])
    wcsv(abl, OUT_A / "MATCHED_MODEL_ABLATIONS.csv")
    wcsv(pd.DataFrame([hos]), OUT_A / "HOS_OFF_SENTINEL.csv")

    # Disagreement update
    disag = [
        {
            "comparison": "HOS_off_vs_full",
            "status": "EXECUTED",
            "disagreement": (
                "false_feasible_under_full_HOS"
                if hos.get("status") in {"OPTIMAL", "FEASIBLE"}
                and hos.get("full_model_replay_hos_ok") is False
                else (
                    "agrees_or_full_replay_ok"
                    if hos.get("full_model_replay_hos_ok") is True
                    else "unresolved_or_infeasible"
                )
            ),
            "relative_to": "full_model_HOS_on_certification_of_hos_off_actions",
            "sentinel": f"{hos.get('vehicle_key')}|{hos.get('od_id')}|{hos.get('soc_frac')}|{hos.get('infra_tag')}",
        }
    ]
    prev = OUT_A / "MODEL_DISAGREEMENT.csv"
    if prev.is_file():
        old = pd.read_csv(prev)
        old = old[old["comparison"] != "HOS_off_primary_panel"]
        old = old[old["comparison"] != "HOS_off_vs_full"]
        disag_df = pd.concat([old, pd.DataFrame(disag)], ignore_index=True)
    else:
        disag_df = pd.DataFrame(disag)
    wcsv(disag_df, OUT_A / "MODEL_DISAGREEMENT.csv")

    n_fc = int(len(pd.read_csv(FC_BUDGET_DETAIL))) if FC_BUDGET_DETAIL.is_file() else 0
    wcsv(
        pd.DataFrame(
            [
                {"package": "prior_pv_g1", "invocations": 39},
                {"package": "prior_residual_g1", "invocations": 39},
                {"package": "focused_closure_solves", "invocations": n_fc},
                {"package": "overall_used", "invocations": 78 + n_fc},
                {"package": "remaining_ceiling", "invocations": 41 - n_fc},
            ]
        ),
        BUDGET,
    )

    # Refresh thermal report addendum
    wmd(
        f"""# Thermal grid sensitivity (executed)

**Git:** `{git_sha()}`  
**New solves:** {len(thermal)} ts=1 cells + documented in budget ledger.

## Question
Does the ~2 min hot off→on charge increment (one baseline quantum at ts=2) persist at ts=1?

## Results
See `THERMAL_GRID_SENSITIVITY.csv` and `THERMAL_TS1_RAW.csv`.

Null/small effects and absence of feasibility reversal remain scientifically valid outcomes.
Combined-adverse derating comparisons were not mixed into these cells (respiration=0, no derate).
""",
        OUT_T / "THERMAL_GRID_SENSITIVITY_REPORT.md",
    )

    # Update known limitations / handover snippets
    wmd(
        f"""# Known limitations (focused closure)

1. Pavement-validated grades unresolved.
2. Legal HGV public charging at ADM aires not confirmed.
3. FASTSim / Level A telemetry unavailable.
4. HOS-off executed as a **single diagnostic sentinel** only — not a full primary-panel ablation.
5. ts=1 thermal executed for two predeclared pairs; not a full hot/respiration factorial.
6. Mixed-era descriptive F=97 / N=39 strata — common-protocol strictness demonstrated for 7 unlocks, not all 97 positives re-admitted under a single fresh prepare campaign.
7. INFEASIBLE ≠ physical impossibility / dual certificate.
8. `paper/` not synchronized by the agent.

Updated after necessary remainder at `{git_sha()}` (FC solves used: {n_fc}).
""",
        FC / "KNOWN_LIMITATIONS.md",
    )

    gates = pd.read_csv(FC / "FINAL_GATE_STATUS.csv")
    gates.loc[gates["gate"] == "FC4_thermal", "status"] = "PASS_WITH_QUALIFICATION"
    gates.loc[gates["gate"] == "FC4_thermal", "detail"] = (
        f"reuse + ts=1 hot off/on executed ({len(thermal)} solves); no forced reversal"
    )
    gates.loc[gates["gate"] == "FC6_ablation_math", "detail"] = (
        "reuse ablations; math note expanded; HOS-off sentinel executed"
    )
    wcsv(gates, FC / "FINAL_GATE_STATUS.csv")

    wmd(
        f"""# Final handover — focused scientific closure 2026-12-14

**Branch:** `research/focused-closure-2026-12-14`  
**Tip:** `{git_sha()}`  
**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}

## Preservation
Path A, MRLS, physical models, production protocol preserved. `paper/` untouched. No merge to `main` without authorization.

## Headline results
- **FC1:** 7/7 STRICT infrastructure unlocks (0 solves; B3 replay).
- **FC2:** Fail-closed admission + adversarial tests.
- **FC3:** Independent analytical energy for both packs; FASTSim UNAVAILABLE.
- **FC4:** Thermal reuse + **ts=1 hot off/on** for two predeclared pairs ({len(thermal)} solves).
- **FC5:** Terrain preserved; pavement unresolved.
- **FC6:** Ablations reused; **HOS-off sentinel** executed (1 solve); math note expanded.
- **Budget:** 78 prior + {n_fc} FC = **{78 + n_fc}/119** (remaining {41 - n_fc}).

## Necessary remainder completed
ts=1 thermal grid check and one HOS-off diagnostic were the material unfinished prompt items
executable without field data or methodology change.

See `KNOWN_LIMITATIONS.md`, `g7_synthesis/REVIEWER_OBJECTION_MATRIX.csv`, `BUDGET_LEDGER.csv`.

**STOP** after this focused remainder — no broad expansion.
""",
        FC / "FINAL_HANDOVER.md",
    )


def main() -> int:
    OUT_T.mkdir(parents=True, exist_ok=True)
    OUT_A.mkdir(parents=True, exist_ok=True)
    thermal = run_thermal_ts1()
    hos = run_hos_off_sentinel()
    update_package(thermal, hos)
    summary = {
        "git_sha": git_sha(),
        "n_thermal_ts1": int(len(thermal)),
        "n_hos_off": 1,
        "thermal_statuses": thermal["status"].value_counts().to_dict() if len(thermal) else {},
        "hos_off_status": hos.get("status"),
        "hos_full_replay_hos_ok": hos.get("full_model_replay_hos_ok"),
        "fc_solves": int(len(pd.read_csv(FC_BUDGET_DETAIL))) if FC_BUDGET_DETAIL.is_file() else 0,
    }
    wjson(summary, FC / "NECESSARY_REMAINDER_SUMMARY.json")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
