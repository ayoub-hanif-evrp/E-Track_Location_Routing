"""Named grade-geometry helpers. Frozen production traction stays legacy."""
from __future__ import annotations

import math

GEOMETRY_LEGACY_ASIN_HORIZONTAL = "legacy_asin_horizontal"
GEOMETRY_ASTRA_ATAN2_HORIZONTAL = "astra_atan2_horizontal"


def grade_angle_rad_horizontal(dz_m: float, dx_m: float) -> float:
    """Consistent horizontal-input grade angle: atan2(dz, dx)."""
    if dx_m <= 0:
        raise ValueError("dx_m must be positive for grade_angle_rad_horizontal")
    if not math.isfinite(dz_m) or not math.isfinite(dx_m):
        raise ValueError("dz_m and dx_m must be finite")
    return math.atan2(dz_m, dx_m)


def travel_distance_m(dx_m: float, dz_m: float, *, geometry_version: str) -> float:
    """Along-path distance used for work and travel time."""
    if geometry_version == GEOMETRY_ASTRA_ATAN2_HORIZONTAL:
        return math.hypot(float(dx_m), float(dz_m))
    if geometry_version == GEOMETRY_LEGACY_ASIN_HORIZONTAL:
        return float(dx_m)
    raise ValueError(f"unknown geometry_version {geometry_version!r}")


def physics_length_and_dz(dx_m: float, dz_m: float, *, geometry_version: str) -> tuple[float, float]:
    """Return (length used by traction, dz) for the named geometry version.

    Horizontal DEM chainage stays ``dx_m``. Corrected mode uses along-road
    ``hypot(dx, dz)`` for work and travel time. Legacy mode keeps horizontal
    length and the frozen asin grade.
    """
    if geometry_version == GEOMETRY_LEGACY_ASIN_HORIZONTAL:
        return float(dx_m), float(dz_m)
    if geometry_version != GEOMETRY_ASTRA_ATAN2_HORIZONTAL:
        raise ValueError(f"unknown geometry_version {geometry_version!r}")
    return math.hypot(float(dx_m), float(dz_m)), float(dz_m)
