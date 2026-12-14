"""README and PROVENANCE_AND_QA markdown."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git_sha
from .paths import FIGURE_IDS

VISUAL_QA_NOTES_2026_12_14 = [
    "- **D01** — Natural Earth Morocco locator inset; regional map adds land/water context from 110m admin outline; city labels offset; Oujda exclusion note retained.",
    "- **D05** — Candidate classes (retained/topology OK vs matched-other vs opposite-carriageway); entrance/exit probe arrows on retained sites; Benguerir CA and Larache RT zoom insets.",
    "- **R02** — Human vehicle/infra column labels; policy titles `common 80% SOC` / `mixed stressed policy`; ✓/× glyphs with categorical legend; reciprocal OD pairing.",
    "- **R05** — Three declared B3 traces only; axis labels Distance (km) / SOC (—); 0–1 SOC; reserve line; min SOC as percent; no raw float dumps.",
    "- **R08** — OD×vehicle facets; discrete R-T28c points; served/infeasible/LIMIT markers; I1 open vs I1_ac filled edge encoding.",
    "- **R03/R04/R07/R09** — Display names for vehicles/terrain; unlock margins use pred→succ infra; eActros/Volvo colors `#0072B2` / `#D55E00`.",
    "- **Limitations** — Coastline context uses Natural Earth 110m admin polygons (not hydrographic coastline); D05 Benguerir AC has no separate D-T04 coordinate (noted beside CA inset); D05 access arrows are straight entrance/exit probes, not ramp centerlines; R05 hides site text when >2 charge events; offline rebuild requires prior Natural Earth fetch or falls back to bbox.",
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
        "D02_dataset_construction": "Data lineage from OSM/ADM/DEM to 14-OD panel subset.",
        "D03_network_construction": "Expanded graph, path union, and decision-graph reduction (D-T02).",
        "D04_od_characteristics": "Eighteen directional ODs: shortest vs alternative route lengths.",
        "D05_charging_candidates": "Matched hypothetical charger sites (unmatched not geocoded).",
        "D06_environmental_characterization": "Representative elevation/grade inputs (not pavement survey).",
        "M01_vehicle_energy_architecture": "Schematic energy architecture for configuration A parameter packs.",
        "M02_experimental_design": "224 policy rows vs 136 distinct physical keys and I0–I3 ladder.",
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