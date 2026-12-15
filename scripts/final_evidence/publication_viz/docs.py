"""README and PROVENANCE_AND_QA markdown."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git_sha
from .paths import PRINCIPAL_FIGURES, SUPPLEMENTARY_FIGURES

CAPTIONS = {
    "F01_study_area_map": "Morocco study corridors (14 headline ODs) on Esri WorldStreetMap with retained candidates and Benguerir CA/AC + Larache.",
    "F02_directional_candidates": "Candidate sites colored by directed access status (entrance/exit topology).",
    "F03_benguerir_ca_access": "Benguerir CA local access: motorway, entrance (solid) and exit (dashed) edges from D-T04.",
    "F04_benguerir_ac_access": "Benguerir AC local access on the opposite carriageway.",
    "F05_od_portfolio": "Eighteen constructed ODs: shortest vs longest alternative length; Oujda rows muted.",
    "F06_network_reduction_counts": "Motorway → expanded → decision-graph node/arc counts (log scale).",
    "F07_elevation_profiles": "DEM elevation for Casablanca–Agadir and Rabat–Fès (not pavement survey).",
    "F08_charging_taper": "Research CCS taper vs constant-power duration on identical SOC intervals (R-T23b); modeled envelope, not a measured OEM curve.",
    "F09_infrastructure_ladder": "I0–I3 site ladder used in the 224-row panel.",
    "F10_coverage_ladders": "Served ODs / 14 under common 80% and mixed stressed dispatch.",
    "F11_first_served_common80": "First infrastructure rung serving each OD×vehicle (common 80%; nesting-verified).",
    "F12_first_served_stressed": "First infrastructure rung under mixed stressed SOC policy.",
    "F13_geographic_unlocks": "Continuous OD geometries for the seven strict common-protocol infrastructure unlocks.",
    "F14_unlock_mechanism": "Predecessor infeasible → successor feasible with charged site and reserve margin.",
    "F15_coverage_gains": "Stacked OD coverage gains attributed to each I-rung addition.",
    "F16_reciprocity": "First-served comparison for reciprocal OD pairs (A→B vs B→A).",
    "F17_soc_trajectory_eactros": "Matched U2: eActros Casa→Agadir · 80% · I1 · action-boundary SOC% vs executed distance.",
    "F18_soc_trajectory_volvo": "Matched U4: Volvo Casa→Agadir · 80% · I1 · action-boundary SOC% vs executed distance.",
    "F19_operational_schedules": "Matched U2/U4 driving / charging / waiting at common 80% departure SOC.",
    "F20_reserve_margins": "ECDF and vehicle strip of reserve margin (pp) for 97 unique verified feasible keys.",
    "F21_terrain_location_elevation": "First peak-power failure pin and DEM elevation near failure.",
    "F22_terrain_power_limit": "Required motor power vs peak/continuous limits at the first failure.",
    "F23_terrain_robustness": "MA30/MA90 reopt outcome counts and fixed-itinerary replay pass/fail.",
    "F24_refrigeration_thermal": "Cool refrigeration energy and hot charge-duration off→on pairs.",
    "F25_payload_matrix": "Full R-T28c categorical payload–SOC–infrastructure tested matrix (15 OPTIMAL / 48 INFEASIBLE / 1 LIMIT).",
    "F26_energy_decomposition": "Matched U2/U4 Casa→Agadir signed energy waterfall with magnified aux/refrigeration; balance residual 0.",
    "F27_corridor_energy_intensity": "Paired net kWh/km for jointly served I3 · 80% · 5.3 t B3-certified missions.",
    "F28_charging_derate_schedule": "85% charge-power derate durations and eActros 80% charge↔wait stationary substitution. Both treatments schedule_valid (R-T36); HOS clocks are not equated with legally qualifying breaks solely from wait minutes.",
    "F29_battery_capacity_controls": "Equal-SOC vs equal-initial vs equal-dispatchable battery controls (D2; hypothetical 600 kWh).",
    "F30_physics_sensitivity": "eActros Casa–Marrakech 80% min-SOC deltas under unequal physical perturbations (R-T41) — not a standardized global ranking.",
    "F31_reserve_sensitivity": "Corrected 10%/15% reserve boundary missions and Step-6 reopt vs fixed-itinerary replay.",
}

QA_NOTES = [
    "- Inspect each PNG at intended column width; OPENED below is file integrity only.",
    "- Max two panels per figure; Esri WorldStreetMap basemap on maps; no north arrow; no under-map footer.",
    "- No AI vehicle-architecture schematics (author-owned).",
    "- F17/F18/F19/F26 use matched U2/U4 80% B3-certified traces; F25 replaces aggregate negative bars.",
    "- Direction-blind ablation and Settat–Benguerir D3: qualified / categorical only — see SCIENTIFIC_ENRICHMENT_TABLES.md.",
    "- Limitations: DEM ≠ pavement; topological access ≠ HGV legality; restricted-model ≠ field feasibility.",
]

# Per-figure decisions after opening PNGs at intended column width (not auto-ACCEPT).
VISUAL_DECISIONS: dict[str, str] = {
    fid: "OPENED — retained; re-check at column width before camera-ready"
    for fid in PRINCIPAL_FIGURES + SUPPLEMENTARY_FIGURES
}
VISUAL_DECISIONS.update(
    {
        "F08_charging_taper": "ACCEPT — taper vs constant; OEM-curve caveat in caption",
        "F25_payload_matrix": "ACCEPT — external legend; verified served ≠ OPTIMAL",
        "F26_energy_decomposition": "ACCEPT — shared external legend; balance in Markdown",
        "F27_corridor_energy_intensity": "ACCEPT — city names; arc-sequence geometry flag",
        "F28_charging_derate_schedule": "ACCEPT — endpoint legend; HOS note in caption",
        "F29_battery_capacity_controls": "ACCEPT — 332.5 kWh; D2 min-SOC/charge outcomes",
        "F30_physics_sensitivity": "ACCEPT — annotations clear of y-labels",
        "F31_reserve_sensitivity": "ACCEPT — mission-level 10/15%; q=1/q=2 reopt vs fixed",
    }
)


def build_readme(out_dir: Path) -> str:
    sha = git_sha()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# E-Track Morocco — author-facing publication package",
        "",
        f"**Generated:** {ts} · **commit** `{sha}`",
        "",
        "Author-facing scientific figure package (≤2 panels each) plus grouped Markdown tables.",
        "Captions are external to PNG panels. Numerics are frozen — no new optimization solves.",
        "Map basemap: Esri WorldStreetMap via contextily. Attribution and caveats live here, not under panels.",
        "",
        "Recommended main-paper figures emphasize energy accounting, charging–scheduling interaction,",
        "reserve robustness and the seven strict infrastructure unlocks. Supplementary figures hold",
        "controlled battery/physics sensitivities that support interpretation without claiming OEM ranking.",
        "",
        "## Tables",
        "",
        "- [DATASET_TABLES.md](DATASET_TABLES.md)",
        "- [METHODOLOGY_TABLES.md](METHODOLOGY_TABLES.md)",
        "- [RESULTS_TABLES.md](RESULTS_TABLES.md) — includes RT04 energy balance and RT09 sensitivity findings",
        "- [VERIFICATION_TABLES.md](VERIFICATION_TABLES.md)",
        "- [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md)",
        "- [FIGURE_PLAN_25.md](FIGURE_PLAN_25.md)",
        "",
        "## Recommended main-paper figures",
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
        "- Do not promote historical direction-blind or withdrawn placement claims as current-protocol evidence.",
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
        "| ID | output | dpi | width_mm | pixels | sha256 | evidence | visual decision |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for fn, meta in sorted((k, v) for k, v in fig_meta.items() if k.endswith(".png")):
        fid = fn.replace(".png", "")
        digest = str(meta.get("sha256", ""))
        digest_short = digest[:16] + "…" if len(digest) > 16 else digest
        lines.append(
            f"| {fid} | figures/{fn} | {meta.get('dpi','')} | "
            f"{meta.get('width_mm','')} | {meta.get('pixels','')} | "
            f"`{digest_short}` | {meta.get('evidence_class', 'active_presentation')} | "
            f"{meta.get('visual_decision', VISUAL_DECISIONS.get(fid, 'OPENED only — re-inspect'))} |"
        )
    lines += ["", "## Scientific questions (caption registry)", ""]
    for fid in list(PRINCIPAL_FIGURES) + list(SUPPLEMENTARY_FIGURES):
        lines.append(f"- **{fid}:** {CAPTIONS.get(fid, '')}")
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
