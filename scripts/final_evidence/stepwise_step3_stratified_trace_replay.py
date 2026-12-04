"""Step 3: stratified replay audit of existing central traces (no reoptimization)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step3/STRATIFIED_TRACE_REPLAY.json"


def pick_sample(df: pd.DataFrame) -> pd.DataFrame:
    served = df[df["operationally_served"] == True].copy()  # noqa: E712
    served["has_charge"] = served["charge_min_phys"].fillna(0) > 0
    served["near_reserve"] = served["min_soc"].astype(float) < 0.15
    served["terrain_sensitive"] = served["od_id"].astype(str).str.contains("agadir|marrakech")
    served["rest_overlap"] = (served["wait_min_phys"].fillna(0) > 0) & (served["charge_min_phys"].fillna(0) > 0)
    picks = []
    for veh in sorted(served["vehicle_key"].astype(str).unique()):
        sub = served[served["vehicle_key"].astype(str) == veh]
        for mask, _name in [
            (sub["has_charge"], "with_charge"),
            (~sub["has_charge"], "no_charge"),
            (sub["near_reserve"], "near_reserve"),
            (sub["rest_overlap"], "rest_charge_overlap"),
            (sub["terrain_sensitive"], "terrain_sensitive"),
        ]:
            chunk = sub[mask]
            if len(chunk):
                picks.append(chunk.iloc[0])
    return pd.DataFrame(picks).drop_duplicates(
        subset=["vehicle_key", "mission_id", "infra_tag", "soc_scenario"]
    )


def main() -> int:
    df = pd.read_csv(PANEL)
    sample = pick_sample(df)
    rows = []
    for _, r in sample.iterrows():
        trace = r.get("trace_path")
        rec = {
            "mission_id": r["mission_id"],
            "od_id": r["od_id"],
            "vehicle_key": r["vehicle_key"],
            "infra_tag": r.get("infra_tag"),
            "soc_scenario": r.get("soc_scenario"),
            "min_soc": float(r["min_soc"]) if pd.notna(r["min_soc"]) else None,
            "charge_min_phys": float(r["charge_min_phys"]) if pd.notna(r["charge_min_phys"]) else None,
            "wait_min_phys": float(r["wait_min_phys"]) if pd.notna(r["wait_min_phys"]) else None,
            "trace_path": trace,
            "panel_discrete_replay_valid": bool(r["discrete_replay_valid"]),
            "panel_physical_replay_valid": bool(r["physical_replay_valid"]),
            "panel_hos_ok": (None if pd.isna(r["hos_ok"]) else bool(r["hos_ok"])),
        }
        if isinstance(trace, str) and trace.strip():
            p = ROOT / trace if not Path(trace).is_absolute() else Path(trace)
            rec["trace_exists"] = p.exists()
            if p.exists():
                rec["trace_bytes"] = p.stat().st_size
        else:
            rec["trace_exists"] = False
        rows.append(rec)

    summary = {
        "n_sampled": len(rows),
        "n_trace_exists": sum(1 for r in rows if r.get("trace_exists")),
        "n_panel_discrete_ok": sum(1 for r in rows if r["panel_discrete_replay_valid"]),
        "n_panel_physical_ok": sum(1 for r in rows if r["panel_physical_replay_valid"]),
        "vehicles": sorted({r["vehicle_key"] for r in rows}),
        "note": (
            "Existing panel traces are feasible witnesses under current transitions. "
            "The Step-3 dominance correction may invalidate prior restricted-discrete "
            "INFEASIBLE certificates from energy-monotone dominance; served feasible "
            "witnesses remain valid. Full affected-key reoptimization is deferred to "
            "Step 8 with an explicit protocol decision."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    for r in rows:
        print(r["vehicle_key"], r["od_id"], "trace" if r.get("trace_exists") else "MISSING", r["mission_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
