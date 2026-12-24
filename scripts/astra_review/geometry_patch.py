"""Install corrected horizontal-length physics without editing frozen sources.

DEM chainage stays on the horizontal geodesic length. Callers still pass dx.
Patched traction converts dx to along-road hypot(dx, dz) before the frozen
asin/work/time calculation. For dx > 0, asin(dz / hypot(dx, dz)) equals
atan2(dz, dx).
"""
from __future__ import annotations

import math
from typing import Any

from astra_review.geometry import GEOMETRY_ASTRA_ATAN2_HORIZONTAL

_INSTALLED = False
GEOMETRY_VERSION = GEOMETRY_ASTRA_ATAN2_HORIZONTAL


def along_road_m(dx_m: float, dz_m: float) -> float:
    return math.hypot(float(dx_m), float(dz_m))


def _redirect_drive_cache() -> None:
    """Legacy drive tables must not satisfy a corrected-geometry fingerprint."""
    import hashlib

    import morocco_etruck.optimization.drive_table_cache as cache
    import morocco_etruck.optimization.multiroute_physics as physics
    from astra_review.paths import RUN

    orig_fp = cache.build_drive_table_fingerprint
    orig_macro = physics.drive_table_for_macro
    cache_dir = RUN / "drive_tables_corrected"
    cache_dir.mkdir(parents=True, exist_ok=True)

    def fingerprint(**kwargs):
        base = orig_fp(**kwargs)
        return hashlib.sha256(f"{base}|{GEOMETRY_VERSION}".encode("utf-8")).hexdigest()

    def drive_table_for_macro(*args, **kwargs):
        kwargs["cache_dir"] = cache_dir
        return orig_macro(*args, **kwargs)

    cache.build_drive_table_fingerprint = fingerprint
    physics.build_drive_table_fingerprint = fingerprint
    physics.drive_table_for_macro = drive_table_for_macro


def install() -> str:
    global _INSTALLED
    if _INSTALLED:
        return GEOMETRY_VERSION

    import morocco_etruck.energy.simulator as simulator
    import morocco_etruck.energy.traction as traction
    import morocco_etruck.energy.transitions as transitions

    _redirect_drive_cache()

    orig_seg = traction.segment_traction_energy
    orig_wheel = traction.wheel_power_at_speed_w
    orig_drive = transitions.apply_drive

    def segment_traction_energy(*, length_m: float, dz_m: float, **kwargs: Any):
        return orig_seg(length_m=along_road_m(length_m, dz_m), dz_m=dz_m, **kwargs)

    def wheel_power_at_speed_w(*, length_m: float, dz_m: float, **kwargs: Any):
        return orig_wheel(length_m=along_road_m(length_m, dz_m), dz_m=dz_m, **kwargs)

    def apply_drive(*args: Any, **kwargs: Any):
        result = orig_drive(*args, **kwargs)
        edge = kwargs["edge"] if "edge" in kwargs else args[1]
        dx = float(edge.length_m)
        terrain = kwargs.get("terrain")
        s_cursor = float(kwargs.get("s_cursor_m", 0.0))
        dz = 0.0
        if terrain is not None and getattr(terrain, "source", "") != "flat":
            from morocco_etruck.energy.terrain import edge_dz_from_profile

            raw = edge_dz_from_profile(terrain, s_cursor, dx)
            if raw == raw:
                dz = float(raw)
        result.length_m = along_road_m(dx, dz)
        return result

    traction.segment_traction_energy = segment_traction_energy
    traction.wheel_power_at_speed_w = wheel_power_at_speed_w
    transitions.segment_traction_energy = segment_traction_energy
    transitions.apply_drive = apply_drive
    simulator.segment_traction_energy = segment_traction_energy
    # Call sites that imported apply_drive by name keep the original function
    # unless those modules are rebound. Physics still changes because the
    # original apply_drive looks up transitions.segment_traction_energy.
    try:
        import morocco_etruck.optimization.arc_preprocessing as preprocessing

        preprocessing.apply_drive = apply_drive
    except Exception:
        pass
    _INSTALLED = True
    return GEOMETRY_VERSION
