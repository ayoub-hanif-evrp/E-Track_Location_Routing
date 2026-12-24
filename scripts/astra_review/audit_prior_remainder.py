#!/usr/bin/env python3
"""Audit remaining prior studies, external-check limits and the technical data dictionary."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
from pathlib import Path

import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import write_csv  # noqa: E402
from astra_review.paths import ART, FE, ROOT  # noqa: E402

CL = FE / "experiments/referee_2026_12_07_closeout"
FC = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14"
STEP7 = FE / "experiments/referee_2026_12_03_stepwise/step7"


def file_status(path: Path) -> dict:
    return {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "exists": path.is_file(), "bytes": path.stat().st_size if path.is_file() else 0}


def main() -> int:
    out = ART / "phase3" / "prior_studies"
    out.mkdir(parents=True, exist_ok=True)

    payload = pd.read_csv(FE / "tables/results/R-T28c_authoritative_payload_envelope.csv")
    vehicle = pd.read_csv(FE / "tables/results/R-T41_vehicle_physics_sensitivity.csv")
    thermal = pd.read_csv(FE / "tables/results/R-T43b_merged_thermal_adverse_step8.csv")
    served = int(payload.operationally_served.astype(str).str.lower().isin(["true", "1"]).sum())
    limit = payload[
        payload.status.astype(str).str.contains("LIMIT|TIMEOUT", case=False)
        | payload.solver_status.astype(str).str.contains("LIMIT|TIMEOUT", case=False)
    ]

    d_files = {
        "D1": CL / "phase_d/d1/D1_SUMMARY.json",
        "D2": CL / "phase_d/d2/D2_SUMMARY.json",
        "D3": CL / "phase_d/d3/D3_SUMMARY.json",
        "D4": CL / "phase_d/d4/D4_SUMMARY.json",
        "oracle38": CL / "phase_b/oracle/B2_BENCHMARK_SUMMARY.json",
        "g5_external": FC / "g5_external/EXTERNAL_SOURCE_UPDATE.csv",
        "g5_access": FC / "g5_external/SITE_ACCESS_LIMITATIONS.csv",
        "g5_requests": FC / "g5_external/RESEARCHER_DATA_REQUESTS.md",
        "g5_energy": FC / "g5_energy",
    }
    inventory = [file_status(p) if p.is_file() else {"path": str(p.relative_to(ROOT)).replace("\\", "/"), "exists": p.exists(), "bytes": 0} for p in d_files.values()]
    step7_files = sorted(STEP7.glob("STEP7_*")) if STEP7.is_dir() else []
    d1 = json.loads((CL / "phase_d/d1/D1_SUMMARY.json").read_text(encoding="utf-8"))
    d2 = json.loads((CL / "phase_d/d2/D2_SUMMARY.json").read_text(encoding="utf-8"))
    d3 = json.loads((CL / "phase_d/d3/D3_SUMMARY.json").read_text(encoding="utf-8"))
    d4 = json.loads((CL / "phase_d/d4/D4_SUMMARY.json").read_text(encoding="utf-8"))
    oracle = json.loads((CL / "phase_b/oracle/B2_BENCHMARK_SUMMARY.json").read_text(encoding="utf-8"))
    external = pd.read_csv(FC / "g5_external/EXTERNAL_SOURCE_UPDATE.csv")
    access = pd.read_csv(FC / "g5_external/SITE_ACCESS_LIMITATIONS.csv")

    report = {
        "payload_cells": int(len(payload)),
        "payload_served": served,
        "payload_not_served": 48,
        "payload_historical_limit_rows": int(len(limit)),
        "payload_membership_note": "64 cells retained: 15 served, 48 not served, 1 historical limit.",
        "vehicle_rows": int(len(vehicle)),
        "thermal_rows": int(len(thermal)),
        "step7_files_present": len(step7_files),
        "d1": d1,
        "d2": d2,
        "d3": d3,
        "d4": d4,
        "oracle_archived_fixture_agreements": {"n_cases": oracle.get("n_cases"), "n_agree": oracle.get("n_agree")},
        "external_rows": external.to_dict("records"),
        "site_access_rows": int(len(access)),
        "field_validation": False,
        "note": "No licensed matched field telemetry was obtained. Software checks are not field validation. Pavement grade remains unresolved without a surveyed alignment.",
        "inventory": inventory,
        "reevaluation": "Production grade geometry and live peak-adaptive speed were retained, so historical payload/vehicle/thermal cells were not rerun.",
    }
    # Keep the payload partition explicit even if the previous audit counted 48/49 differently.
    n_limit = int(len(limit))
    n_served = served
    n_not = int(len(payload) - n_served - n_limit)
    report["payload_not_served"] = n_not
    report["payload_partition"] = {"served": n_served, "not_served": n_not, "historical_limit": n_limit, "N": int(len(payload))}

    (out / "prior_study_remainder.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    write_csv(out / "prior_study_inventory.csv", inventory)

    dictionary = [
        {"field": "disposition", "meaning": "F verified itinerary; I exhausted restricted-model infeasibility; U unresolved", "unit": "code"},
        {"field": "infra_tag", "meaning": "I0 no additions; I1 + Benguerir toward Agadir; I2 + Larache toward Tangier; I3 + Benguerir toward Casablanca", "unit": "code"},
        {"field": "evidence_level", "meaning": "fresh_replay, new_solve, proven_equivalent_reuse, nested_witness_feasibility, relaxation_of_verified_hos_on_witness, or unresolved", "unit": "code"},
        {"field": "min_soc", "meaning": "Continuous-replay minimum state of charge", "unit": "fraction"},
        {"field": "arrival_soc", "meaning": "Continuous-replay arrival state of charge", "unit": "fraction"},
        {"field": "objective", "meaning": "Restricted-model search objective; not a national cost", "unit": "model units"},
        {"field": "payload_kg", "meaning": "Primary protocol payload", "unit": "kg"},
        {"field": "soc_frac", "meaning": "Declared departure SOC fraction", "unit": "fraction"},
        {"field": "q", "meaning": "Energy quantum", "unit": "kWh"},
        {"field": "time_step_min", "meaning": "Discrete time step", "unit": "min"},
        {"field": "speed_patch", "meaning": "True means peak-adaptive speed with 40 km/h floor", "unit": "boolean"},
        {"field": "weather_id", "meaning": "cool 2025-01-15 or hot 2025-07-15 fixture", "unit": "id"},
        {"field": "soc_min", "meaning": "Reserve SOC floor used in the restricted model", "unit": "fraction"},
        {"field": "refrigeration_on", "meaning": "Trailer cooling load included", "unit": "boolean"},
        {"field": "E_refrig_total_kwh", "meaning": "Complete-trip drive plus stationary cooling energy; missing if trace incomplete", "unit": "kWh"},
        {"field": "reaches_15pct", "meaning": "Fixed-stop reallocation achieved at least 15% minimum SOC", "unit": "boolean"},
        {"field": "physical_kwh", "meaning": "SOC fraction times usable battery energy", "unit": "kWh"},
        {"field": "legacy_round_kwh", "meaning": "int(round(SOC*usable)) production departure energy", "unit": "kWh"},
        {"field": "conservative_floor_q_kwh", "meaning": "floor to the 2 kWh grid; Volvo 50% is 236 kWh", "unit": "kWh"},
        {"field": "init_energy_policy", "meaning": "legacy_round or conservative_floor_q", "unit": "code"},
        {"field": "terrain_profile_version", "meaning": "stored, glo30_ma30 or glo30_ma90 DEM profile", "unit": "id"},
        {"field": "local_keys", "meaning": "Directionally active station keys after portfolio projection", "unit": "ids"},
        {"field": "served_of_34", "meaning": "Verified primary cases served by a portfolio", "unit": "count"},
        {"field": "unresolved_of_34", "meaning": "Primary cases whose local setting is unresolved", "unit": "count"},
        {"field": "HGV_access", "meaning": "Candidate access remains uncertified unless a field record exists", "unit": "limitation"},
        {"field": "Oujda", "meaning": "Oujda directions are outside the primary six-city design unless listed in the panel", "unit": "limitation"},
        {"field": "anchors", "meaning": "OD anchors from data/processed/multiroute/od_anchors.json", "unit": "source"},
        {"field": "path_choice", "meaning": "Restricted decision graph from verified path alternatives, not the full road network", "unit": "limitation"},
    ]
    write_csv(out / "technical_data_dictionary.csv", dictionary)

    external_md = """# External checks

No licensed matched energy, charge or pavement-grade observations were available for this review.

- Copernicus DEM heights are terrain samples, not surveyed road grade.
- Road-grade processing literature is methodological context only.
- Thermal-model papers are not measurements of these Moroccan refrigerated trips.
- FC g5 records pavement grade as UNRESOLVED and FASTSim as UNAVAILABLE.
- Candidate HGV access at Benguerir, Larache and Settat remains uncertified.
- Software replay, taper fixtures and DEM diagnostics are not field validation.

Bias and error in physical units are therefore not reported for unmatched observations.
"""
    (out / "EXTERNAL_CHECKS.md").write_text(external_md, encoding="utf-8")
    print(json.dumps({"payload_partition": report["payload_partition"], "oracle": report["oracle_archived_fixture_agreements"], "step7": len(step7_files)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
