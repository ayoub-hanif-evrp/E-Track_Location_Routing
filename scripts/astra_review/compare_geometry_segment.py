#!/usr/bin/env python3
"""End-to-end grade comparison on one stored DEM micro-segment.

Horizontal DEM chainage is the geodesic length. Corrected physics uses
atan2(dz, dx) and hypot(dx, dz). Grade-work identity is reported separately
from travel time and traction energy.
"""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import math

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.traction import grade_angle_rad, segment_traction_energy
from morocco_etruck.energy.vehicle import load_vehicle
from astra_review.geometry import (
    GEOMETRY_ASTRA_ATAN2_HORIZONTAL,
    GEOMETRY_LEGACY_ASIN_HORIZONTAL,
    grade_angle_rad_horizontal,
    physics_length_and_dz,
)
from astra_review.paths import ROOT, RUN

ARC = "de460fd517a844be"


def _legacy_then_corrected(dx: float, dz: float, vehicle, *, v_mps: float, mass_kg: float) -> dict:
    theta_legacy = grade_angle_rad(dz, dx)
    theta_corr = grade_angle_rad_horizontal(dz, dx)
    ds, _ = physics_length_and_dz(dx, dz, geometry_version=GEOMETRY_ASTRA_ATAN2_HORIZONTAL)
    common = dict(
        dz_m=dz,
        mass_kg=mass_kg,
        v_mps=v_mps,
        wind_along_travel_mps=0.0,
        rho_kg_m3=1.225,
        vehicle=vehicle,
        soc=0.8,
    )
    legacy = segment_traction_energy(length_m=dx, **common)
    corrected = segment_traction_energy(length_m=ds, **common)
    work_legacy = math.sin(theta_legacy) * dx
    work_corr = math.sin(theta_corr) * ds
    return {
        "dx_m": dx,
        "dz_m": dz,
        "ds_m": ds,
        "theta_legacy_asin_dx": theta_legacy,
        "theta_atan2": theta_corr,
        "theta_abs_delta_rad": abs(theta_legacy - theta_corr),
        "grade_work_legacy_m": work_legacy,
        "grade_work_corrected_m": work_corr,
        "grade_work_delta_m": work_corr - work_legacy,
        "dt_legacy_s": legacy.dt_s,
        "dt_corrected_s": corrected.dt_s,
        "dt_delta_s": corrected.dt_s - legacy.dt_s,
        "E_legacy_j": legacy.E_batt_trac_j,
        "E_corrected_j": corrected.E_batt_trac_j,
        "E_delta_j": corrected.E_batt_trac_j - legacy.E_batt_trac_j,
        "speed_mps": v_mps,
    }


def main() -> int:
    profile = ROOT / "data/processed/multiroute/elevation" / f"arc_{ARC}.json"
    blob = json.loads(profile.read_text(encoding="utf-8"))
    d = [float(x) for x in blob["distances_m"]]
    z = [float(x) for x in blob["elevations_m"]]
    vehicle = load_vehicle(ROOT / "configs/vehicles/eactros_600.yaml")
    mass_kg = 11700.0 + 8000.0 + 5300.0
    v_mps = 80.0 / 3.6
    segs = []
    max_grade_i = 0
    max_abs = -1.0
    for i in range(1, len(d)):
        dx = d[i] - d[i - 1]
        dz = z[i] - z[i - 1]
        if dx <= 0:
            continue
        if abs(dz / dx) > max_abs:
            max_abs = abs(dz / dx)
            max_grade_i = i
    # Compare a steep stored sample and a near-flat sample.
    samples = []
    for label, i in (("steepest", max_grade_i), ("first_positive", 1)):
        dx = d[i] - d[i - 1]
        dz = z[i] - z[i - 1]
        rec = _legacy_then_corrected(dx, dz, vehicle, v_mps=v_mps, mass_kg=mass_kg)
        rec["label"] = label
        rec["sample_index"] = i
        samples.append(rec)
        segs.append(rec)

    # Aggregate path totals under both length conventions.
    tot = {
        "n_segments": 0,
        "dx_m": 0.0,
        "ds_m": 0.0,
        "E_legacy_j": 0.0,
        "E_corrected_j": 0.0,
        "dt_legacy_s": 0.0,
        "dt_corrected_s": 0.0,
        "grade_work_delta_m": 0.0,
        "max_theta_abs_delta_rad": 0.0,
    }
    for i in range(1, len(d)):
        dx = d[i] - d[i - 1]
        dz = z[i] - z[i - 1]
        if dx <= 0:
            continue
        rec = _legacy_then_corrected(dx, dz, vehicle, v_mps=v_mps, mass_kg=mass_kg)
        tot["n_segments"] += 1
        tot["dx_m"] += dx
        tot["ds_m"] += rec["ds_m"]
        tot["E_legacy_j"] += rec["E_legacy_j"]
        tot["E_corrected_j"] += rec["E_corrected_j"]
        tot["dt_legacy_s"] += rec["dt_legacy_s"]
        tot["dt_corrected_s"] += rec["dt_corrected_s"]
        tot["grade_work_delta_m"] += rec["grade_work_delta_m"]
        tot["max_theta_abs_delta_rad"] = max(tot["max_theta_abs_delta_rad"], rec["theta_abs_delta_rad"])

    report = {
        "arc_id": ARC,
        "profile": str(profile.relative_to(ROOT)).replace("\\", "/"),
        "length_semantics": "WGS84 geodesic horizontal chainage",
        "legacy_mode": GEOMETRY_LEGACY_ASIN_HORIZONTAL,
        "corrected_mode": GEOMETRY_ASTRA_ATAN2_HORIZONTAL,
        "dem_chainage": "horizontal dx preserved; corrected mode does not rescale chainage",
        "samples": samples,
        "path_totals": tot,
        "physics_changed": abs(tot["E_corrected_j"] - tot["E_legacy_j"]) > 1.0
        or abs(tot["dt_corrected_s"] - tot["dt_legacy_s"]) > 1e-6,
        "note": "Grade-work identity does not validate speed or travel time.",
        "profile_meta": blob.get("meta") or {},
        "smooth_window": (blob.get("meta") or {}).get("smooth_window"),
        "step_m": (blob.get("meta") or {}).get("step_m"),
        "n_samples": len(d),
    }
    RUN.mkdir(parents=True, exist_ok=True)
    dest = RUN / "geometry_segment_compare.json"
    dest.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"physics_changed": report["physics_changed"], "path_totals": tot}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
