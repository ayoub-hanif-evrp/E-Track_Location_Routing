#!/usr/bin/env python3
"""Phase B3 — recertify all 97 served keys with declared-infra authorization."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import prepare_mission  # noqa: E402
from stepwise_step8_reconcile_evidence import _dedupe_panel, _load_actions, _trace_sha256  # noqa: E402
from witness_certify_declared_infra import certify_witness  # noqa: E402

PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/certification"
INF = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8/STEP8_INFEASIBLE_RECERT.csv"
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    panel = _dedupe_panel(pd.read_csv(PANEL))
    served = panel[panel["operationally_served"] == True].copy()  # noqa: E712
    served = served.sort_values(["vehicle_key", "od_id", "soc_frac", "infra_tag"])
    if args.limit is not None:
        served = served.head(int(args.limit))

    out_path = OUT / "B3_SERVED_KEY_CERTIFICATION.csv"
    rows: list[dict] = []
    pack_cache: dict[tuple, dict] = {}
    for r in served.itertuples():
        case_id = f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.infra_tag}"
        print(f"[b3] {case_id}", flush=True)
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
        rec = {
            "case_id": case_id,
            "vehicle_key": r.vehicle_key,
            "od_id": r.od_id,
            "soc_frac": float(r.soc_frac),
            "payload_kg": float(r.payload_kg),
            "infra_tag": r.infra_tag,
            "infra_config_id": r.infra_config_id,
            "trace_path": str(r.trace_path),
            "trace_exists": tp.exists(),
            "trace_sha256": _trace_sha256(tp) if tp.exists() else None,
            "panel_min_soc": None if pd.isna(r.min_soc) else float(r.min_soc),
            "panel_status": r.status,
            "panel_certification_status": r.certification_status,
        }
        if not tp.exists():
            rec.update(
                {
                    "verified_feasible_witness": False,
                    "station_authorization_ok": False,
                    "fail_reason": "missing_trace",
                }
            )
        else:
            actions = _load_actions(tp)
            cert = certify_witness(
                pack=pack,
                infra_tag=str(r.infra_tag),
                actions=actions,
                case_id=case_id,
                panel_row={
                    "status": r.status,
                    "solver_status": getattr(r, "solver_status", None),
                    "objective": getattr(r, "objective", None),
                    "discrete_replay_valid": r.discrete_replay_valid,
                    "physical_replay_valid": r.physical_replay_valid,
                    "audit_ok": r.audit_ok if pd.notna(r.audit_ok) else None,
                },
            )
            rec.update(cert)
            rec["n_actions"] = len(actions)
        print(
            f"  -> auth={rec.get('station_authorization_ok')} cont={rec.get('continuous_replay_ok')} "
            f"disc={rec.get('discrete_replay_ok_current')} feasible={rec.get('verified_feasible_witness')}",
            flush=True,
        )
        rows.append(rec)
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")

    df = pd.DataFrame(rows)
    summary = {
        "n_keys": int(len(df)),
        "n_station_authorization_ok": int(df["station_authorization_ok"].fillna(False).astype(bool).sum()),
        "n_continuous_replay_ok": int(df["continuous_replay_ok"].fillna(False).astype(bool).sum()),
        "n_discrete_replay_ok_current": int(
            df["discrete_replay_ok_current"].fillna(False).astype(bool).sum()
        ),
        "n_verified_feasible_witness": int(
            df["verified_feasible_witness"].fillna(False).astype(bool).sum()
        ),
        "n_optimality_proven_current": int(
            df["optimality_proven_current"].fillna(False).astype(bool).sum()
        ),
        "n_hos_audit_ok_current": int(
            df["hos_audit_ok_current"].fillna(False).astype(bool).sum()
        )
        if "hos_audit_ok_current" in df.columns
        else None,
        "hos_continuous_drive_max_min_max": (
            float(df["hos_continuous_drive_max_min"].max())
            if "hos_continuous_drive_max_min" in df.columns
            and df["hos_continuous_drive_max_min"].notna().any()
            else None
        ),
        "hos_daily_driving_min_max": (
            float(df["hos_daily_driving_min"].max())
            if "hos_daily_driving_min" in df.columns and df["hos_daily_driving_min"].notna().any()
            else None
        ),
    }

    # Review 39 infeasible recerts (identity + conservative certificate)
    inf_review = {"n": 0, "still_restricted_discrete_infeasible": 0, "notes": []}
    if INF.exists():
        idf = pd.read_csv(INF)
        inf_review["n"] = int(len(idf))
        if "certification_status" in idf.columns:
            inf_review["still_restricted_discrete_infeasible"] = int(
                (idf["certification_status"] == "restricted_discrete_infeasible").sum()
            )
        inf_review["all_infeasible_status"] = (
            idf["status"].value_counts().to_dict() if "status" in idf.columns else {}
        )
        inf_review["energy_status_counts"] = (
            idf["energy_status"].value_counts().to_dict() if "energy_status" in idf.columns else {}
        )
        inf_review["notes"].append(
            "Preserved: 39 keys remain restricted_discrete_infeasible under prior "
            "conservative-dominance reopt; no full 136-key campaign. Phase A identities "
            "required for any future authoritative reuse."
        )

    summary["infeasible_review"] = inf_review
    (OUT / "B3_CERTIFICATION_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
