#!/usr/bin/env python3
"""Worked grade-geometry audit: horizontal geodesic length vs asin/atan2."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import math
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.traction import grade_angle_rad
from astra_review.paths import ART


def worked(dx_m: float, dz_m: float) -> dict:
    theta_asin = grade_angle_rad(dz_m, dx_m)
    theta_atan = math.atan2(dz_m, dx_m)
    ds = math.hypot(dx_m, dz_m)
    theta_asin_ds = grade_angle_rad(dz_m, ds)
    return {
        "dx_m": dx_m,
        "dz_m": dz_m,
        "ds_m": ds,
        "grade_dz_over_dx": dz_m / dx_m,
        "theta_asin_dx": theta_asin,
        "theta_atan2_dx": theta_atan,
        "theta_asin_ds": theta_asin_ds,
        "asin_dx_minus_atan2": theta_asin - theta_atan,
        "legacy_uses": "asin(clamp(dz / geodesic_horizontal_length))",
        "consistent_horizontal_input": "atan2(dz, dx) with ds=hypot(dx,dz) for travel",
    }


def main() -> int:
    out = ART / "phase1"
    out.mkdir(parents=True, exist_ok=True)
    cases = [
        worked(100.0, 10.0),
        worked(100.0, -10.0),
        worked(100.0, 0.0),
        worked(30.0, 3.0),
    ]
    (out / "grade_geometry_worked.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    print(json.dumps(cases[0], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
