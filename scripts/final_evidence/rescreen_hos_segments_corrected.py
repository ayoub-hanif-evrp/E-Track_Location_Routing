#!/usr/bin/env python3
"""P0.3 — Rescreen continuous-driving segments with corrected ceil-break qualification."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from morocco_etruck.optimization.resource_transitions import hos_step_limits_from_minutes

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
OUT = FE / "experiments/closure_2026_11_28"
TAB = FE / "tables/results"


def _actions(raw):
    if raw is None or (isinstance(raw, float) and math.isnan(raw)):
        return []
    if isinstance(raw, list):
        return raw
    return json.loads(raw)


def segments(trace, ts: int = 5):
    """Accumulate physical drive between qualifying CHARGE/WAIT/REST (>= ceil break)."""
    _, min_break, _ = hos_step_limits_from_minutes(ts)
    need_min = min_break * ts
    acts = _actions(trace)
    segs = []
    phys = 0.0
    start = 0
    stationary = 0.0
    for i, a in enumerate(acts):
        typ = a.get("action_type") or a.get("type")
        dt = float(a.get("dt_s") or 0.0) / 60.0
        if typ == "DRIVE":
            if stationary + 1e-9 >= need_min:
                # prior stationary qualified; start new segment after break
                stationary = 0.0
            phys += dt
        elif typ in ("CHARGE", "WAIT", "REST"):
            stationary += dt
            if stationary + 1e-9 >= need_min and phys > 0:
                segs.append(
                    {
                        "seg_start_action": start,
                        "seg_end_action": i,
                        "phys_drive_min": phys,
                        "qualifying_break_min": stationary,
                        "break_required_min": need_min,
                        "phys_under_270": phys <= 270.0 + 1e-9,
                        "disc_ceil_slack_bound_min": None,  # filled by caller if n arcs known
                    }
                )
                phys = 0.0
                start = i + 1
                stationary = 0.0
        else:
            stationary = 0.0
    if phys > 0:
        segs.append(
            {
                "seg_start_action": start,
                "seg_end_action": len(acts) - 1,
                "phys_drive_min": phys,
                "qualifying_break_min": stationary,
                "break_required_min": need_min,
                "phys_under_270": phys <= 270.0 + 1e-9,
                "disc_ceil_slack_bound_min": None,
            }
        )
    return segs


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    src = FE / "experiments/time_discretization/affected_case_inventory_224plus.csv"
    # Prefer primary panel traces
    panel = FE / "experiments/primary_i0_i3_panel/primary_i0_i3_missions.csv"
    rows = []
    if panel.exists():
        df = pd.read_csv(panel)
        for _, r in df.iterrows():
            if str(r.get("status")) != "OPTIMAL":
                continue
            segs = segments(r.get("action_trace_json"), ts=5)
            for s in segs:
                rows.append(
                    {
                        "panel_source": "primary_i0_i3_224",
                        "vehicle_key": r.get("vehicle_key"),
                        "od_id": r.get("od_id"),
                        "soc_scenario": r.get("soc_scenario"),
                        "infra_config_id": r.get("infra_config_id"),
                        "hos_rounding": "floor_drive_ceil_break",
                        "time_step_min_assumed": 5,
                        **s,
                        "affected_candidate": bool(
                            s["phys_under_270"] and s["phys_drive_min"] > 240
                        ),
                    }
                )
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "affected_case_inventory_corrected_break.csv", index=False, lineterminator="\n")
    out.to_csv(TAB / "R-T14b_hos_segment_screen_corrected.csv", index=False, lineterminator="\n")
    n_aff = int(out["affected_candidate"].sum()) if len(out) else 0
    (OUT / "P0_3_rescreen_notes.md").write_text(
        f"""# P0.3 — Rescreen with corrected break qualification

Re-evaluated continuous-driving segments using **ceil(45/ts)** wall-clock
equivalent for qualification (ts=5 → 45 min unchanged vs round).

- Segments screened: **{len(out)}**
- Affected candidates (phys under 270 and drive>240): **{n_aff}**

Volvo Marrakech–Agadir witness (265.62 phys; recovers at ts=2/1 without charging)
remains the conclusive ceil-inflation example. Historical energy-grid 15 t
Agadir–Casa q=5 INF / q=2 OPT is preserved.

Do not merge refined witnesses into historical `R-T02` without labels.
""",
        encoding="utf-8",
    )
    print("segments", len(out), "affected", n_aff)


if __name__ == "__main__":
    main()
