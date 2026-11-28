#!/usr/bin/env python3
"""P1 — Emit experiment_protocol_compatibility.csv and label historical families."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
OUT = FE / "experiments"
TAB = FE / "tables/results"

ROWS = [
    {
        "family": "primary_i0_i3_panel_ts5",
        "artifact": "experiments/primary_i0_i3_panel/primary_i0_i3_missions.csv",
        "source_script": "run_primary_comparison.py / build_primary_i0_i3_panel.py",
        "speed_patch": True,
        "time_step_min": 5,
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "historical_baseline_coverage_ladder",
        "required_rerun": False,
        "reason": "Preserve labeled ts=5 historical ladder (R-T02).",
    },
    {
        "family": "payload_conflict_p0_speed_patched",
        "artifact": "experiments/payload_conflict_p0/heavier_payload_speed_patched.csv",
        "source_script": "run_scientific_closure_campaign.py",
        "speed_patch": True,
        "time_step_min": 5,
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "authoritative_payload_subset_pre_p0_1",
        "required_rerun": True,
        "reason": "Complete 17-key set under corrected HOS + speed patch; prior 12 rows ts=5 round.",
    },
    {
        "family": "journal_heavier_payload_unpatched",
        "artifact": "experiments/journal_p2_p4/heavier_payload_infra_missions.csv",
        "source_script": "run_p2_p4_journal_campaign.py",
        "speed_patch": False,
        "time_step_min": 5,
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "historical_non_authoritative",
        "required_rerun": True,
        "reason": "Missing speed patch; not comparable to primary protocol.",
    },
    {
        "family": "journal_refrigeration_controlled",
        "artifact": "experiments/journal_p2_p4/refrigeration_controlled_missions.csv",
        "source_script": "run_p2_p4_journal_campaign.py",
        "speed_patch": False,
        "time_step_min": 5,
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "historical_non_authoritative",
        "required_rerun": True,
        "reason": "11 cells without enclosing speed patch.",
    },
    {
        "family": "journal_battery_capacity_counterfactual",
        "artifact": "experiments/journal_p2_p4/volvo_battery_only_counterfactual.csv",
        "source_script": "complete_journal_remaining_gaps.py",
        "speed_patch": False,
        "time_step_min": 5,
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "historical_non_authoritative",
        "required_rerun": True,
        "reason": "P5.4 uses p2._prepare without speed patch.",
    },
    {
        "family": "charging_taper_comparison",
        "artifact": "experiments/charging_taper_comparison/constant_vs_taper_missions.csv",
        "source_script": "run_scientific_closure_campaign.py",
        "speed_patch": True,
        "time_step_min": 5,
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "mechanism_preserve_verify_flag",
        "required_rerun": False,
        "reason": "Preserve matched constant/taper durations; verify apply_charge_taper propagation.",
    },
    {
        "family": "volvo_settat_benguerir_ts5",
        "artifact": "experiments/volvo_settat_vs_benguerir/volvo_settat_vs_benguerir_missions.csv",
        "source_script": "run_volvo_settat_vs_benguerir_panel.py",
        "speed_patch": True,
        "time_step_min": 5,
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "historical_paired_coverage",
        "required_rerun": False,
        "reason": "Recheck only if P0/P1 invalidate paired cells; coverage preference is ts=5 labeled.",
    },
    {
        "family": "time_discretization_refined_pre_p0_1",
        "artifact": "experiments/time_discretization/refined_time_matched_reevals.csv",
        "source_script": "run_scientific_closure_campaign.py",
        "speed_patch": True,
        "time_step_min": "mixed_1_2_5",
        "hos_rounding": "historical_round",
        "compatible_with_closure_ts2_floor_ceil": False,
        "role": "superseded_waiting_interpretation",
        "required_rerun": True,
        "reason": "Casa–Tangier wait interpretation withdrawn; rescreen with ceil break.",
    },
    {
        "family": "closure_2026_11_28_new_protocol",
        "artifact": "experiments/closure_2026_11_28/",
        "source_script": "protocol_prepare.py",
        "speed_patch": True,
        "time_step_min": 2,
        "hos_rounding": "floor_drive_ceil_break",
        "compatible_with_closure_ts2_floor_ceil": True,
        "role": "authoritative_new_experiments",
        "required_rerun": False,
        "reason": "Default protocol for P2/P3 and corrected witnesses.",
    },
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(ROWS)
    df.to_csv(OUT / "experiment_protocol_compatibility.csv", index=False, lineterminator="\n")
    df.to_csv(TAB / "R-T26_experiment_protocol_compatibility.csv", index=False, lineterminator="\n")
    note = OUT / "closure_2026_11_28" / "P1_protocol_compatibility_notes.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(
        """# P1 — Protocol compatibility

Journal refrigeration, battery-capacity, and unpatched heavier-payload CSVs are
**historical / non-authoritative** for cross-family comparisons.

Authoritative new work uses `protocol_prepare.py`:
speed patch + q=2 + ts=2 + floor/ceil HOS + explicit taper flag in cache keys.

Historical ts=5 coverage ladder (`R-T02`) is preserved and labeled.
""",
        encoding="utf-8",
    )
    print("Wrote", OUT / "experiment_protocol_compatibility.csv")


if __name__ == "__main__":
    main()
