#!/usr/bin/env python3
"""M2 (referee 2026-11-29 mandatory completion): GLO-30 processed profiles.

Executes the predeclared protocol in P2_2_dem_processing_protocol.md:
- densify each stored macro-arc polyline at step_m=30 (native GLO-30 posting),
- sample cached COP-DEM GLO-30 tiles (no grade clip, NaNs diagnosed),
- nominal processed profile: centred distance moving average, width 30 m,
- sensitivity processed profile: centred distance moving average, width 90 m.

Outputs two NEW profile directories (the stored baseline is never rewritten):
- data/processed/multiroute/elevation_glo30_ma30/arc_{id}.json
- data/processed/multiroute/elevation_glo30_ma90/arc_{id}.json
plus a build report with per-arc sampling coverage.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.energy.terrain import (  # noqa: E402
    densify_linestring,
    sample_elevations_rasterio,
)

SRC = ROOT / "data/processed/multiroute/elevation"
TILES = sorted((ROOT / "data/raw/dem/glo30").glob("*.tif"))
OUT30 = ROOT / "data/processed/multiroute/elevation_glo30_ma30"
OUT90 = ROOT / "data/processed/multiroute/elevation_glo30_ma90"
REPORT = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_11_29/M2_dem_profile_build_report.json"
)
STEP_M = 30.0


def _distances_m(pts: list[tuple[float, float]]) -> np.ndarray:
    """Cumulative geodesic distance along densified points."""
    from morocco_etruck.energy.terrain import geodesic_length_m

    d = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        d.append(d[-1] + geodesic_length_m([a, b]))
    return np.asarray(d, dtype=float)


def _distance_ma(dist: np.ndarray, z: np.ndarray, half_width_m: float) -> np.ndarray:
    """Centred distance-window mean, NaN-safe, O(n) via cumulative sums."""
    finite = np.isfinite(z)
    zf = np.where(finite, z, 0.0)
    cs = np.concatenate([[0.0], np.cumsum(zf)])
    cn = np.concatenate([[0.0], np.cumsum(finite.astype(float))])
    lo = np.searchsorted(dist, dist - half_width_m, side="left")
    hi = np.searchsorted(dist, dist + half_width_m, side="right")
    sums = cs[hi] - cs[lo]
    cnts = cn[hi] - cn[lo]
    out = np.where(cnts > 0, sums / np.maximum(cnts, 1.0), z)
    return out


def _fill_nan(z: np.ndarray) -> tuple[np.ndarray, int]:
    idx = np.arange(len(z))
    finite = np.isfinite(z)
    n_missing = int((~finite).sum())
    if n_missing == 0 or finite.sum() < 2:
        return z, n_missing
    filled = z.copy()
    filled[~finite] = np.interp(idx[~finite], idx[finite], z[finite])
    return filled, n_missing


def main() -> int:
    OUT30.mkdir(parents=True, exist_ok=True)
    OUT90.mkdir(parents=True, exist_ok=True)
    rows = []
    for f in sorted(SRC.glob("arc_*.json")):
        raw = json.loads(f.read_text(encoding="utf-8"))
        coords = [tuple(map(float, c)) for c in raw["coords_lonlat"]]
        line = LineString(coords)
        pts = densify_linestring(line, step_m=STEP_M)
        dist = _distances_m(pts)
        elev, valid = sample_elevations_rasterio(pts, TILES)
        z = np.asarray(elev, dtype=float)
        z_filled, n_missing = _fill_nan(z)
        meta_base = {
            **(raw.get("meta") or {}),
            "step_m": STEP_M,
            "n_samples": int(len(pts)),
            "resampled_from": "copdem_glo30_cached_tiles",
            "raw_nan_filled": n_missing,
            "stored_baseline_step_m": (raw.get("meta") or {}).get("step_m"),
        }
        for out_dir, half, tag in ((OUT30, 15.0, "ma30"), (OUT90, 45.0, "ma90")):
            zp = _distance_ma(dist, z_filled, half)
            payload = {
                "distances_m": [float(x) for x in dist],
                "elevations_m": [float(x) for x in zp],
                "source": f"copdem_glo30_resampled30_{tag}",
                "meta": {**meta_base, "smooth_window_m": 2.0 * half},
                "valid_mask": [bool(v) for v in valid],
                "coords_lonlat": [[float(x), float(y)] for x, y in pts],
            }
            (out_dir / f.name).write_text(json.dumps(payload), encoding="utf-8")
        rows.append(
            {
                "arc_file": f.name,
                "n_samples_30m": int(len(pts)),
                "length_m": float(dist[-1]) if len(dist) else 0.0,
                "stored_length_m": float(raw["distances_m"][-1]),
                "n_valid": int(sum(valid)),
                "n_nan_filled": n_missing,
            }
        )
        if len(rows) % 50 == 0:
            print(f"{len(rows)} arcs processed", flush=True)
    report = {
        "protocol": "P2_2_dem_processing_protocol.md (30 m densify; MA30 nominal; MA90 sensitivity)",
        "tiles": [t.name for t in TILES],
        "n_arcs": len(rows),
        "total_length_km": sum(r["length_m"] for r in rows) / 1000.0,
        "arcs_with_nan_filled": sum(1 for r in rows if r["n_nan_filled"] > 0),
        "total_nan_filled": sum(r["n_nan_filled"] for r in rows),
        "rows": rows,
    }
    REPORT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("n_arcs", "total_length_km", "arcs_with_nan_filled", "total_nan_filled")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
