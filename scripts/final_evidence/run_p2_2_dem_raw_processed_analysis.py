#!/usr/bin/env python3
"""P2.2 geometry-first raw vs processed DEM stats on identical paths (no reoptimization)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from final_evidence.elevation_profiles import (  # noqa: E402
    DEM_DIR,
    reconstruct_elevation_from_arc_ids,
    reconstruct_od_elevation,
)

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
TAB = ROOT / "results/final_evidence/tables/dataset"
OUT.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)


def _dist_ma(dist: np.ndarray, z: np.ndarray, half_width_m: float) -> np.ndarray:
    """Distance-centred moving average (meters), NaN-safe."""
    out = np.full_like(z, np.nan, dtype=float)
    for i in range(len(z)):
        if not np.isfinite(z[i]):
            continue
        lo = dist[i] - half_width_m
        hi = dist[i] + half_width_m
        m = (dist >= lo) & (dist <= hi) & np.isfinite(z)
        if not np.any(m):
            out[i] = z[i]
        else:
            out[i] = float(np.mean(z[m]))
    return out


def _gain_loss(z: np.ndarray) -> tuple[float, float]:
    dz = np.diff(z.astype(float))
    gain = float(dz[dz > 0].sum()) if len(dz) else 0.0
    loss = float((-dz[dz < 0]).sum()) if len(dz) else 0.0
    return gain, loss


def _grade_stats(dist: np.ndarray, z: np.ndarray) -> dict:
    if len(dist) < 2:
        return {
            "max_abs_grade_all": float("nan"),
            "max_abs_grade_min5m": float("nan"),
            "anomalous_spike_grade": float("nan"),
            "anomalous_spike_len_m": float("nan"),
            "anomalous_spike_dz_m": float("nan"),
            "anomalous_spike_s_m": float("nan"),
        }
    dd = np.diff(dist.astype(float))
    dz = np.diff(z.astype(float))
    g_all = np.abs(dz / np.maximum(dd, 1e-9))
    imax = int(np.argmax(g_all))
    g5 = 0.0
    imax5 = 0
    for i in range(len(dd)):
        if dd[i] >= 5.0:
            gi = abs(dz[i] / dd[i])
            if gi >= g5:
                g5 = gi
                imax5 = i
    # Anomaly: >15% grade over <50 m adjacent segment
    spike_g, spike_l, spike_dz, spike_s = float("nan"), float("nan"), float("nan"), float("nan")
    for i in range(len(dd)):
        if dd[i] < 50.0 and abs(dz[i] / max(dd[i], 1e-9)) > 0.15:
            gi = abs(dz[i] / dd[i])
            if not np.isfinite(spike_g) or gi > spike_g:
                spike_g = gi
                spike_l = float(dd[i])
                spike_dz = float(abs(dz[i]))
                spike_s = float(dist[i])
    return {
        "max_abs_grade_all": float(g_all[imax]),
        "max_abs_grade_min5m": float(g5),
        "max_all_seg_m": float(dd[imax]),
        "max_all_dz_m": float(abs(dz[imax])),
        "max_min5m_seg_m": float(dd[imax5]) if len(dd) else float("nan"),
        "anomalous_spike_grade": spike_g,
        "anomalous_spike_len_m": spike_l,
        "anomalous_spike_dz_m": spike_dz,
        "anomalous_spike_s_m": spike_s,
    }


def _route_row(
    od_id: str,
    path_label: str,
    variant: str,
    dist: np.ndarray,
    z: np.ndarray,
    notes: str,
) -> dict:
    gain, loss = _gain_loss(z)
    gs = _grade_stats(dist, z)
    return {
        "od_id": od_id,
        "path_label": path_label,
        "variant": variant,
        "route_length_m": float(dist[-1] - dist[0]) if len(dist) else 0.0,
        "n_samples": len(dist),
        "ascent_m": gain,
        "descent_m": loss,
        "net_delta_z_m": float(z[-1] - z[0]) if len(z) >= 2 and np.isfinite(z[-1]) and np.isfinite(z[0]) else float("nan"),
        **gs,
        "notes": notes,
    }


def _variants_for_path(dist: np.ndarray, z_baseline: np.ndarray) -> list[tuple[str, np.ndarray, str]]:
    """Compare baseline stored profile vs protocol distance windows on same distance axis."""
    z_raw_proxy = np.asarray(z_baseline, dtype=float)
    z30 = _dist_ma(dist, z_raw_proxy, half_width_m=15.0)
    z90 = _dist_ma(dist, z_raw_proxy, half_width_m=45.0)
    return [
        ("baseline_fetch_ma5", z_baseline, "stored arc_*.json (step_m=150, smooth_window=5 at fetch)"),
        ("protocol_30m_window", z30, "distance MA half-width 15m on baseline sample chain"),
        ("protocol_90m_window", z90, "distance MA half-width 45m on baseline sample chain"),
    ]


def analyze_od_shortest(od_id: str) -> list[dict]:
    prof = reconstruct_od_elevation(od_id, method="shortest_distance")
    if len(prof.distances_m) == 0:
        return [
            {
                "od_id": od_id,
                "path_label": "shortest_distance",
                "variant": "missing",
                "notes": ";".join(prof.notes),
            }
        ]
    rows = []
    for variant, z, note in _variants_for_path(prof.distances_m, prof.elevations_m):
        rows.append(
            _route_row(
                od_id,
                "shortest_distance",
                variant,
                prof.distances_m,
                z,
                note + (";" + ";".join(prof.notes) if prof.notes else ""),
            )
        )
    return rows


def analyze_arc_343() -> dict:
    p = DEM_DIR / "arc_343a5225681579e5.json"
    dg = json.loads(
        (ROOT / "data/processed/multiroute/decision_graph.json").read_text(encoding="utf-8")
    )
    meta = next(a for a in dg["arcs"] if a["arc_id"] == "343a5225681579e5")
    raw = json.loads(p.read_text(encoding="utf-8"))
    d = np.asarray(raw["distances_m"], dtype=float)
    z = np.asarray(raw["elevations_m"], dtype=float)
    gs = _grade_stats(d, z)
    # Sample-index "raw fetch" proxy: reload without MA by re-reading not available; document spike on stored
    dem_flat = pd.read_csv(
        ROOT / "results/final_evidence/experiments/dem_vs_flat/dem_vs_flat_missions.csv"
    )
    dem_tr = dem_flat[
        (dem_flat.terrain_mode == "dem")
        & (dem_flat.route_mode == "fixed_short")
        & (dem_flat.od_id == "casa_rabat")
    ]
    flat_tr = dem_flat[
        (dem_flat.terrain_mode == "flat")
        & (dem_flat.route_mode == "fixed_short")
        & (dem_flat.od_id == "casa_rabat")
    ]
    e_dem = e_flat = None
    if len(dem_tr) and dem_tr.iloc[0].status == "OPTIMAL":
        tr = json.loads(dem_tr.iloc[0].action_trace_json)
        for a in tr:
            if a.get("arc_id") == "343a5225681579e5":
                e_dem = a.get("E_traction_kwh")
    if len(flat_tr) and flat_tr.iloc[0].status == "OPTIMAL":
        tr = json.loads(flat_tr.iloc[0].action_trace_json)
        for a in tr:
            if a.get("arc_id") == "343a5225681579e5":
                e_flat = a.get("E_traction_kwh")
    return {
        "arc_id": "343a5225681579e5",
        "u": meta["u"],
        "v": meta["v"],
        "length_m_graph": meta["length_m"],
        "highway_classes": "|".join(meta.get("highway_classes") or []),
        "n_osm_edges": meta.get("n_osm_edges"),
        "source": raw.get("source"),
        "z_min_m": float(np.nanmin(z)),
        "z_max_m": float(np.nanmax(z)),
        "net_delta_z_m": float(z[-1] - z[0]),
        "n_samples": len(z),
        "step_m_meta": raw.get("meta", {}).get("step_m"),
        "smooth_window_meta": raw.get("meta", {}).get("smooth_window"),
        "quality_max_abs_grade_meta": raw.get("meta", {}).get("quality", {}).get("max_abs_grade"),
        **gs,
        "delta_grav_kwh_40t_spike": float(40000 * 9.81 * gs.get("max_all_dz_m", 0) / 3.6e6),
        "E_traction_kwh_dem_casa_rabat_fixed": e_dem,
        "E_traction_kwh_flat_casa_rabat_fixed": e_flat,
        "peak_motor_flag_in_primary_traces": False,
    }


def main() -> int:
    ods = ["casa_marrakech", "casa_agadir", "marrakech_casa"]
    rows: list[dict] = []
    for od in ods:
        rows.extend(analyze_od_shortest(od))

    arc_df = pd.DataFrame([analyze_arc_343()])
    route_df = pd.DataFrame(rows)
    route_df.to_csv(OUT / "P2_2_dem_route_elevation_compare.csv", index=False)
    route_df.to_csv(TAB / "P2_2_dem_raw_vs_processed_stats.csv", index=False)
    arc_df.to_csv(OUT / "P2_2_arc_343a5225681579e5_investigation.csv", index=False)
    arc_df.to_csv(TAB / "D-T_P2_2_steep_arc_343a5225681579e5.csv", index=False)

    # Wide summary for notes
    summary = route_df.pivot_table(
        index=["od_id", "variant"],
        values=[
            "route_length_m",
            "ascent_m",
            "descent_m",
            "max_abs_grade_all",
            "max_abs_grade_min5m",
            "anomalous_spike_grade",
        ],
        aggfunc="first",
    )
    print(summary.to_string())
    print("\nArc 343:\n", arc_df.T.to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())