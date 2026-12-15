"""Repository paths and shared constants for publication visuals."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FE = ROOT / "results/final_evidence"
DEFAULT_OUT = FE / "publication"
PUB_SOURCE = DEFAULT_OUT / "source_data"
DEM_PROFILE_CASA_AGADIR = PUB_SOURCE / "D-Fig5_casa_agadir_shortest_profile.csv"
DEM_PROFILE_RABAT_FES = PUB_SOURCE / "D-Fig5_rabat_fes_shortest_profile.csv"
GRADE_DIST = PUB_SOURCE / "D-Fig5_grade_distribution.csv"
MR = ROOT / "data/processed/multiroute"
CFG = ROOT / "configs"

FC = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14"
PV = FE / "experiments/publication_validation_2026_12_13"
RES = PV / "residual_2026_12_13"
CLOSE = FE / "experiments/referee_2026_12_07_closeout"
B3 = CLOSE / "phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"

PANEL = FE / "tables/results/R-T37_matched_corrected_224_panel.csv"
MARGINS = FE / "tables/results/R-T44_operating_margins.csv"
UNLOCKS = FC / "g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
R28C = FE / "tables/results/R-T28c_authoritative_payload_envelope.csv"
R17 = FE / "tables/results/R-T17_refrigeration_controlled.csv"
R43B = FE / "tables/results/R-T43b_merged_thermal_adverse_step8.csv"
THERMAL_GRID = FC / "g4_thermal/THERMAL_GRID_SENSITIVITY.csv"
THERMAL_TS1 = FC / "g4_thermal/THERMAL_TS1_RAW.csv"
DT04 = FE / "tables/dataset/D-T04_candidate_inventory.csv"
DT03 = FE / "tables/dataset/D-T03_od_inventory.csv"
DT02 = FE / "tables/dataset/D-T02_road_network_and_decision_graph_stats.csv"
DT06 = FE / "tables/dataset/D-T06_quality_checks.csv"

I_ORDER = ["I0", "I1", "I2", "I3"]
I_MAP = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}
STRESSED_ODS = {"casa_agadir", "casa_marrakech", "marrakech_agadir"}
RESERVE_FRAC = 0.10

PANEL_RECIPROCAL = [
    ("casa_agadir", "agadir_casa"),
    ("casa_marrakech", "marrakech_casa"),
    ("casa_tangier", "tangier_casa"),
    ("marrakech_agadir", "agadir_marrakech"),
    ("rabat_tangier", "tangier_rabat"),
    ("casa_rabat", "rabat_casa"),
    ("fes_rabat", "rabat_fes"),
]

HEADLINE_ODS = {
    "casa_marrakech", "casa_agadir", "marrakech_agadir", "agadir_marrakech",
    "marrakech_casa", "agadir_casa", "casa_tangier", "tangier_casa",
    "tangier_rabat", "rabat_tangier", "rabat_fes", "fes_rabat",
    "casa_rabat", "rabat_casa",
}
OUJDA_ODS = {"fes_oujda", "oujda_fes", "casa_oujda", "oujda_casa"}

MARGIN_KEY = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]
PHYS_KEY_COLS = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_tag"]

# Full 25-figure pack (max 2 panels each). No AI architecture schematics.
PRINCIPAL_FIGURES = [
    "F01_study_area_map",
    "F02_directional_candidates",
    "F03_benguerir_ca_access",
    "F04_benguerir_ac_access",
    "F05_od_portfolio",
    "F06_network_reduction_counts",
    "F07_elevation_profiles",
    "F08_charging_taper",
    "F09_infrastructure_ladder",
    "F10_coverage_ladders",
    "F11_first_served_common80",
    "F12_first_served_stressed",
    "F13_geographic_unlocks",
    "F14_unlock_mechanism",
    "F15_coverage_gains",
    "F16_reciprocity",
    "F17_soc_trajectory_eactros",
    "F18_soc_trajectory_volvo",
    "F19_operational_schedules",
    "F20_reserve_margins",
    "F21_terrain_location_elevation",
    "F22_terrain_power_limit",
    "F23_terrain_robustness",
    "F24_refrigeration_thermal",
    "F25_payload_matrix",
    "F26_energy_decomposition",
    "F27_corridor_energy_intensity",
    "F28_charging_derate_schedule",
    "F31_reserve_sensitivity",
]
SUPPLEMENTARY_FIGURES = [
    "F29_battery_capacity_controls",
    "F30_physics_sensitivity",
]
FIGURE_IDS = PRINCIPAL_FIGURES + SUPPLEMENTARY_FIGURES
