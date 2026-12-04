#!/usr/bin/env python3
"""Step 5 completion helper: geometry/mechanism/speed sensitivity artifacts."""

from __future__ import annotations

import json
import math
import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

from morocco_etruck.energy.terrain import sample_elevations_rasterio  # noqa: E402
from morocco_etruck.optimization.multiroute_adapter import (  # noqa: E402
    clone_physics_instance_for_subset,
)
from morocco_etruck.optimization.multiroute_replay import (  # noqa: E402
    continuous_replay_multiroute,
)
from protocol_prepare import prepare_mission  # noqa: E402

M2 = ROOT / "results/final_evidence/experiments/referee_2026_11_29/m2_dem_processed.csv"
OUT_DIR = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step5"
OUT_JSON = OUT_DIR / "AGADIR_TERRAIN_STEP5_COMPLETION_REPORT.json"

DEM_STORED = ROOT / "data/processed/multiroute/elevation"
DEM_MA30 = ROOT / "data/processed/multiroute/elevation_glo30_ma30"
DEM_MA90 = ROOT / "data/processed/multiroute/elevation_glo30_ma90"
TILES = sorted((ROOT / "data/raw/dem/glo30").glob("*.tif"))


@dataclass(frozen=True)
class Case:
    od_id: str
    soc_frac: float
    role: str  # affected | control


CASES = [
    Case("casa_agadir", 0.5, "affected"),
    Case("agadir_casa", 0.8, "affected"),
    Case("casa_marrakech", 0.5, "control"),
]
TERRAINS = ["glo30_ma30", "glo30_ma90"]


def _parse_installed(installed_cell: Any) -> list[str]:
    if installed_cell is None or (isinstance(installed_cell, float) and math.isnan(installed_cell)):
        return []
    s = str(installed_cell).strip()
    if not s:
        return []
    if s.startswith("[") and s.endswith("]"):
        try:
            return [str(x).strip() for x in json.loads(s.replace("'", '"'))]
        except Exception:  # noqa: BLE001
            pass
    return [x.strip() for x in s.split(",") if x.strip()]


def _load_actions(trace_path: Path) -> list[dict[str, Any]]:
    raw = json.loads(trace_path.read_text(encoding="utf-8"))
    actions = raw.get("solver_action_trace_json") or []
    if isinstance(actions, str):
        actions = json.loads(actions)
    return actions if isinstance(actions, list) else []


def _grade_stats(dist: np.ndarray, elev: np.ndarray) -> dict[str, Any]:
    if len(dist) < 2:
        return {"n_points": int(len(dist))}
    seg = np.maximum(dist[1:] - dist[:-1], 1e-9)
    dz = elev[1:] - elev[:-1]
    g = 100.0 * dz / seg
    return {
        "n_points": int(len(dist)),
        "length_m": float(dist[-1]),
        "ascent_m": float(np.sum(np.maximum(dz, 0.0))),
        "descent_m": float(np.sum(np.maximum(-dz, 0.0))),
        "max_abs_grade_pct": float(np.max(np.abs(g))),
        "q50_abs_grade_pct": float(np.quantile(np.abs(g), 0.5)),
        "q95_abs_grade_pct": float(np.quantile(np.abs(g), 0.95)),
    }


def _window_counts(dist: np.ndarray, half_width_m: float) -> dict[str, Any]:
    counts = np.empty(len(dist), dtype=int)
    for i, d0 in enumerate(dist):
        lo = int(np.searchsorted(dist, d0 - half_width_m, side="left"))
        hi = int(np.searchsorted(dist, d0 + half_width_m, side="right"))
        counts[i] = hi - lo
    return {
        "min": int(np.min(counts)),
        "median": int(np.median(counts)),
        "max": int(np.max(counts)),
        "p95": int(np.quantile(counts, 0.95, method="nearest")),
    }


def _first_violation(action_trace: list[dict[str, Any]]) -> dict[str, Any] | None:
    for i, a in enumerate(action_trace):
        if a.get("violation") is not None:
            return {"i": i, **a}
    return None


