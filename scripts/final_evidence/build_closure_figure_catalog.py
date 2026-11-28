#!/usr/bin/env python3
"""Build synchronized figure/table catalog for final evidence package."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
OUT = FE / "tables/results/R-T00_figure_table_catalog.csv"
OUT_MD = FE / "validation/FIGURE_TABLE_CATALOG.md"


def _exists(rel: str) -> bool:
    return (ROOT / rel).exists() if rel.startswith("results/") else (FE / rel).exists()


def main() -> int:
    rows = [
        # Dataset / D figures
        ("D-Fig1", "main", "figures/dataset/D-Figure1_study_area.png", "plot_d_figure1_study_area.py", "study area", "present_if_file"),
        ("D-Fig3", "main", "figures/dataset/D-Figure3_od_routes.png", "plot_d_figure3_od_routes.py", "OD routes", "present_if_file"),
        ("D-Fig5", "supplementary", "figures/dataset/D-Figure5_elevation.png", "plot_d_figure5_elevation.py", "elevation", "present_if_file"),
        ("D-Fig6", "supplementary", "figures/dataset/D-Figure6_dataset_stats.png", "plot_d_figure6_dataset_stats.py", "dataset stats", "present_if_file"),
        # Results figures
        ("R-Fig1", "main", "figures/results/R-Figure1_infrastructure_coverage.png", "plot_r_figure1_coverage.py", "R-T02", "present_if_file"),
        ("R-Fig2", "main", "figures/results/R-Figure2_geographic_feasibility.png", "plot_r_figure2_executed_routes.py", "executed routes", "present_if_file"),
        ("R-Fig5", "main", "figures/results/R-Figure5_casa_marrakech_operational_profile.png", "plot_r_figure5_multipanel.py", "CM ops profile", "present_if_file"),
        ("R-Fig9b", "main", "figures/results/R-Figure9b_casa_marrakech_terrain_triptych.png", "generate_remaining_figures_tables.py", "terrain", "present_if_file"),
        ("R-Fig10b", "supplementary", "figures/results/R-Figure10b_time_discretization_coverage.png", "rescreen / time_discretization", "R-T14", "present_if_file"),
        ("R-Fig11", "supplementary", "figures/results/R-Figure11_refrigeration.png", "plot_r_figure11_refrigeration.py", "R-T17", "present_if_file"),
        ("R-Fig12", "main", "figures/results/R-Figure12_charging_constant_vs_taper.png", "plot_r_figure12_charging_taper.py", "R-T23", "present_if_file"),
        ("R-Fig13", "supplementary", "figures/results/R-Figure13_direction_blind_coverage.png", "plot_closure_p2_p3_panels.py", "R-T27*", "generated_on_campaign"),
        ("R-Fig14", "supplementary", "figures/results/R-Figure14_payload_envelope_heatmap.png", "plot_closure_p2_p3_panels.py", "R-T28*", "generated_on_campaign"),
        # Tables
        ("R-T02", "main", "tables/results/R-T02_infrastructure_coverage.csv", "primary panel", "historical ts=5 labeled", "present_if_file"),
        ("R-T05", "main", "tables/results/R-T05_preserved_soc_transitions.csv", "SOC transitions", "compatible rows only", "present_if_file"),
        ("R-T14", "supplementary", "tables/results/R-T14_time_discretization_summary.csv", "time_discretization", "historical + corrected notes", "present_if_file"),
        ("R-T17", "supplementary", "tables/results/R-T17_refrigeration_controlled.csv", "run_closure_2026_11_28_campaign.py", "ts=2 corrected", "campaign"),
        ("R-T18", "supplementary", "tables/results/R-T18_heavier_payload_infra.csv", "run_closure_2026_11_28_campaign.py", "ts=2 corrected", "campaign"),
        ("R-T21", "supplementary", "tables/results/R-T21_volvo_battery_capacity_counterfactual.csv", "run_closure_2026_11_28_campaign.py", "ts=2 corrected", "campaign"),
        ("R-T23", "main", "tables/results/R-T23_charging_taper_comparison.csv", "charging taper", "net vs grid labels", "present_if_file"),
        ("R-T27", "supplementary", "tables/results/R-T27_direction_blind_missions.csv", "run_closure_2026_11_28_campaign.py", "≤56 direction-blind", "campaign"),
        ("R-T28", "supplementary", "tables/results/R-T28_payload_envelope.csv", "run_closure_2026_11_28_campaign.py", "≤64 envelope", "campaign"),
        ("R-T00", "meta", "tables/results/R-T00_figure_table_catalog.csv", "build_closure_figure_catalog.py", "this catalog", "always"),
    ]
    out_rows = []
    for fid, role, rel, script, source, status_rule in rows:
        full = FE / rel if not rel.startswith("results/") else ROOT / rel
        # paths in catalog are relative to final_evidence/
        exists = (FE / rel).exists()
        status = "present" if exists else ("pending_campaign" if status_rule == "campaign" else "missing")
        out_rows.append(
            {
                "id": fid,
                "role": role,
                "path": rel.replace("\\", "/"),
                "script": script,
                "source_csv_or_note": source,
                "file_exists": exists,
                "status": status,
            }
        )
    df = pd.DataFrame(out_rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, lineterminator="\n")
    lines = [
        "# Figure / table catalog (2026-11-28 closure)",
        "",
        f"Present: {int(df.file_exists.sum())} / {len(df)}",
        "",
        "| ID | Role | Path | Status |",
        "|---|---|---|---|",
    ]
    for _, r in df.iterrows():
        lines.append(f"| {r['id']} | {r['role']} | `{r['path']}` | {r['status']} |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT} and {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
