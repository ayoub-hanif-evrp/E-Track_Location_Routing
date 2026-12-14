"""Repository paths and shared constants for publication visuals."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FE = ROOT / "results/final_evidence"
DEFAULT_OUT = FE / "publication"
MR = ROOT / "data/processed/multiroute"
CFG = ROOT / "configs"

FC = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14"
PV = FE / "experiments/publication_validation_2026_12_13"
RES = PV / "residual_2026_12_13"
CLOSE = FE / "experiments/referee_2026_12_07_closeout"

PANEL = FE / "tables/results/R-T37_matched_corrected_224_panel.csv"
MARGINS = FE / "tables/results/R-T44_operating_margins.csv"
UNLOCKS = FC / "g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
R28C = FE / "tables/results/R-T28c_authoritative_payload_envelope.csv"
R17 = FE / "tables/results/R-T17_refrigeration_controlled.csv"
R43B = FE / "tables/results/R-T43b_merged_thermal_adverse_step8.csv"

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

FIGURE_IDS = [
    "D01_study_area", "D02_dataset_construction", "D03_network_construction",
    "D04_od_characteristics", "D05_charging_candidates", "D06_environmental_characterization",
    "M01_vehicle_energy_architecture", "M02_experimental_design",
    "R01_infrastructure_coverage", "R02_directional_feasibility", "R03_geographic_feasibility",
    "R04_infrastructure_unlocks", "R05_operational_trajectories", "R06_reserve_margins",
    "R07_terrain_mechanism_and_robustness", "R08_payload_soc_tested_points",
    "R09_refrigeration_effects",
]