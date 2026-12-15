"""README and PROVENANCE_AND_QA markdown."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git_sha
from .paths import PRINCIPAL_FIGURES, SUPPLEMENTARY_FIGURES

CAPTIONS = {
    "F01_study_area_charging": "National study corridors (14 headline ODs), retained directional candidates, and Benguerir CA/AC + Larache; local access topology is S04.",
    "F02_dataset_decision_graph": "Verified motorway → expanded → decision-graph node/arc counts on a log scale (absolute annotations).",
    "F04_infrastructure_coverage": "Served directional ODs out of 14 under common 80% SOC and mixed stressed dispatch (I0–I3).",
    "F05_first_served_matrix": "Nesting-verified first infrastructure configuration serving each OD×vehicle (— = not served through I3).",
    "F06_geographic_unlocks": "Continuous shortest-OD geometries for the seven strict infrastructure unlocks with Benguerir CA/AC and Larache markers.",
    "F07_operational_trajectories": "Two B3-certified missions: action-boundary SOC vs distance (thin DEM context) and driving/charging schedules.",
    "F08_reserve_margins": "Empirical CDF and vehicle strip of reserve margin (pp) for 97 unique certified feasible keys; unlocks highlighted.",
    "F09_terrain_mechanism": "Casablanca–Agadir first peak-power failure pin, DEM elevation near failure, and required vs peak/continuous motor power.",
    "F10_refrigeration_thermal": "Matched cool refrigeration off→on energies and hot charge-duration off→on pairs (no feasibility reversal).",
    "S01_od_characterization": "All 18 constructed directional ODs: shortest vs longest alternative lengths; Oujda-related rows muted.",
    "S02_environmental_characterization": "DEM elevation profiles for Casa–Agadir and Rabat–Fès plus combined segment grade histogram (not pavement survey).",
    "S03_payload_soc_matrix": "Discrete R-T28c tested payload/SOC/infrastructure outcomes (no interpolated frontier).",
    "S04_benguerir_access_topology": "Benguerir CA and AC entrance/exit edge sequences from D-T04 at local readable scale.",
}

QA_NOTES = [
    "- Inspect each PNG at intended column width; OPENED below is file integrity only, not scientific acceptance.",
    "- F01 is national only; Benguerir entrance/exit topology lives in S04 (D-T04 edge IDs).",
    "- F02 is counts-only (log scale); no local contraction schematic.",
    "- F05 compressed matrix requires nesting verification (implemented in generator).",
    "- F07 traces resolved via B3_SERVED_KEY_CERTIFICATION (exact rows), not filename globs.",
    "- F08 uses 97 unique physical keys; unlocks marked from STRICT_INFRA_UNLOCKS.",
    "- No AI vehicle-architecture schematics (author-owned).",
    "- Limitations: DEM ≠ pavement; topological access ≠ HGV legality; hypothetical chargers; restricted-model feasibility ≠ field feasibility.",
]


def build_readme(out_dir: Path) -> str:
    sha = git_sha()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# E-Track Morocco — author-facing publication package",
        "",
        f"**Generated:** {ts} · **commit** `{sha}`",
        "",
        "Principal and supplementary figures for the manuscript, plus grouped Markdown tables.",
        "Captions are external to PNG panels. Numerics are frozen — no new optimization solves.",
        "",
        "## Tables",
        "",
        "- [DATASET_TABLES.md](DATASET_TABLES.md)",
        "- [METHODOLOGY_TABLES.md](METHODOLOGY_TABLES.md)",
        "- [RESULTS_TABLES.md](RESULTS_TABLES.md)",
        "- [VERIFICATION_TABLES.md](VERIFICATION_TABLES.md)",
        "- [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md)",
        "",
        "## Principal figures",
        "",
    ]
    for fid in PRINCIPAL_FIGURES:
        lines += [f"### {fid}", "", f"![{fid}](figures/{fid}.png)", "", f"*{CAPTIONS.get(fid, '')}*", ""]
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
        "## Handover notes",
        "",
        "- Main paper: see FIGURE_PLAN_25.md (recommended spine ~10–12; no AI architecture schemas).",
        "- Supplement: S01–S04 and additional SI ideas in FIGURE_PLAN_25.md.",
        "- Legacy presentation PNGs live under archive/historical_results/.",
        "",
    ]
    return "\n".join(lines)


VISUAL_DECISIONS = {
    "F01_study_area_charging": "ACCEPT — national corridors + candidates only; access topology deferred to S04",
    "F02_dataset_decision_graph": "ACCEPT — log-scale verified counts only; local doodle removed",
    "F04_infrastructure_coverage": "ACCEPT — ladders match regression (11–14 / 9–13 / 9–11 / 7–8)",
    "F05_first_served_matrix": "ACCEPT — nesting-verified compression; mixed stressed ≠ universal 50%",
    "F06_geographic_unlocks": "ACCEPT — continuous OD geometries for seven unlocks; not edge-feasibility coloring",
    "F07_operational_trajectories": "ACCEPT — B3-certified SOC + schedule; thin DEM twin axis; min SOC at true action boundary",
    "F08_reserve_margins": "ACCEPT — 97-key ECDF; unlocks starred; bins 10/11/76",
    "F09_terrain_mechanism": "ACCEPT — three panels: failure pin, DEM near failure, required vs peak/continuous power",
    "F10_refrigeration_thermal": "ACCEPT — matched cool energies + hot 58→60 / 46→48; no feasibility reversal",
    "S01_od_characterization": "ACCEPT — 18 ODs with Oujda muted",
    "S02_environmental_characterization": "ACCEPT — Casa–Agadir + Rabat–Fès DEM + grade histogram",
    "S03_payload_soc_matrix": "ACCEPT — discrete 64-cell R-T28c matrix; no interpolated frontier",
    "S04_benguerir_access_topology": "ACCEPT — dedicated local CA/AC access map from D-T04 edge IDs",
}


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
        "## Superseded outputs removed",
        "",
        "Legacy D01–D06, M01–M02, R01–R09 publication PNGs deleted after F/S package validation.",
        "",
    ]
    return "\n".join(lines)
