#!/usr/bin/env python3
"""Rebuild R-T00 catalog with corrected paths + freight-context + DEM inventory."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
TAB = FE / "tables/results"
OUT = FE / "experiments/referee_2026_11_28"


def _exists(rel: str) -> bool:
    return (FE / rel).exists()


def main() -> int:
    rows = [
        # Dataset figures — actual filenames
        ("D-Fig1", "main", "figures/dataset/D-Figure1_study_area.png", "plot_d_figure1*", "study area"),
        ("D-Fig2", "main", "figures/dataset/D-Figure2_graph_reduction.png", "plot_d_figure2*", "graph reduction"),
        ("D-Fig3", "main", "figures/dataset/D-Figure3_od_route_alternatives.png", "plot_d_figure3*", "OD routes"),
        ("D-Fig4", "main", "figures/dataset/D-Figure4_directional_candidates.png", "plot_d_figure4*", "candidates"),
        ("D-Fig5", "supplementary", "figures/dataset/D-Figure5_elevation_profiles.png", "plot_d_figure5*", "elevation"),
        ("D-Fig6", "supplementary", "figures/dataset/D-Figure6_dataset_descriptive_stats.png", "plot_d_figure6*", "dataset stats"),
        # Results figures
        ("R-Fig1", "main", "figures/results/R-Figure1_infrastructure_coverage.png", "plot_r_figure1*", "R-T02"),
        ("R-Fig2", "main", "figures/results/R-Figure2_geographic_feasibility.png", "plot_r_figure2*", "executed routes"),
        ("R-Fig5", "main", "figures/results/R-Figure5_casa_marrakech_operational_profile.png", "plot_r_figure5*", "CM ops"),
        ("R-Fig9b", "main", "figures/results/R-Figure9b_casa_marrakech_terrain_triptych.png", "generate_*", "terrain"),
        ("R-Fig10b", "supplementary", "figures/results/R-Figure10b_corrected_hos_segment_screen.png", "hos screen", "R-T14b"),
        ("R-Fig11", "supplementary", "figures/results/R-Figure11_refrigeration_contribution.png", "refrig plot", "R-T17"),
        ("R-Fig12", "main", "figures/results/R-Figure12_charging_constant_vs_taper.png", "plot_r_figure12*", "R-T23"),
        ("R-Fig13", "supplementary", "figures/results/R-Figure13_direction_blind_coverage.png", "plot_closure*", "R-T27* repaired"),
        ("R-Fig14", "supplementary", "figures/results/R-Figure14_payload_envelope_heatmap.png", "plot_closure*", "R-T28*"),
        # Tables
        ("R-T02", "main", "tables/results/R-T02_infrastructure_coverage.csv", "primary panel", "historical ts=5 labeled"),
        ("R-T05", "main", "tables/results/R-T05_preserved_soc_transitions.csv", "SOC transitions", "compatible rows"),
        ("R-T14b", "supplementary", "tables/results/R-T14b_hos_segment_screen_corrected.csv", "hos screen", "corrected policy"),
        ("R-T15", "supplementary", "tables/results/R-T15_parameter_provenance.csv", "provenance", "vehicle/system"),
        ("R-T16", "supplementary", "tables/results/R-T16_external_benchmarks.csv", "benchmarks", "plausibility"),
        ("R-T17", "supplementary", "tables/results/R-T17_refrigeration_controlled.csv", "P0.2 rebuilt", "ts=2"),
        ("R-T18", "supplementary", "tables/results/R-T18_heavier_payload_infra.csv", "payload", "ts=2"),
        ("R-T21", "supplementary", "tables/results/R-T21_volvo_battery_capacity_counterfactual.csv", "capacity CF", "ts=2"),
        ("R-T23", "main", "tables/results/R-T23_constant_vs_taper_charging.csv", "charging taper", "net vs grid"),
        ("R-T27", "supplementary", "tables/results/R-T27_direction_blind_missions.csv", "P0.1 repaired", "≤56 blind"),
        ("R-T28", "supplementary", "tables/results/R-T28_payload_envelope.csv", "payload envelope", "≤64"),
        ("R-T29", "supplementary", "tables/results/R-T29_limit_witness_escalation.csv", "P0.3", "escalation"),
        ("R-T30", "supplementary", "tables/results/R-T30_parameter_provenance.csv", "referee provenance", "extended"),
        ("R-T31", "supplementary", "tables/results/R-T31_matched_corrected_primary_subset.csv", "P3 subset", "matched corrected"),
        ("R-Fig15", "main", "figures/results/R-Figure15_reserve_sensitivity.png", "build_referee_2026_11_29_packaging.py", "P1.1 reserve"),
        ("R-Fig16", "main", "figures/results/R-Figure16_hot_respiration.png", "build_referee_2026_11_29_packaging.py", "P1.2 hot thermal"),
        ("R-Fig17", "supplementary", "figures/results/R-Figure17_charge_derate.png", "build_referee_2026_11_29_packaging.py", "P1.3 derate"),
        ("R-Fig18", "supplementary", "figures/results/R-Figure18_combined_adverse.png", "build_referee_2026_11_29_packaging.py", "P1.4 combined"),
        ("R-Fig19", "main", "figures/results/R-Figure19_corrected_224_coverage.png", "build_referee_2026_11_29_packaging.py", "P3 corrected 224"),
        ("R-T34", "main", "tables/results/R-T34_reserve_sensitivity.csv", "run_referee_2026_11_29_p1_families.py", "reserve sensitivity (renamed)"),
        ("R-T35", "main", "tables/results/R-T35_hot_thermal_family.csv", "run_referee_2026_11_29_p1_families.py", "hot thermal"),
        ("R-T36", "supplementary", "tables/results/R-T36_charge_envelope_derate.csv", "run_referee_2026_11_29_p1_families.py", "charge derate"),
        ("R-T37", "main", "tables/results/R-T37_matched_corrected_224_panel.csv", "run_referee_2026_11_29_p3_authoritative_registry.py", "corrected 224"),
        ("R-T37b", "main", "tables/results/R-T37b_corrected_224_coverage.csv", "run_referee_2026_11_29_p3_authoritative_registry.py", "corrected 224 coverage"),
        ("R-T38", "supplementary", "tables/results/R-T38_combined_adverse.csv", "run_referee_2026_11_29_p14_combined.py", "combined adverse"),
        ("R-T00", "meta", "tables/results/R-T00_figure_table_catalog.csv", "build_referee_catalog*", "this catalog"),
    ]
    out = []
    for id_, role, path, script, note in rows:
        out.append(
            {
                "id": id_,
                "role": role,
                "path": path,
                "script": script,
                "source_csv_or_note": note,
                "file_exists": _exists(path),
                "status": "present" if _exists(path) else "missing",
            }
        )
    df = pd.DataFrame(out)
    TAB.mkdir(parents=True, exist_ok=True)
    df.to_csv(TAB / "R-T00_figure_table_catalog.csv", index=False, lineterminator="\n")

    n_ok = int(df.file_exists.sum())
    md_lines = [
        "# Figure / table catalog (referee campaign 2026-11-28)",
        "",
        f"Present: **{n_ok} / {len(df)}** (paths corrected to actual filenames).",
        "",
        "| ID | Role | Path | Status |",
        "|---|---|---|---|",
    ]
    for r in out:
        md_lines.append(f"| {r['id']} | {r['role']} | `{r['path']}` | {r['status']} |")
    (FE / "validation/FIGURE_TABLE_CATALOG.md").write_text(
        "\n".join(md_lines) + "\n", encoding="utf-8", newline="\n"
    )

    # Freight context: constructed case studies, not national sampling
    freight = pd.DataFrame(
        [
            {
                "od_or_payload": "14 constructed ODs",
                "evidence_type": "case_study_design",
                "source": "project OD inventory / multiroute",
                "date": "2026-11-28",
                "scope": "Selected Moroccan motorway corridors",
                "supports": "Equal-weight constructed missions",
                "does_not_support": "National trip frequencies or demand weights",
            },
            {
                "od_or_payload": "5.3 / 10 / 15 t payloads",
                "evidence_type": "engineering_scenario",
                "source": "research GCM scenarios under vehicle GCW limits",
                "date": "2026-11-28",
                "scope": "Modeled tractor–trailer combinations",
                "supports": "Sensitivity of feasibility to cargo mass",
                "does_not_support": "Observed Moroccan HGV load distribution",
            },
            {
                "od_or_payload": "ADM / agricultural logistics",
                "evidence_type": "context_unavailable_or_aggregate",
                "source": "Sought ADM traffic/HGV and export logistics; not assigned as trip weights",
                "date": "2026-11-28",
                "scope": "If found: publication dates/units recorded separately",
                "supports": "Corridor relevance narrative only if sourced",
                "does_not_support": "Empirical OD sampling weights",
            },
        ]
    )
    freight.to_csv(TAB / "R-T32_freight_context_od_payload.csv", index=False, lineterminator="\n")
    freight.to_csv(OUT / "freight_context_od_payload.csv", index=False, lineterminator="\n")

    # Length / graph inventory reconciliation notes
    inv = pd.DataFrame(
        [
            {"metric": "expanded_nodes", "value": 391653, "definition": "original expanded network nodes (reference)"},
            {"metric": "expanded_directed_edges", "value": 397255, "definition": "original expanded directed edges"},
            {"metric": "reduced_nodes", "value": 198, "definition": "optimization decision graph nodes"},
            {"metric": "reduced_arcs", "value": 293, "definition": "optimization decision graph arcs"},
            {"metric": "paths_in_union", "value": 36, "definition": "path alternatives in multiroute union"},
            {"metric": "ods", "value": 18, "definition": "OD pairs in inventory (headline subset used)"},
            {"metric": "headline_ods", "value": 14, "definition": "primary experimental ODs"},
            {"metric": "initial_service_areas", "value": 19, "definition": "initial service-area listing"},
            {"metric": "matched_service_areas", "value": 11, "definition": "OSM-matched service areas"},
            {"metric": "directional_candidates", "value": 9, "definition": "directional charger candidates"},
            {
                "metric": "directed_motorway_link_km",
                "value": 3964,
                "definition": "directed carriageway+link km — NOT ADM route-km (~1800) and NOT centerline",
            },
        ]
    )
    inv.to_csv(FE / "tables/dataset/D-T_graph_count_inventory.csv", index=False, lineterminator="\n")
    print(f"Catalog present {n_ok}/{len(df)}")
    missing = df.loc[~df.file_exists, "path"].tolist()
    if missing:
        print("MISSING:", missing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
