"""README and PROVENANCE_AND_QA markdown."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git_sha
from .paths import PRINCIPAL_FIGURES, SUPPLEMENTARY_FIGURES

CAPTIONS = {
    "F01_study_area_charging": "Moroccan study corridors with retained directional charging candidates; Benguerir CA/AC insets show inventory coordinates and entrance/exit edge sequences.",
    "F02_dataset_decision_graph": "Verified network-stage counts and a local contraction example from OSM nodes to retained decision endpoints.",
    "F03_vehicle_architecture": "Configuration A energy architecture and research CCS taper envelopes (manufacturer vs assumed parameters tabulated separately).",
    "F04_infrastructure_coverage": "Served directional ODs out of 14 under common 80% SOC and mixed stressed dispatch (I0–I3).",
    "F05_first_served_matrix": "Nesting-verified first infrastructure configuration serving each OD×vehicle (— = not served through I3).",
    "F06_geographic_unlocks": "Three added directional sites and schematic offset OD arrows for the seven strict infrastructure unlocks.",
    "F07_operational_trajectories": "Two B3-certified traces: elevation context, action-boundary SOC, and driving/charging time schedule.",
    "F08_reserve_margins": "Empirical CDF and vehicle strip of reserve margin (pp) for 97 unique certified feasible keys; unlocks highlighted.",
    "F09_terrain_mechanism": "Agadir-corridor context, DEM elevation profile, first-failure/power summary, and C4 matched robustness counts.",
    "F10_refrigeration_thermal": "Matched cool refrigeration off→on energies and hot charge-duration off→on pairs (no feasibility reversal).",
    "S01_od_characterization": "All 18 constructed directional ODs: shortest vs longest alternative lengths; Oujda-related rows muted.",
    "S02_environmental_characterization": "Representative elevation profile and segment grade histogram (DEM-derived, not pavement survey).",
    "S03_payload_soc_matrix": "Discrete R-T28c tested payload/SOC/infrastructure outcomes (no interpolated frontier).",
}

QA_NOTES = [
    "- Inspect each PNG at intended column width; OPENED below is file integrity only, not scientific acceptance.",
    "- F01 Benguerir CA/AC use separate D-T04 lon/lat; entrance/exit geometries from edge ID lists.",
    "- F05 compressed matrix requires nesting verification (implemented in generator).",
    "- F07 traces resolved via B3_SERVED_KEY_CERTIFICATION (exact rows), not filename globs.",
    "- F08 uses 97 unique physical keys; unlocks marked from STRICT_INFRA_UNLOCKS.",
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
        "- Main paper: F01–F10.",
        "- Supplement: S01–S03.",
        "- Obsolete D/M/R publication PNGs are deleted by the builder once F/S outputs exist.",
        "",
    ]
    return "\n".join(lines)


VISUAL_DECISIONS = {
    "F01_study_area_charging": "ACCEPT — separate Benguerir CA/AC coords; entrance/exit edge sequences in tight insets; retained candidates neutral",
    "F02_dataset_decision_graph": "ACCEPT — verified counts + local contraction example (not triplicate national maps)",
    "F03_vehicle_architecture": "ACCEPT — config-A schematic + research taper envelopes; parameters in methodology tables",
    "F04_infrastructure_coverage": "ACCEPT — ladders match regression (11–14 / 9–13 / 9–11 / 7–8)",
    "F05_first_served_matrix": "ACCEPT — nesting-verified compression; mixed stressed ≠ universal 50%",
    "F06_geographic_unlocks": "ACCEPT — schematic offset OD arrows for seven unlocks; not edge-feasibility coloring",
    "F07_operational_trajectories": "ACCEPT — B3-certified traces; distance for elev/SOC; time for schedule; min SOC not forced to destination",
    "F08_reserve_margins": "ACCEPT — 97-key ECDF; unlocks starred; bins 10/11/76",
    "F09_terrain_mechanism": "ACCEPT — peak-power first failure on Agadir corridor; MA30/MA90 elevation; separate 20/16/18 denominators",
    "F10_refrigeration_thermal": "ACCEPT — matched cool energies + hot 58→60 / 46→48; no feasibility reversal",
    "S01_od_characterization": "ACCEPT — 18 ODs with Oujda muted",
    "S02_environmental_characterization": "ACCEPT — DEM profile + grade histogram (extreme grades retained)",
    "S03_payload_soc_matrix": "ACCEPT — discrete 64-cell R-T28c matrix; no interpolated frontier",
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