def _micro_power_summary(micros: list[dict[str, Any]], peak_kw: float) -> dict[str, Any]:
    p = np.asarray([float(m.get("P_wheel_kw")) for m in micros if m.get("P_wheel_kw") is not None], dtype=float)
    if p.size == 0:
        return {"n": 0}
    return {
        "n": int(p.size),
        "P_wheel_max_kw": float(np.max(p)),
        "P_wheel_p95_kw": float(np.quantile(p, 0.95)),
        "n_above_peak": int(np.sum(p > peak_kw + 1e-9)),
        "frac_above_peak": float(np.mean(p > peak_kw + 1e-9)),
    }


def _profile_exists(terrain_dir: Path, arc_id: str) -> bool:
    return (terrain_dir / f"arc_{arc_id}.json").exists()


def _interp_rmse(a_dist: np.ndarray, a_z: np.ndarray, b_dist: np.ndarray, b_z: np.ndarray) -> dict[str, float]:
    if len(a_dist) < 2 or len(b_dist) < 2:
        return {"rmse_m": None, "max_abs_diff_m": None}
    b_interp = np.interp(a_dist, b_dist, b_z)
    d = a_z - b_interp
    return {
        "rmse_m": float(np.sqrt(np.mean(d * d))),
        "max_abs_diff_m": float(np.max(np.abs(d))),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", action="append", default=[], help="OD case id filter (repeatable)")
    ap.add_argument("--out", type=str, default=str(OUT_JSON), help="Output json path")
    args = ap.parse_args()

    selected = set(args.case or [])
    cases = [c for c in CASES if (not selected or c.od_id in selected)]
    out_path = Path(args.out)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(M2)
    df["soc_frac"] = df["soc_frac"].astype(float)
    df = df[df["vehicle_key"] == "eactros_600"]

    all_rows: list[dict[str, Any]] = []
    geom_checks: list[dict[str, Any]] = []
    processing_audit: list[dict[str, Any]] = []

    for case in cases:
        print(f"[case] {case.od_id} soc={case.soc_frac} role={case.role}", flush=True)
        stored = df[
            (df["od_id"] == case.od_id)
            & (df["soc_frac"] == case.soc_frac)
            & (df["terrain_profile_version"] == "stored")
            & (df["status"] == "OPTIMAL")
        ]
        if stored.empty:
            raise RuntimeError(f"Missing stored OPTIMAL row: {case}")
        row = stored.iloc[0]
        actions = _load_actions(Path(str(row["trace_path"])))
        if not actions:
            raise RuntimeError(f"No actions in stored trace for {case}")
        charge_nodes = sorted({a.get("node") for a in actions if a.get("type") == "CHARGE" and a.get("node")})

        prepared_by_ver: dict[str, Any] = {}
        for ver in TERRAINS:
            print(f"  [prepare] {case.od_id} {ver}", flush=True)
            prep = prepare_mission(
                vehicle_key=str(row["vehicle_key"]),
                od_id=str(row["od_id"]),
                payload=float(row["payload_kg"]),
                soc=float(row["soc_frac"]),
                q=int(row["q"]),
                time_step_min=int(row["time_step_min"]),
                apply_taper=bool(row["apply_taper"]),
                speed_patch=bool(row["speed_patch"]),
                refrigeration_on=bool(row["refrigeration_on"]),
                weather_id=str(row["weather_id"]),
                soc_min=float(row["soc_min"]) if not pd.isna(row["soc_min"]) else None,
                terrain_profile_version=ver,
                weather_points_mode=str(row["weather_points_mode"]),
            )
            mid = prep["meta"]["mission_id"]
            prepared_by_ver[ver] = prep["context"]["prepared"][mid]

        # Same-geometry/profile audit
        drive_arc_ids = [str(a.get("arc_id")) for a in actions if a.get("type") == "DRIVE" and a.get("arc_id")]
        for aid in drive_arc_ids:
            refs = {}
            for ver in TERRAINS:
                p = prepared_by_ver[ver]
                macro = p.ctx.macros_by_arc_id[str(aid)]
                refs[ver] = {
                    "u": macro.u,
                    "v": macro.v,
                    "length_m": float(macro.length_m),
                    "n_path_nodes": len(macro.path_nodes),
                    "terrain_note": str(macro.meta.get("terrain_note")),
                    "dem_ok": bool(macro.meta.get("dem_ok")),
                    "parent_arc_id": str(macro.meta.get("parent_arc_id") or ""),
                    "terrain_source": str(getattr(macro.terrain, "source", "")),
                    "profile_file_exists_child": _profile_exists(
                        DEM_MA30 if ver == "glo30_ma30" else DEM_MA90, aid
                    ),
                    "profile_file_exists_parent": _profile_exists(
                        DEM_MA30 if ver == "glo30_ma30" else DEM_MA90,
                        str(macro.meta.get("parent_arc_id") or ""),
                    ),
                }
            geom_checks.append(
                {
                    "od_id": case.od_id,
                    "soc_frac": case.soc_frac,
                    "arc_id": aid,
                    "glo30_ma30": refs["glo30_ma30"],
                    "glo30_ma90": refs["glo30_ma90"],
                    "geometry_match_uv": refs["glo30_ma30"]["u"] == refs["glo30_ma90"]["u"]
                    and refs["glo30_ma30"]["v"] == refs["glo30_ma90"]["v"],
                    "length_delta_m": abs(
                        refs["glo30_ma30"]["length_m"] - refs["glo30_ma90"]["length_m"]
                    ),
                    "path_node_delta": abs(
                        refs["glo30_ma30"]["n_path_nodes"] - refs["glo30_ma90"]["n_path_nodes"]
                    ),
                }
            )

        # Replay and speed-policy sensitivity
        for ver in TERRAINS:
            p = prepared_by_ver[ver]
            ctx = p.ctx
            tmpl = p.template
            print(f"  [replay] {case.od_id} {ver}", flush=True)
            inst = clone_physics_instance_for_subset(
                tmpl, active_stations=set(charge_nodes), name=f"step5_{case.od_id}_{ver}"
            )

            scenarios = [
                ("baseline", bool(getattr(ctx, "adapt_speed_to_peak_power", False)), bool(getattr(ctx, "adapt_speed_to_continuous_power", False)), float(getattr(ctx, "min_adapt_speed_mps", 1.0 / 3.6))),
                ("no_adapt", False, False, 1.0 / 3.6),
                ("adapt_40kmh", True, False, 40.0 / 3.6),
                ("adapt_20kmh", True, False, 20.0 / 3.6),
            ]
            for name, apeak, acont, mins in scenarios:
                print(f"    [scenario] {name}", flush=True)
                ctx.adapt_speed_to_peak_power = bool(apeak)
                ctx.adapt_speed_to_continuous_power = bool(acont)
                ctx.min_adapt_speed_mps = float(mins)
                need_trace = name == "baseline"
                crep, extras = continuous_replay_multiroute(
                    ctx, inst, actions, emit_trace=need_trace
                )
                first_bad = _first_violation(extras.action_trace)
                peak_kw = float(ctx.vehicle.peak_power_w) / 1000.0
                micro_pow = _micro_power_summary(extras.micro_trace or [], peak_kw=peak_kw)

                failing_arc_stats = None
                if first_bad and first_bad.get("arc_id"):
                    aid = str(first_bad["arc_id"])
                    macro = ctx.macros_by_arc_id[aid]
                    dist = np.asarray(getattr(macro.terrain, "distances_m"), dtype=float)
                    elev = np.asarray(getattr(macro.terrain, "elevations_m"), dtype=float)
                    failing_arc_stats = {
                        "arc_id": aid,
                        "terrain_note": str(macro.meta.get("terrain_note")),
                        "parent_arc_id": str(macro.meta.get("parent_arc_id") or ""),
                        "grade_stats": _grade_stats(dist, elev),
                        "window_counts_ma30_like": _window_counts(dist, 15.0),
                        "window_counts_ma90_like": _window_counts(dist, 45.0),
                    }

                all_rows.append(
                    {
                        "od_id": case.od_id,
                        "soc_frac": case.soc_frac,
                        "role": case.role,
                        "terrain_profile_version": ver,
                        "scenario": name,
                        "replay_ok": bool(crep.ok),
                        "replay_reason": crep.reason,
                        "first_violation": first_bad,
                        "min_soc": extras.min_soc,
                        "arrival_soc": extras.arrival_soc,
                        "peak_power_limit_kw": peak_kw,
                        "micro_power": micro_pow,
                        "energy_kwh": {
                            "traction": extras.E_traction_kwh,
                            "regen_credit": extras.E_regen_credit_kwh,
                            "aux_drive": extras.E_aux_drive_kwh,
                            "refrig_drive": extras.E_refrig_drive_kwh,
                            "aux_stationary": extras.E_aux_stationary_kwh,
                            "refrig_stationary": extras.E_refrig_stationary_kwh,
                            "charge_total": extras.charge_kwh_total,
                        },
                        "failing_arc_macro_stats": failing_arc_stats,
                    }
                )

        # S5.5 processing-vs-sampling audit on arcs up to first failure (baseline ma30)
        ma30_base = next(
            r for r in all_rows
            if r["od_id"] == case.od_id
            and abs(float(r["soc_frac"]) - float(case.soc_frac)) < 1e-12
            and r["terrain_profile_version"] == "glo30_ma30"
            and r["scenario"] == "baseline"
        )
        fail_idx = int((ma30_base.get("first_violation") or {}).get("i", len(actions) - 1))
        for i, a in enumerate(actions):
            if i > fail_idx or a.get("type") != "DRIVE" or not a.get("arc_id"):
                continue
            aid = str(a["arc_id"])
            p30 = DEM_MA30 / f"arc_{aid}.json"
            p90 = DEM_MA90 / f"arc_{aid}.json"
            pst = DEM_STORED / f"arc_{aid}.json"
            if not p30.exists() or not p90.exists():
                continue
            d30 = json.loads(p30.read_text(encoding="utf-8"))
            d90 = json.loads(p90.read_text(encoding="utf-8"))
            dist30 = np.asarray(d30["distances_m"], dtype=float)
            z30 = np.asarray(d30["elevations_m"], dtype=float)
            dist90 = np.asarray(d90["distances_m"], dtype=float)
            z90 = np.asarray(d90["elevations_m"], dtype=float)
            coords = [tuple(x) for x in d30.get("coords_lonlat", [])]
            raw_z, _valid = sample_elevations_rasterio(coords, TILES)
            zraw = np.asarray(raw_z, dtype=float)
            if np.isfinite(zraw).sum() >= 2:
                idx = np.arange(len(zraw))
                finite = np.isfinite(zraw)
                zraw[~finite] = np.interp(idx[~finite], idx[finite], zraw[finite])
            entry = {
                "od_id": case.od_id,
                "soc_frac": case.soc_frac,
                "arc_id": aid,
                "raw30_grade": _grade_stats(dist30, zraw),
                "ma30_grade": _grade_stats(dist30, z30),
                "ma90_grade": _grade_stats(dist90, z90),
                "raw30_vs_ma30": _interp_rmse(dist30, zraw, dist30, z30),
                "raw30_vs_ma90": _interp_rmse(dist30, zraw, dist90, z90),
            }
            if pst.exists():
                dst = json.loads(pst.read_text(encoding="utf-8"))
                dist_st = np.asarray(dst["distances_m"], dtype=float)
                z_st = np.asarray(dst["elevations_m"], dtype=float)
                entry["stored_vs_raw30"] = _interp_rmse(dist30, zraw, dist_st, z_st)
            processing_audit.append(entry)

    def _sanitize(x: Any) -> Any:
        if isinstance(x, float):
            if math.isnan(x) or math.isinf(x):
                return None
            return x
        if isinstance(x, dict):
            return {k: _sanitize(v) for k, v in x.items()}
        if isinstance(x, list):
            return [_sanitize(v) for v in x]
        return x

    out = {
        "protocol": "Step5 completion: geometry/profile audit + arc mechanism + bounded replay speed sensitivity",
        "cases": [c.od_id for c in cases],
        "rows": all_rows,
        "same_geometry_profile_audit": geom_checks,
        "processing_vs_sampling_audit": processing_audit,
    }
    out = _sanitize(out)
    out_path.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out_path), "rows": len(all_rows), "geom_checks": len(geom_checks), "proc_audit": len(processing_audit)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

