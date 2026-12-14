"""README and PROVENANCE_AND_QA markdown."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git_sha
from .paths import FIGURE_IDS

VISUAL_QA_NOTES_2026_12_14 = [
    "- **D01** — Projected Morocco CRS; Natural Earth 50m land/ocean; motorway casing hierarchy; north arrow + metric scale; Oujda muted.",
    "- **D02** — Quantitative D-T02 counts only (no flowchart schema).",
    "- **D03** — Aligned basemaps; path-union from node sequences; decision arcs overlaid.",
    "- **D05** — Candidate classes + Benguerir/Larache insets with entrance/exit probes.",
    "- **M01/M02** — Parameter bars and scenario matrix from configs/panel (schemas deferred to author).",
    "- **R03** — Served vs not-served OD overlays on full motorway basemap at I0/I3.",
    "- **Limitations** — Admin coastline (not hydro); DEM grades ≠ pavement survey; hypothetical chargers; HGV access unverified.",
]


def build_readme(out_dir: Path) -> str:
    sha = git_sha()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# E-Track Morocco — author-facing publication package",
        "",
        f"**Generated:** {ts} · **commit** `{sha}`",
        "",
        "Start here for figures and Markdown tables derived from frozen `results/final_evidence/` "
        "(no solver runs). Captions are external to PNG panels.",
        "",
        "## Tables",
        "",
        "- [DATASET_TABLES.md](DATASET_TABLES.md) — DT01–DT07",
        "- [METHODOLOGY_TABLES.md](METHODOLOGY_TABLES.md) — MT01–MT05",
        "- [RESULTS_TABLES.md](RESULTS_TABLES.md) — RT01–RT09",
        "- [VERIFICATION_TABLES.md](VERIFICATION_TABLES.md) — RT10",
        "- [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md) — sources, render command, visual QA",
        "",
        "## Figures (scientific order)",
        "",
    ]
    captions = {
        "D01_study_area": "Morocco motorway study extent and headline city anchors; Oujda-related excluded ODs noted.",
        "D02_dataset_construction": "Verified network-stage counts (D-T02) and inventory metrics.",
        "D03_network_construction": "Expanded graph, path union, and decision-graph reduction (D-T02).",
        "D04_od_characteristics": "Eighteen directional ODs: shortest vs alternative route lengths.",
        "D05_charging_candidates": "Matched hypothetical charger sites (unmatched not geocoded).",
        "D06_environmental_characterization": "Representative elevation/grade inputs (not pavement survey).",
        "M01_vehicle_energy_architecture": "Configuration A vehicle pack parameters (installed/usable energy and peak power).",
        "M02_experimental_design": "Scenario matrix: mean served rate by OD × infrastructure for each vehicle pack.",
        "R01_infrastructure_coverage": "Infrastructure ladder coverage (two estimands; descriptive).",
        "R02_directional_feasibility": "Categorical 14×8 feasibility matrices by dispatch policy.",
        "R03_geographic_feasibility": "Geographic served vs reference geometry at 80% SOC (I0/I3).",
        "R04_infrastructure_unlocks": "Seven strict unlocks: site counts and reserve margins (pp).",
        "R05_operational_trajectories": "Certified B3 SOC vs distance for representative traces.",
        "R06_reserve_margins": "ECDF and strip plot of unique served-key margins.",
        "R07_terrain_mechanism_and_robustness": "Agadir mechanism profiles and matched DEM robustness counts.",
        "R08_payload_soc_tested_points": "R-T28c discrete payload/SOC test grid (no smoothed frontier).",
        "R09_refrigeration_effects": "Matched cool trace energy and hot charge-duration pairs.",
    }
    for fid in FIGURE_IDS:
        fn = fid + ".png"
        cap = captions.get(fid, "")
        lines += [f"### {fid}", "", f"![{fid}](figures/{fn})", "", f"*{cap}*", ""]
    lines += [
        "## Reproduce",
        "",
        "```bash",
        "python scripts/final_evidence/publication_viz/build_all.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def build_provenance(
    fig_meta: dict[str, dict],
    issues: list[str],
    qa_notes: list[str],
) -> str:
    sha = git_sha()
    lines = [
        "# Provenance and QA",
        "",
        f"**Git HEAD:** `{sha}`",
        "",
        "## Figure registry",
        "",
        "| ID | output | dpi | width_mm | pixels | visual QA |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for fn, meta in sorted(fig_meta.items()):
        lines.append(
            f"| {fn.replace('.png','')} | figures/{fn} | {meta.get('dpi','')} | "
            f"{meta.get('width_mm','')} | {meta.get('pixels','')} | see below |"
        )
    lines += ["", "## Visual inspection log", ""]
    if qa_notes:
        lines.extend(qa_notes)
    else:
        lines.append("_Pending agent Read-tool inspection after render._")
    lines += ["", "## Visual QA notes (2026-12-14 pass)", ""]
    lines.extend(VISUAL_QA_NOTES_2026_12_14)
    if issues:
        lines += ["", "## Verification discrepancies", ""] + [f"- {x}" for x in issues]
    lines += [
        "",
        "## Render command",
        "",
        "`python scripts/final_evidence/publication_viz/build_all.py [--out PATH]`",
        "",
    ]
    return "\n".join(lines)