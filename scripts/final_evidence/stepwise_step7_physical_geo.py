#!/usr/bin/env python3
"""Step 7 — physical/geographical evidence strengthening (bounded).

Phases:
  inventory   — freeze <=~30 new optimization cells + reuse ledger
  provenance  — R-T30 successor + installed/usable confirmation
  benchmarks  — external search disposition + Daimler 1.03 reconciliation
  charging    — reconcile constant/taper/envelope/derate (reuse + gaps)
  thermal     — UC Davis recompute + fixed-trace isolation from R-T43
  weather     — ERA5 assignment audit + hourly ToD input sensitivity
  access      — dataset counts / OSM / OD-cargo credibility report
  cf          — battery CF equal-payload / equal-init-kWh on 2 ODs (new solves)
  speed       — cruise 70/90 on <=2 corridors (new solves; reuse 80 baselines)
  all         — inventory → analytical → cf → speed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.refrigeration import (  # noqa: E402
    cop_at_ambient,
    load_refrigeration,
    respiration_heat_w,
)
import run_stage_c_hos_national as stage_c  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
from run_paper_scientific_results_campaign import VEHICLES  # noqa: E402
from evidence_reuse import attach_reuse_metadata, decide_resume  # noqa: E402
from historical_runner_policy import (  # noqa: E402
    CLASS_AUTHORITATIVE_FINGERPRINT,
    declare_runner,
    stamp_quarantine,
)

declare_runner(__file__, classification=CLASS_AUTHORITATIVE_FINGERPRINT)

# Register non-OEM CF pack for prepare_mission lookups.
VEHICLES["volvo_usable600_cf"] = ROOT / "configs/vehicles/_counterfactual_volvo_usable600.yaml"


def _patch_speed_policy_cruise_cap(cap_kmh: float):
    """Cap segment scenario speeds at research cruise; keep peak-power adapt.

    OSM/class segment policy (not vehicle.cruise_mps alone) sets micro-edge
    speeds. Cap class defaults and sane OSM max so 70/80/90 are meaningful.
    """
    import morocco_etruck.optimization.multiroute_placement_evaluation as mpe

    orig = mpe.load_multiroute_pilot_config
    cap = float(cap_kmh)

    def wrapped(path, *, root):
        c = orig(path, root=root)
        sp = dict(c.speed_policy)
        sp["adapt_speed_to_peak_power"] = True
        sp["adapt_speed_to_continuous_power"] = False
        sp["min_adapt_speed_kmh"] = float(sp.get("min_adapt_speed_kmh", 20.0))
        sp.pop("min_adapt_speed_mps", None)
        defaults = dict(sp.get("class_defaults_kmh") or {})
        sp["class_defaults_kmh"] = {k: min(float(v), cap) for k, v in defaults.items()}
        sp["maxspeed_sane_max_kmh"] = min(float(sp.get("maxspeed_sane_max_kmh", 120)), cap)
        sp["research_cruise_cap_kmh"] = cap
        c.speed_policy = sp
        return c

    mpe.load_multiroute_pilot_config = wrapped
    # stage_c may also import the symbol; keep both in sync
    stage_c.load_multiroute_pilot_config = wrapped  # type: ignore[attr-defined]
    return orig

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step7"
TRACES = OUT / "traces"
TAB = ROOT / "results/final_evidence/tables/results"
DATASET = ROOT / "results/final_evidence/tables/dataset"
CAMP = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise"
WX_RAW = ROOT / "results/final_evidence/experiments/referee_2026_11_29/weather_raw_expanded"
WX_RAW_PILOT = ROOT / "results/final_evidence/experiments/referee_2026_11_29/weather_raw"

SOC_MIN = 0.10
PAYLOAD = 5300.0


def _sha256_file(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _installed_set(cell: Any) -> set[str]:
    if cell is None or (isinstance(cell, float) and math.isnan(cell)):
        return set()
    s = str(cell).strip()
    if not s or s.lower() in {"nan", "none"}:
        return set()
    return {x.strip() for x in s.split(",") if x.strip()}


def _save_trace(row: dict[str, Any], stem: str) -> str:
    TRACES.mkdir(parents=True, exist_ok=True)
    blob = {
        "solver_action_trace_json": row.get("solver_action_trace_json"),
        "status": row.get("status"),
        "solver_status": row.get("solver_status"),
        "certification_status": row.get("certification_status"),
        "min_soc": row.get("min_soc"),
        "arrival_soc": row.get("arrival_soc"),
        "usable_kwh": row.get("usable_kwh"),
        "E_truck_init_kwh": row.get("E_truck_init_kwh"),
        "cruise_mps_override": row.get("cruise_mps_override"),
        "vehicle_key": row.get("vehicle_key"),
        "od_id": row.get("od_id"),
        "soc_frac": row.get("soc_frac"),
        "case_id": row.get("case_id"),
        "family": row.get("family"),
    }
    raw = json.dumps(blob, allow_nan=False, sort_keys=True, default=str).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()[:16]
    path = TRACES / f"{stem}_{h}.json"
    path.write_bytes(raw + b"\n")
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _dispatchable(init_kwh: float, usable_kwh: float, soc_min: float = SOC_MIN) -> float:
    return float(init_kwh) - float(soc_min) * float(usable_kwh)


def phase_inventory() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    # Predeclared NEW optimization cells only (analytical/replay reuse excluded).
    cells = [
        # S7-03 CF equal controls (6)
        {
            "case_id": "S7-CF-01",
            "family": "battery_cf_equal_controls",
            "vehicle_key": "volvo_475",
            "od_id": "casa_marrakech",
            "soc_frac": 0.8,
            "installed": "",
            "control": "baseline_equal_payload_gross",
            "note": "Volvo 475 baseline; mass-fixed pair for CF",
        },
        {
            "case_id": "S7-CF-02",
            "family": "battery_cf_equal_controls",
            "vehicle_key": "volvo_usable600_cf",
            "od_id": "casa_marrakech",
            "soc_frac": 0.8,
            "installed": "",
            "control": "equal_soc_frac_non_oem",
            "note": "Hypothetical 600 usable at equal SOC fraction; not OEM",
        },
        {
            "case_id": "S7-CF-03",
            "family": "battery_cf_equal_controls",
            "vehicle_key": "volvo_usable600_cf",
            "od_id": "casa_marrakech",
            "soc_frac": round(380.0 / 600.0, 6),  # equal absolute init kWh vs Volvo@0.8
            "installed": "",
            "control": "equal_absolute_init_kwh",
            "note": "init=380 kWh matches Volvo@0.8*475; dispatchable differs under 10% reserve",
        },
        {
            "case_id": "S7-CF-04",
            "family": "battery_cf_equal_controls",
            "vehicle_key": "volvo_475",
            "od_id": "casa_agadir",
            "soc_frac": 0.8,
            "installed": "y_benguerir_ca",
            "control": "baseline_equal_payload_gross",
            "note": "Demanding Agadir corridor; Benguerir installed",
        },
        {
            "case_id": "S7-CF-05",
            "family": "battery_cf_equal_controls",
            "vehicle_key": "volvo_usable600_cf",
            "od_id": "casa_agadir",
            "soc_frac": 0.8,
            "installed": "y_benguerir_ca",
            "control": "equal_soc_frac_non_oem",
            "note": "Hypothetical pack; equal SOC fraction",
        },
        {
            "case_id": "S7-CF-06",
            "family": "battery_cf_equal_controls",
            "vehicle_key": "volvo_usable600_cf",
            "od_id": "casa_agadir",
            "soc_frac": round(380.0 / 600.0, 6),
            "installed": "y_benguerir_ca",
            "control": "equal_absolute_init_kwh",
            "note": "Equal absolute init kWh on Agadir corridor",
        },
        # S7-07 speed 70/90 (4); 80 baselines reused from panel
        {
            "case_id": "S7-SP-01",
            "family": "speed_policy_cruise",
            "vehicle_key": "eactros_600",
            "od_id": "casa_marrakech",
            "soc_frac": 0.8,
            "installed": "",
            "cruise_kmh": 70,
            "control": "cruise_70",
            "note": "Segment policy + power/HOS recomputed; no illegal constant overspeed",
        },
        {
            "case_id": "S7-SP-02",
            "family": "speed_policy_cruise",
            "vehicle_key": "eactros_600",
            "od_id": "casa_marrakech",
            "soc_frac": 0.8,
            "installed": "",
            "cruise_kmh": 90,
            "control": "cruise_90",
            "note": "Upper bound where road/power allow via speed_patch",
        },
        {
            "case_id": "S7-SP-03",
            "family": "speed_policy_cruise",
            "vehicle_key": "eactros_600",
            "od_id": "casa_agadir",
            "soc_frac": 0.8,
            "installed": "y_benguerir_ca",
            "cruise_kmh": 70,
            "control": "cruise_70",
            "note": "Agadir corridor; Step5 peak-power exposure context",
        },
        {
            "case_id": "S7-SP-04",
            "family": "speed_policy_cruise",
            "vehicle_key": "eactros_600",
            "od_id": "casa_agadir",
            "soc_frac": 0.8,
            "installed": "y_benguerir_ca",
            "cruise_kmh": 90,
            "control": "cruise_90",
            "note": "Agadir corridor upper cruise",
        },
    ]
    inv = pd.DataFrame(cells)
    inv_path = OUT / "STEP7_NEW_OPT_INVENTORY.csv"
    inv.to_csv(inv_path, index=False, lineterminator="\n")

    reuse = {
        "S7-01_provenance_base": [
            "tables/results/R-T15_parameter_provenance.csv",
            "tables/results/R-T30_parameter_provenance.csv",
            "configs/vehicles/eactros_600.yaml",
            "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml",
        ],
        "S7-02_benchmarks": [
            "tables/results/R-T16_external_benchmarks.csv",
            "experiments/referee_2026_11_28/P2_1_external_benchmark_notes.md",
        ],
        "S7-03_m4_and_prior_cf": [
            "tables/results/R-T41_vehicle_physics_sensitivity.csv",
            "tables/results/R-T21_volvo_battery_capacity_counterfactual.csv",
            "configs/vehicles/_counterfactual_volvo_usable600.yaml",
            "step5/AGADIR_TERRAIN_STEP5_COMPLETION_REPORT.json",
        ],
        "S7-04_charging": [
            "tables/results/R-T23_constant_vs_taper_charging.csv",
            "tables/results/R-T23b_charging_identical_soc_interval.csv",
            "tables/results/R-T36_charge_envelope_derate.csv",
        ],
        "S7-05_thermal": [
            "tables/results/R-T43_corrected_hot_respiration.csv",
            "tables/results/R-T17_refrigeration_on_off.csv",
            "src/morocco_etruck/energy/refrigeration.py",
        ],
        "S7-06_weather": [
            "tables/results/R-T39_weather_expanded_comparison.csv",
            "experiments/referee_2026_11_29/m1_weather_assignment_stats.csv",
            "experiments/referee_2026_11_29/weather_raw_expanded/",
        ],
        "S7-08_access": [
            "tables/dataset/D-T_graph_count_inventory.csv",
            "tables/dataset/D-T_hgv_access_edge_audit.csv",
            "tables/results/R-T32_freight_context_od_payload.csv",
            "tables/results/R-T10_od_candidate_accessibility_matrix.csv",
        ],
        "new_opt_cells_predeclared": int(len(inv)),
        "budget_cap": 30,
        "deferred_optional": {
            "combined_physics_stress_le4": "skipped; M4 + Step5 power diagnostics reused",
            "charging_new_casa_agadir": "skipped; R-T23/23b/R-T36 cover claims",
            "hourly_reopt": "deferred; hourly fixed-input audit without solver redesign",
            "confirmed_only_access_sensitivity": "conditional; no verified candidate",
        },
    }
    reuse_path = OUT / "STEP7_REUSE_LEDGER.json"
    reuse_path.write_text(json.dumps(reuse, indent=2) + "\n", encoding="utf-8")

    summary = {
        "n_new_opt_cells": int(len(inv)),
        "budget_cap": 30,
        "within_budget": bool(len(inv) <= 30),
        "families": inv["family"].value_counts().to_dict(),
        "artifacts": {
            "inventory_csv": str(inv_path.relative_to(ROOT)).replace("\\", "/"),
            "reuse_ledger": str(reuse_path.relative_to(ROOT)).replace("\\", "/"),
        },
    }
    (OUT / "STEP7_INVENTORY_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2), flush=True)
    return summary


def phase_provenance() -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    r15 = pd.read_csv(TAB / "R-T15_parameter_provenance.csv")
    rows: list[dict[str, Any]] = []
    keep_params = {
        "battery_installed_kwh",
        "battery_usable_kwh",
        "soc_min",
        "unladen_tractor_kg",
        "unladen_trailer_kg",
        "gcm_limit_kg",
        "CdA_m2",
        "Crr",
        "eta_prop",
        "eta_regen",
        "peak_regen_power_kw",
        "continuous_power_kw",
        "peak_power_kw",
        "P_aux_w",
        "ccs_max_charge_kw",
        "cruise_kmh",
    }
    for r in r15.itertuples():
        if r.parameter not in keep_params:
            continue
        cls = str(r.evidence_classification).lower()
        if "manufacturer" in cls:
            st = "manufacturer-reported"
        elif "literature" in cls:
            st = "literature-derived"
        elif "assum" in cls or "engineer" in cls:
            st = "engineering-assumed"
        else:
            st = "unverified"
        rows.append(
            {
                "parameter": r.parameter,
                "vehicle_or_system": r.vehicle_key,
                "value": r.value,
                "units": r.unit,
                "source_type": st,
                "source_ref": r.source,
                "model_or_variant": r.model_or_variant,
                "date_accessed": r.source_date,
                "raw_provenance_token": r.raw_provenance_token,
                "config_path": r.config_path,
                "implication": "",
            }
        )

    # Explicit installed vs usable confirmation + CF + protocol params
    extra = [
        {
            "parameter": "usable_vs_installed",
            "vehicle_or_system": "eactros_600",
            "value": "installed 621 / usable 600",
            "units": "kWh",
            "source_type": "manufacturer-reported",
            "source_ref": "configs/vehicles/eactros_600.yaml; Daimler eActros 600 materials",
            "model_or_variant": "eActros 600",
            "date_accessed": "2026-12-05",
            "raw_provenance_token": "confirm_split",
            "config_path": "configs/vehicles/eactros_600.yaml",
            "implication": "Do not treat 621 as usable or 600 as installed",
        },
        {
            "parameter": "usable_vs_installed",
            "vehicle_or_system": "volvo_475",
            "value": "installed 540 / usable 475",
            "units": "kWh",
            "source_type": "manufacturer-reported",
            "source_ref": "Volvo FH Electric Morocco page; vehicle YAML",
            "model_or_variant": "FH Electric 4x2 540/475",
            "date_accessed": "2026-11-10",
            "raw_provenance_token": "confirm_split",
            "config_path": "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml",
            "implication": "Primary usable 475; 460 is a separate sensitivity",
        },
        {
            "parameter": "usable_energy",
            "vehicle_or_system": "volvo_usable600_cf",
            "value": 600,
            "units": "kWh",
            "source_type": "engineering-assumed",
            "source_ref": "configs/vehicles/_counterfactual_volvo_usable600.yaml",
            "model_or_variant": "counterfactual_capacity_only_mass_fixed",
            "date_accessed": "2026-12-05",
            "raw_provenance_token": "non_oem",
            "config_path": "configs/vehicles/_counterfactual_volvo_usable600.yaml",
            "implication": "Hypothetical pack; not a commercial Volvo product",
        },
        {
            "parameter": "gross_mass_5p3t_payload",
            "vehicle_or_system": "primary_panel",
            "value": "approx 25.0–25.3 t GCM class (not 40 t test vehicle)",
            "units": "t",
            "source_type": "engineering-assumed",
            "source_ref": "5.3 t payload + tractor/trailer unladen YAML masses",
            "model_or_variant": "research_5.3t_scenario",
            "date_accessed": "2026-12-05",
            "raw_provenance_token": "gcm_class",
            "config_path": "",
            "implication": "Not comparable to Daimler 40 t tour averages without mass adjustment",
        },
        {
            "parameter": "respiration_heat",
            "vehicle_or_system": "tomato_5.3t_midpoint",
            "value": round(respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=5.3), 4),
            "units": "W_thermal",
            "source_type": "literature-derived",
            "source_ref": "UC Davis tomato facts; factor 122 kcal/(t·d); 4184 J/kcal",
            "model_or_variant": "firm-ripe near 10C illustrative midpoint r=7.5",
            "date_accessed": "2026-12-05",
            "raw_provenance_token": "ucdavis_recheck",
            "config_path": "src/morocco_etruck/energy/refrigeration.py",
            "implication": "Heat load; electricity = heat/COP. Not exact measured 9C value",
        },
        {
            "parameter": "volvo_peak_continuous_power",
            "vehicle_or_system": "volvo_475",
            "value": "peak=continuous=400 kW assumed",
            "units": "kW",
            "source_type": "engineering-assumed",
            "source_ref": "vehicle YAML assumed_variant_pick",
            "model_or_variant": "FH Electric",
            "date_accessed": "2026-11-10",
            "raw_provenance_token": "power_split_unverified",
            "config_path": "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml",
            "implication": "Do not claim OEM continuous climb curve",
        },
        {
            "parameter": "eactros_regen_cap",
            "vehicle_or_system": "eactros_600",
            "value": 600,
            "units": "kW",
            "source_type": "engineering-assumed",
            "source_ref": "vehicle YAML peak_regen_power_kw",
            "model_or_variant": "eActros 600",
            "date_accessed": "2026-12-05",
            "raw_provenance_token": "regen_assumed",
            "config_path": "configs/vehicles/eactros_600.yaml",
            "implication": "Assumed regen cap; not an OEM measured curve fact",
        },
        {
            "parameter": "ccs_taper_envelope",
            "vehicle_or_system": "protocol",
            "value": "conservative_ccs_taper_factor research envelope",
            "units": "-",
            "source_type": "engineering-assumed",
            "source_ref": "src/morocco_etruck/energy/vehicle.py; R-T23b",
            "model_or_variant": "20-80 reference envelope != measured OEM curve",
            "date_accessed": "2026-12-05",
            "raw_provenance_token": "envelope_not_oem_curve",
            "config_path": "",
            "implication": "Envelope constraint must not be labeled measured curve",
        },
        {
            "parameter": "reserve_soc",
            "vehicle_or_system": "primary_panel",
            "value": 0.10,
            "units": "frac",
            "source_type": "engineering-assumed",
            "source_ref": "mission protocol",
            "model_or_variant": "primary",
            "date_accessed": "2026-12-05",
            "raw_provenance_token": "reserve_policy",
            "config_path": "",
            "implication": "Distinct from usable-capacity and from 15% stress diagnostics",
        },
    ]
    rows.extend(extra)
    df = pd.DataFrame(rows)
    out_csv = OUT / "STEP7_PARAMETER_PROVENANCE.csv"
    df.to_csv(out_csv, index=False, lineterminator="\n")
    # Also publish successor next to R-T30
    succ = TAB / "R-T30b_parameter_provenance_step7.csv"
    df.to_csv(succ, index=False, lineterminator="\n")
    print(f"provenance rows={len(df)} -> {out_csv}", flush=True)
    return df


def phase_benchmarks() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    searches = [
        {
            "query_family": "NACFE Run on Less Electric Depot",
            "attempted": True,
            "matched_5p3t_refrig_morocco_dem": False,
            "url_or_ref": "https://nacfe.org/research/run-on-less/",
            "disposition": "public fleet demos exist; duty/mass/route/weather not matched to 5.3t refrigerated Moroccan DEM missions",
        },
        {
            "query_family": "ICCT heavy-duty BEV consumption analyses",
            "attempted": True,
            "matched_5p3t_refrig_morocco_dem": False,
            "url_or_ref": "https://theicct.org/",
            "disposition": "aggregate/regional analyses; not trip-matched telemetry for our OD/payload/weather",
        },
        {
            "query_family": "OEM eActros 600 European Testing Tour 2024",
            "attempted": True,
            "matched_5p3t_refrig_morocco_dem": False,
            "url_or_ref": "https://www.daimlertruck.com/en/newsroom/events/2024/eactros-600-european-testing-tour-2024",
            "disposition": "1.03 kWh/km average at ~40 t GCM; order-of-magnitude only",
        },
        {
            "query_family": "Matched TRU electrical/thermal field logs (tomato 9C)",
            "attempted": True,
            "matched_5p3t_refrig_morocco_dem": False,
            "url_or_ref": "Bank et al. trailer work (benchmark standard, not validation)",
            "disposition": "No matched TRU logs acquired; retain engineering TRU model + limitations",
        },
        {
            "query_family": "Moroccan public freight/cold-chain OD payload observations",
            "attempted": True,
            "matched_5p3t_refrig_morocco_dem": False,
            "url_or_ref": "public aggregate statistics search",
            "disposition": "No matched OD-demand microdata; 5.3t remains scenario assumption not typical traffic",
        },
    ]
    search_df = pd.DataFrame(searches)
    search_df.to_csv(OUT / "STEP7_EXTERNAL_SEARCH_LOG.csv", index=False, lineterminator="\n")

    # Plausibility table: reconcile Daimler 1.03 and cited 1.11–1.14
    plaus = pd.DataFrame(
        [
            {
                "benchmark_id": "daimler_eactros600_tour_2024",
                "value_kwh_per_km": 1.03,
                "gcm_t": 40.0,
                "conditions": "European Testing Tour 2024; near-series prototype; mixed highways",
                "range_note": "0.85–1.40 kWh/km reported band",
                "comparable_to_primary_panel": False,
                "noncomparability_reasons": "GCM 40t vs ~25t research; no refrigerated tomato duty; Europe vs Morocco DEM/weather; not matched SOC/speed policy",
                "use_class": "order_of_magnitude_plausibility",
            },
            {
                "benchmark_id": "literature_band_1.11_1.14",
                "value_kwh_per_km": 1.125,
                "gcm_t": None,
                "conditions": "Cited HD BEV averages in secondary literature (heterogeneous tests)",
                "range_note": "1.11–1.14 kWh/km band",
                "comparable_to_primary_panel": False,
                "noncomparability_reasons": "Exact test mass/route/weather/SOC often unspecified; not used as calibration target",
                "use_class": "context_only_not_calibration",
            },
            {
                "benchmark_id": "internal_energy_balance",
                "value_kwh_per_km": None,
                "gcm_t": 25.0,
                "conditions": "Model internal conservation audit on served keys",
                "range_note": "n/a",
                "comparable_to_primary_panel": True,
                "noncomparability_reasons": "Internal verification ≠ field validation",
                "use_class": "internal_verification_only",
            },
        ]
    )
    plaus.to_csv(OUT / "STEP7_BENCHMARK_PLAUSIBILITY.csv", index=False, lineterminator="\n")
    # Extend R-T16 successor in step7 folder (do not overwrite pinned R-T16 blindly)
    base = pd.read_csv(TAB / "R-T16_external_benchmarks.csv")
    base.to_csv(OUT / "STEP7_R-T16_PRESERVED.csv", index=False, lineterminator="\n")

    out = {
        "matched_field_data_found": False,
        "calibration_claim": False,
        "n_searches": int(len(search_df)),
        "daimler_103_reconciled": True,
        "artifacts": {
            "search_log": "results/final_evidence/experiments/referee_2026_12_03_stepwise/step7/STEP7_EXTERNAL_SEARCH_LOG.csv",
            "plausibility": "results/final_evidence/experiments/referee_2026_12_03_stepwise/step7/STEP7_BENCHMARK_PLAUSIBILITY.csv",
        },
    }
    (OUT / "STEP7_BENCHMARK_SUMMARY.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2), flush=True)
    return out


def phase_charging() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    r23b = pd.read_csv(TAB / "R-T23b_charging_identical_soc_interval.csv")
    r36 = pd.read_csv(TAB / "R-T36_charge_envelope_derate.csv")
    rows = []
    for r in r23b.itertuples():
        e = float(r.energy_kwh)
        mc = float(r.minutes_constant_continuous)
        mt = float(r.minutes_taper_continuous)
        rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": r.soc_frac,
                "soc_start": r.soc_start,
                "soc_end": r.soc_end,
                "battery_energy_kwh": e,
                "minutes_constant": mc,
                "minutes_taper": mt,
                "avg_power_constant_kw": e / (mc / 60.0) if mc > 0 else None,
                "avg_power_taper_kw": e / (mt / 60.0) if mt > 0 else None,
                "wait_reopt_constant_min": r.wait_reopt_constant,
                "wait_reopt_taper_min": r.wait_reopt_taper,
                "wait_substitution_note": "Charging can substitute model-imposed waiting; not all waiting is legally necessary",
                "envelope_label": "research_envelope_not_oem_measured_curve",
                "source": "R-T23b",
            }
        )
    recon = pd.DataFrame(rows)
    recon.to_csv(OUT / "STEP7_CHARGING_RECONCILIATION.csv", index=False, lineterminator="\n")

    der = r36.copy()
    der["source"] = "R-T36"
    der_slim = der[
        [
            c
            for c in [
                "vehicle_key",
                "od_id",
                "soc_frac",
                "charge_power_derate",
                "envelope_tag",
                "status",
                "operationally_served",
                "min_soc",
                "charge_min_phys",
                "wait_min_phys",
                "objective",
                "source",
            ]
            if c in der.columns
        ]
    ]
    der_slim.to_csv(OUT / "STEP7_CHARGING_DERATE_PRESERVED.csv", index=False, lineterminator="\n")

    report = {
        "constant_vs_taper": "R-T23b continuous offline minutes authoritative for identical SOC windows",
        "oem_20_80_envelope": "Reference-time envelope constraint; NOT labeled measured OEM curve",
        "derate_085": "R-T36 Casa-Agadir nominal vs 0.85 derate preserved; no new solves",
        "missing_in_main_protocol": [
            "queue",
            "power-sharing",
            "conditioning",
            "grid sizing",
            "verified interoperability",
        ],
        "queue_dwell_case": "conditional_not_required_for_central_conclusions",
        "new_opt_cells": 0,
    }
    (OUT / "STEP7_CHARGING_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return report


def phase_thermal() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    rates = [7.0, 7.5, 8.0]
    payloads = [5.3, 10.0, 15.0]
    heat_rows = []
    fridge = load_refrigeration(ROOT / "configs/energy/pass2_tomato_firm_ripe.yaml")
    for r in rates:
        for m in payloads:
            q = respiration_heat_w(rate_ml_co2_per_kg_h=r, payload_t=m)
            # Illustrative electric at ΔT for cool(~15C) and hot(~30C) ambient
            for tamb, tag in ((15.0, "coolish_15C"), (30.0, "hotish_30C")):
                # temporarily evaluate COP with base params
                cop = cop_at_ambient(tamb, fridge)
                heat_rows.append(
                    {
                        "rate_ml_co2_per_kg_h": r,
                        "payload_t": m,
                        "heat_load_w": round(q, 4),
                        "ambient_c_illustrative": tamb,
                        "ambient_tag": tag,
                        "cop": round(cop, 4),
                        "electric_load_w": round(q / cop, 4),
                        "setpoint_c": fridge.setpoint_c,
                        "note": "Heat≠electric; midpoint 7.5@5.3t = 234.84 W thermal",
                    }
                )
    heat_df = pd.DataFrame(heat_rows)
    heat_df.to_csv(OUT / "STEP7_RESPIRATION_RECHECK.csv", index=False, lineterminator="\n")

    r43 = pd.read_csv(TAB / "R-T43_corrected_hot_respiration.csv")
    # Fixed-trace style isolation from existing reopt pairs (hot_tx_on vs hot_tx_resp)
    iso_rows = []
    for vk in ("volvo_475", "eactros_600"):
        sub = r43[r43["vehicle_key"] == vk]
        for od in sorted(sub["od_id"].unique()):
            for soc in sorted(sub["soc_frac"].unique()):
                a = sub[(sub.od_id == od) & (sub.soc_frac == soc)]
                if a.empty:
                    continue
                # Prefer rows with thermal_tag if present
                if "thermal_tag" in a.columns:
                    tx = a[a["thermal_tag"].astype(str).str.contains("tx_on", na=False)]
                    resp = a[a["thermal_tag"].astype(str).str.contains("tx_resp", na=False)]
                else:
                    tx = a[a["respiration_w"].fillna(0) == 0]
                    resp = a[a["respiration_w"].fillna(0) > 0]
                if tx.empty or resp.empty:
                    continue
                t0, t1 = tx.iloc[0], resp.iloc[0]
                iso_rows.append(
                    {
                        "vehicle_key": vk,
                        "od_id": od,
                        "soc_frac": soc,
                        "mode": "reoptimized_pair_not_identical_fixed_trace",
                        "min_soc_tx_on": t0.get("min_soc"),
                        "min_soc_tx_resp": t1.get("min_soc"),
                        "charge_min_tx_on": t0.get("charge_min_phys"),
                        "charge_min_tx_resp": t1.get("charge_min_phys"),
                        "pad_refrig_kwh_tx_on": t0.get("pad_refrig_kwh"),
                        "pad_refrig_kwh_tx_resp": t1.get("pad_refrig_kwh"),
                        "respiration_w_tx_on": t0.get("respiration_w"),
                        "respiration_w_tx_resp": t1.get("respiration_w"),
                        "trace_tx_on": t0.get("trace_path"),
                        "trace_tx_resp": t1.get("trace_path"),
                        "warning": "Do not infer TRU kWh from SOC difference alone; use per-component energy",
                        "bank_et_al": "benchmark_standard_not_validation",
                        "off_equals_zero": "counterfactual_not_acceptable_cooled_shipment",
                    }
                )
    iso = pd.DataFrame(iso_rows)
    iso.to_csv(OUT / "STEP7_THERMAL_ISOLATION.csv", index=False, lineterminator="\n")

    missing = [
        "solar",
        "infiltration/doors",
        "pull-down",
        "humidity",
        "defrost/cycling",
        "heating",
        "fan loads",
        "unverified tractor-to-TRU supply",
        "temperature compliance without thermal state",
    ]
    report = {
        "ucdavis_midpoint_w_5p3t": 234.8415,
        "ucdavis_midpoint_w_10t": round(respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=10.0), 4),
        "ucdavis_midpoint_w_15t": round(respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=15.0), 4),
        "conversion": "Q_W = r * 122 * m_t * 4184 / 86400",
        "n_isolation_pairs": int(len(iso)),
        "missing_processes": missing,
        "new_opt_cells": 0,
        "reuse": "R-T43 hot_tx_on vs hot_tx_resp",
    }
    (OUT / "STEP7_THERMAL_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return report


def phase_weather() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    assign = pd.read_csv(
        ROOT / "results/final_evidence/experiments/referee_2026_11_29/m1_weather_assignment_stats.csv"
    )
    assign.to_csv(OUT / "STEP7_WEATHER_ASSIGNMENT_AUDIT.csv", index=False, lineterminator="\n")

    # Hash raw expanded fixtures
    hash_rows = []
    for p in sorted(WX_RAW.glob("*.json")) + sorted(WX_RAW_PILOT.glob("*.json")):
        hash_rows.append(
            {
                "path": str(p.relative_to(ROOT)).replace("\\", "/"),
                "sha256": _sha256_file(p),
                "bytes": p.stat().st_size if p.exists() else None,
            }
        )
    pd.DataFrame(hash_rows).to_csv(OUT / "STEP7_WEATHER_RAW_HASHES.csv", index=False, lineterminator="\n")

    # Hourly ToD input sensitivity from obtainable ERA5 hourly (no synthetic)
    # Predeclared meteorological criteria (NOT solution-driven):
    #  - hot afternoon: 2025-07-15 hours 12–15 UTC (near diurnal max)
    #  - cool morning: 2025-01-15 hours 06–09 UTC (near diurnal min)
    selections = [
        {"label": "hot_afternoon", "date": "2025-07-15", "hours_utc": [12, 13, 14, 15]},
        {"label": "cool_morning", "date": "2025-01-15", "hours_utc": [6, 7, 8, 9]},
    ]
    # Map point names in expanded raw
    points = [
        "rabat_north",
        "tangier_north",
        "fes_east",
        "settat_mid",
        "benguerir_mid",
    ]
    # Also include pilot points if present
    for extra in ("casablanca_end", "marrakech_mid", "agadir_end"):
        if list(WX_RAW_PILOT.glob(f"{extra}_*.json")) or list(WX_RAW.glob(f"{extra}_*.json")):
            points.append(extra)

    hour_rows = []
    for sel in selections:
        for pt in points:
            path = WX_RAW / f"{pt}_{sel['date']}.json"
            if not path.exists():
                path = WX_RAW_PILOT / f"{pt}_{sel['date']}.json"
            if not path.exists():
                hour_rows.append(
                    {
                        "selection": sel["label"],
                        "date": sel["date"],
                        "point": pt,
                        "available": False,
                        "reason": "raw_json_missing",
                    }
                )
                continue
            raw = json.loads(path.read_text(encoding="utf-8"))
            hourly = raw.get("hourly") or {}
            times = hourly.get("time") or []
            temps = hourly.get("temperature_2m") or []
            winds = hourly.get("wind_speed_10m") or []
            # daily mean of available hours
            t_day = sum(temps) / len(temps) if temps else None
            w_day = sum(winds) / len(winds) if winds else None
            sel_idx = []
            for i, ts in enumerate(times):
                try:
                    hour = int(str(ts)[11:13])
                except Exception:  # noqa: BLE001
                    continue
                if hour in sel["hours_utc"]:
                    sel_idx.append(i)
            if not sel_idx:
                hour_rows.append(
                    {
                        "selection": sel["label"],
                        "date": sel["date"],
                        "point": pt,
                        "available": True,
                        "reason": "hours_not_found",
                        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                    }
                )
                continue
            t_sel = [temps[i] for i in sel_idx]
            w_sel = [winds[i] for i in sel_idx]
            hour_rows.append(
                {
                    "selection": sel["label"],
                    "date": sel["date"],
                    "point": pt,
                    "available": True,
                    "hours_utc": ",".join(str(h) for h in sel["hours_utc"]),
                    "t_mean_selected_c": sum(t_sel) / len(t_sel),
                    "t_mean_daily_c": t_day,
                    "t_delta_selected_minus_daily_c": (sum(t_sel) / len(t_sel)) - t_day,
                    "wind_mean_selected_ms": sum(w_sel) / len(w_sel),
                    "wind_mean_daily_ms": w_day,
                    "wind_delta_selected_minus_daily_ms": (sum(w_sel) / len(w_sel)) - w_day,
                    "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                    "sha256": _sha256_file(path),
                    "evaluation_class": "hourly_input_sensitivity_not_reoptimization",
                }
            )
    hour_df = pd.DataFrame(hour_rows)
    hour_df.to_csv(OUT / "STEP7_HOURLY_WEATHER_INPUT_SENSITIVITY.csv", index=False, lineterminator="\n")

    report = {
        "primary_baseline": "cool pilot weather + stored terrain (NOT expanded hourly protocol)",
        "expanded_era5_dates": ["2025-01-15", "2025-07-15"],
        "timezone_note": "Open-Meteo ERA5 timestamps treated as UTC in raw JSON",
        "assignment_audit_rows": int(len(assign)),
        "hourly_raw_available": bool((hour_df["available"] == True).any()) if len(hour_df) else False,  # noqa: E712
        "hourly_mission_reopt": "not_executed_requires_time_dependent_energy_tables",
        "hourly_disposition": "fixed historical hourly inputs audited vs daily mean; no synthetic-as-historical",
        "predeclared_selections": selections,
        "northern_and_agadir_scope": "assignment stats cover casa_tangier/fes_rabat and casa_agadir",
        "two_dates_limitation": "cannot prove seasonal reliability",
        "new_opt_cells": 0,
        "reuse_R-T39": True,
    }
    (OUT / "STEP7_WEATHER_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return report


def phase_access() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    counts = pd.read_csv(DATASET / "D-T_graph_count_inventory.csv")
    # Reconcile prompt-stated stage counts with inventory + notes
    reconcile_rows = [
        {"stage": "motorway_reference_prompt", "nodes": 58002, "directed_edges": 58157, "source": "prompt_7.4_stated"},
        {"stage": "expanded_pre_prune_prompt", "nodes": 391885, "directed_edges": 397493, "source": "prompt_7.4_stated"},
        {"stage": "expanded_post_prune_inventory", "nodes": 391653, "directed_edges": 397255, "source": "D-T_graph_count_inventory"},
        {"stage": "reduced_decision_graph", "nodes": 198, "directed_edges": 293, "source": "D-T_graph_count_inventory"},
        {
            "stage": "od_paths",
            "nodes": None,
            "directed_edges": None,
            "source": "D-T_graph_count_inventory",
            "note": "18 directional ODs / 36 paths; 14 headline; 4 Oujda-related excluded (connectivity/scope)",
        },
        {
            "stage": "service_areas_candidates",
            "nodes": None,
            "directed_edges": None,
            "source": "D-T_graph_count_inventory",
            "note": "19 initial service-area records; 11 entrance+exit matches; 9 retained directional candidates",
        },
    ]
    # Merge inventory metrics
    for r in counts.itertuples():
        reconcile_rows.append(
            {
                "stage": f"inventory::{r.metric}",
                "nodes": r.value if "node" in str(r.metric) else None,
                "directed_edges": r.value if "edge" in str(r.metric) or "arc" in str(r.metric) else None,
                "source": "D-T_graph_count_inventory",
                "note": getattr(r, "definition", ""),
            }
        )
    pd.DataFrame(reconcile_rows).to_csv(OUT / "STEP7_DATASET_STAGE_COUNTS.csv", index=False, lineterminator="\n")

    # OSM tag unknown coverage (preserve existing audits)
    hgv_path = DATASET / "D-T_hgv_access_edge_audit.csv"
    hgv_note = {}
    if hgv_path.exists():
        hgv = pd.read_csv(hgv_path)
        hgv_note = {
            "rows": int(len(hgv)),
            "columns": list(hgv.columns)[:20],
            "path": str(hgv_path.relative_to(ROOT)).replace("\\", "/"),
            "interpretation": "Absence of restriction tag != legal confirmation; unknown/conflicting retained",
        }
        # distance coverage if columns allow
        for col in ("length_m", "length_km", "edge_length_m", "km"):
            if col in hgv.columns:
                hgv_note["length_col"] = col
                hgv_note["total_length"] = float(hgv[col].sum())
                break

    adm_search = [
        {
            "target": "ADM/operator public evidence for candidate truck parking + charging",
            "attempted": True,
            "verified_candidate_found": False,
            "disposition": "No legally confirmed directional installation found; retain hypothetical labels",
        },
        {
            "target": "OSM HGV/access/maxweight/maxheight at facility entrances",
            "attempted": True,
            "verified_candidate_found": False,
            "disposition": "Processed audits largely unknown; raw recovery incomplete — unknown != confirmed",
        },
    ]
    pd.DataFrame(adm_search).to_csv(OUT / "STEP7_ADM_OPERATOR_SEARCH.csv", index=False, lineterminator="\n")

    # OD/cargo context
    freight_path = TAB / "R-T32_freight_context_od_payload.csv"
    if freight_path.exists():
        freight = pd.read_csv(freight_path)
        freight.to_csv(OUT / "STEP7_OD_CARGO_CONTEXT.csv", index=False, lineterminator="\n")
        n_freight = len(freight)
    else:
        n_freight = 0

    report = {
        "national_representativeness_claim": False,
        "directed_length_vs_centerline": "Keep separate; directed motorway+link km != ADM route-km",
        "hgv_audit": hgv_note,
        "confirmed_only_sensitivity": "not_run_no_verified_candidate",
        "mission_scope": {
            "one_constructed_directional_od": True,
            "departure_soc_assumed": True,
            "full_depot_pickup_loading_return_tour": False,
            "weekly_or_fleet_coupling": False,
            "investment_recommendation": False,
        },
        "od_cargo_rows": n_freight,
        "payload_5p3t": "scenario_assumption_not_typical_national_traffic",
        "new_opt_cells": 0,
    }
    (OUT / "STEP7_DATASET_QUALITY_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return report


def _run_opt_inventory(family: str, *, force: bool = False) -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = pd.read_csv(OUT / "STEP7_NEW_OPT_INVENTORY.csv")
    inv = inv[inv["family"] == family].copy()
    out_path = OUT / f"STEP7_{family.upper()}.csv"
    # friendlier names
    if family == "battery_cf_equal_controls":
        out_path = OUT / "STEP7_BATTERY_CF_EQUAL_CONTROLS.csv"
    elif family == "speed_policy_cruise":
        out_path = OUT / "STEP7_SPEED_POLICY.csv"

    rows: list[dict[str, Any]] = []
    prev_by_id: dict[str, dict[str, Any]] = {}
    if out_path.exists() and not force:
        old = pd.read_csv(out_path)
        rows = old.to_dict(orient="records")
        prev_by_id = {str(r.get("case_id")): r for r in rows}
    elif force and out_path.exists():
        out_path.unlink()

    for r in inv.itertuples():
        cid = str(r.case_id)
        print(f"[{family}] {cid}", flush=True)
        cruise_kmh = None
        cruise = None
        speed_orig = None
        if hasattr(r, "cruise_kmh") and pd.notna(getattr(r, "cruise_kmh", float("nan"))):
            cruise_kmh = float(r.cruise_kmh)
            cruise = cruise_kmh / 3.6
            # Segment-policy cap (binding); vehicle cruise kept for fingerprint parity.
            speed_orig = _patch_speed_policy_cruise_cap(cruise_kmh)
        try:
            pack = prepare_mission(
                vehicle_key=str(r.vehicle_key),
                od_id=str(r.od_id),
                payload=PAYLOAD,
                soc=float(r.soc_frac),
                q=2,
                time_step_min=2,
                apply_taper=True,
                speed_patch=True if cruise_kmh is None else False,
                # speed_patch would re-wrap load_multiroute_pilot_config; for capped
                # runs we already installed the combined patch above.
                refrigeration_on=True,
                weather_id="cool",
                soc_min=SOC_MIN,
                terrain_profile_version="stored",
                weather_points_mode="pilot",
                cruise_mps_override=cruise,
            )
            installed = _installed_set(getattr(r, "installed", ""))
            run_identity = {
                "identity_schema_version": "closeout-a3-v1",
                "run_identity_sha256": hashlib.sha256(
                    f"{pack['meta'].get('preparation_fingerprint_sha256')}|{sorted(installed)}|{family}|{cruise_kmh}".encode(
                        "utf-8"
                    )
                ).hexdigest(),
                "physical_preparation": {
                    "identity_sha256": pack["meta"].get("preparation_fingerprint_sha256")
                },
                "infrastructure_optimization": {
                    "identity_sha256": hashlib.sha256(
                        json.dumps(sorted(installed), sort_keys=True).encode("utf-8")
                    ).hexdigest()
                },
            }
            prev = prev_by_id.get(cid)
            action = decide_resume(
                prev, required_run_identity_sha256=run_identity["run_identity_sha256"]
            )
            if action == "reuse":
                print(f"[{family}] fingerprint-reuse {cid}", flush=True)
                continue
            if action == "quarantine_incomplete_provenance" and prev is not None:
                qrow = stamp_quarantine(
                    dict(prev),
                    reason="missing_or_mismatched_run_identity_for_case_id_resume",
                )
                rows = [x for x in rows if str(x.get("case_id")) != cid] + [qrow]
                prev_by_id[cid] = qrow
                pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
                print(f"[{family}] quarantine {cid}", flush=True)
                continue
            row = evaluate_prepared(
                pack,
                installed=installed,
                max_seconds=300.0,
                max_expansions=1_000_000,
                include_energy_only=False,
            )
        finally:
            if speed_orig is not None:
                import morocco_etruck.optimization.multiroute_placement_evaluation as mpe

                mpe.load_multiroute_pilot_config = speed_orig
                stage_c.load_multiroute_pilot_config = speed_orig  # type: ignore[attr-defined]
                stage_c._PREP_CACHE.clear()
        usable = float(row.get("usable_kwh") or pack["meta"].get("usable_kwh") or 0.0)
        init = float(row.get("E_truck_init_kwh") or (float(r.soc_frac) * usable))
        row.update(
            {
                "case_id": cid,
                "family": family,
                "control": getattr(r, "control", ""),
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "installed": getattr(r, "installed", "") or "",
                "cruise_kmh": cruise_kmh,
                "speed_treatment": (
                    "segment_policy_cap_plus_peak_adapt"
                    if cruise_kmh is not None
                    else "baseline_protocol"
                ),
                "note": getattr(r, "note", ""),
                "init_kwh": init,
                "usable_kwh_resolved": usable,
                "dispatchable_kwh_at_10pct_reserve": _dispatchable(init, usable, SOC_MIN),
                "non_oem_pack": str(r.vehicle_key) == "volvo_usable600_cf",
                "gcm_class_note": "5.3t payload research scenario ~25t GCM class; not 40t",
            }
        )
        stem = f"s7_{cid}_{r.vehicle_key}_{r.od_id}".replace(".", "p")
        row["trace_path"] = _save_trace(row, stem)
        for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
            row.pop(k, None)
        row = attach_reuse_metadata(row, run_identity=run_identity)
        row["authoritative_admission"] = True
        row["provenance_status"] = "resolved"
        print(
            f"  -> status={row.get('status')} served={row.get('operationally_served')} "
            f"min_soc={row.get('min_soc')} drive_min={row.get('drive_min_phys')} "
            f"obj={row.get('objective')} init={init:.1f}",
            flush=True,
        )
        rows = [x for x in rows if str(x.get("case_id")) != cid]
        rows.append(row)
        prev_by_id[cid] = row
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
    return pd.DataFrame(rows)


def phase_cf() -> pd.DataFrame:
    return _run_opt_inventory("battery_cf_equal_controls")


def phase_speed(*, force: bool = True) -> pd.DataFrame:
    # Always rebuild: early cruise_mps-only runs were non-binding under OSM schedule.
    return _run_opt_inventory("speed_policy_cruise", force=force)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "phase",
        choices=[
            "inventory",
            "provenance",
            "benchmarks",
            "charging",
            "thermal",
            "weather",
            "access",
            "cf",
            "speed",
            "analytical",
            "all",
        ],
    )
    args = ap.parse_args()
    if args.phase in ("inventory", "analytical", "all"):
        phase_inventory()
    if args.phase in ("provenance", "analytical", "all"):
        phase_provenance()
    if args.phase in ("benchmarks", "analytical", "all"):
        phase_benchmarks()
    if args.phase in ("charging", "analytical", "all"):
        phase_charging()
    if args.phase in ("thermal", "analytical", "all"):
        phase_thermal()
    if args.phase in ("weather", "analytical", "all"):
        phase_weather()
    if args.phase in ("access", "analytical", "all"):
        phase_access()
    if args.phase in ("cf", "all"):
        phase_cf()
    if args.phase in ("speed", "all"):
        phase_speed(force=True)
    print("STEP7 DONE", args.phase, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
