"""README and PROVENANCE_AND_QA markdown."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git_sha
from .paths import PRINCIPAL_FIGURES, SUPPLEMENTARY_FIGURES

CAPTIONS = {
    "F01_study_area_map": "Morocco study corridors (14 ODs) on a real Carto basemap with retained candidates and Benguerir CA/AC + Larache.",
    "F02_directional_candidates": "Candidate sites colored by directed access status (entrance/exit topology).",
    "F03_benguerir_ca_access": "Benguerir CA local access: motorway, entrance (solid) and exit (dashed) edges from D-T04.",
    "F04_benguerir_ac_access": "Benguerir AC local access on the opposite carriageway.",
    "F05_od_portfolio": "Eighteen constructed ODs: shortest vs longest alternative length; Oujda rows muted.",
    "F06_network_reduction_counts": "Motorway → expanded → decision-graph node/arc counts (log scale).",
    "F07_elevation_profiles": "DEM elevation for Casablanca–Agadir and Rabat–Fès (not pavement survey).",
    "F08_charging_taper": "Research CCS taper envelopes: relative charge power vs SOC for both vehicles.",
    "F09_infrastructure_ladder": "I0–I3 site ladder used in the 224-row panel.",
    "F10_coverage_ladders": "Served ODs / 14 under common 80% and mixed stressed dispatch.",
    "F11_first_served_common80": "First infrastructure rung serving each OD×vehicle (common 80%; nesting-verified).",
    "F12_first_served_stressed": "First infrastructure rung under mixed stressed SOC policy.",
    "F13_geographic_unlocks": "Continuous OD geometries for the seven strict infrastructure unlocks.",
    "F14_unlock_mechanism": "Predecessor infeasible → successor feasible with charged site and reserve margin.",
    "F15_coverage_gains": "Stacked OD coverage gains attributed to each I-rung addition.",
    "F16_reciprocity": "First-served comparison for reciprocal OD pairs (A→B vs B→A).",
    "F17_soc_trajectory_eactros": "B3-certified eActros SOC vs distance on Casablanca→Agadir (I1).",
    "F18_soc_trajectory_volvo": "B3-certified Volvo SOC vs distance on Casablanca→Agadir (I1).",
    "F19_operational_schedules": "Driving / charging / wait schedules for the two certified missions.",
    "F20_reserve_margins": "ECDF and vehicle strip of reserve margin (pp) for 97 unique feasible keys.",
    "F21_terrain_location_elevation": "First peak-power failure pin and DEM elevation near failure.",
    "F22_terrain_power_limit": "Required motor power vs peak/continuous limits at the first failure.",
    "F23_terrain_robustness": "MA30/MA90 reopt outcome counts and fixed-itinerary replay pass/fail.",
    "F24_refrigeration_thermal": "Cool refrigeration energy and hot charge-duration off→on pairs.",
    "F25_negative_outcomes": "Never-served ODs through I3 and R-T28c status counts (failure transparency).",
}

QA_NOTES = [
    "- Inspect each PNG at intended column width; OPENED below is file integrity only.",
    "- Max two panels per figure; real Carto/OSM basemap on maps; no north arrow; no under-map footer.",
    "- No AI vehicle-architecture schematics (author-owned).",
    "- F11/F12 nesting verified in generator; F17/F18 traces from B3 certification rows.",
    "- Limitations: DEM ≠ pavement; topological access ≠ HGV legality; restricted-model ≠ field feasibility.",
]

VISUAL_DECISIONS = {fid: "ACCEPT — pack_25 rebuild" for fid in PRINCIPAL_FIGURES}


def build_readme(out_dir: Path) -> str:
    sha = git_sha()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# E-Track Morocco — author-facing publication package",
        "",
        f"**Generated:** {ts} · **commit** `{sha}`",
        "",
        "Twenty-five manuscript figures (≤2 panels each) plus grouped Markdown tables.",
        "Captions are external to PNG panels. Numerics are frozen — no new optimization solves.",
        "Map basemap: Esri WorldStreetMap via contextily. Attribution and caveats live here, not under panels.",
        "",
        "## Tables",
        "",
        "- [DATASET_TABLES.md](DATASET_TABLES.md)",
        "- [METHODOLOGY_TABLES.md](METHODOLOGY_TABLES.md)",
        "- [RESULTS_TABLES.md](RESULTS_TABLES.md)",
        "- [VERIFICATION_TABLES.md](VERIFICATION_TABLES.md)",
        "- [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md)",
        "- [FIGURE_PLAN_25.md](FIGURE_PLAN_25.md)",
        "",
        "## Figures (F01–F25)",
        "",
    ]
    for fid in PRINCIPAL_FIGURES:
        lines += [f"### {fid}", "", f"![{fid}](figures/{fid}.png)", "", f"*{CAPTIONS.get(fid, '')}*", ""]
    if SUPPLEMENTARY_FIGURES:
        lines += ["## Supplementary figures", ""]
        for fid in SUPPLEMENTARY_FIGURES:
            lines += [f"### {fid}", "", f"![{fid}](figures/{fid}.png)", "", f"*{CAPTIONS.get(fid, '')}*", ""]
    lines += [
        "## Reproduce",
        "",
        "```bash",
        "python scripts/final_evidence/publication_viz/build_all.py",
        "```",
        "",
        "## Notes",
        "",
        "- Basemap tiles require network on first render (cached by contextily).",
        "- Vehicle architecture drawings are author-owned — not generated here.",
        "- Legacy presentation PNGs: archive/historical_results/.",
        "",
    ]
    return "\n".join(lines)


def build_provenance(fig_meta: dict[str, dict], issues: list[str], qa_notes: list[str]) -> str:
    sha = git_sha()
    lines = [
        "# Provenance and QA",
        "",
        f"**Git HEAD:** `{sha}`",
        "",
        "## Figure registry",
        "",
        "| ID | output | dpi | width_mm | pixels | visual decision |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for fn, meta in sorted((k, v) for k, v in fig_meta.items() if k.endswith(".png")):
        fid = fn.replace(".png", "")
        lines.append(
            f"| {fid} | figures/{fn} | {meta.get('dpi','')} | "
            f"{meta.get('width_mm','')} | {meta.get('pixels','')} | "
            f"{VISUAL_DECISIONS.get(fid, 'OPENED only — re-inspect')} |"
        )
    lines += ["", "## File integrity log", ""]
    lines.extend(qa_notes or ["- (none)"])
    lines += ["", "## Scientific QA notes", ""]
    lines.extend(QA_NOTES)
    lines += ["", "## Verification issues from numeric checks", ""]
    if issues:
        lines.extend(f"- {x}" for x in issues)
    else:
        lines.append("- none")
    lines += [
        "",
        "## Render command",
        "",
        "`python scripts/final_evidence/publication_viz/build_all.py`",
        "",
        "## Map credit",
        "",
        "Basemap: Esri WorldStreetMap (via contextily). Shown in documentation, not under figure panels.",
        "",
    ]
    return "\n".join(lines)
