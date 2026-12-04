#!/usr/bin/env python3
"""
Step 5 — Diagnose Agadir terrain reversals (stored vs MA30 vs MA90).

High priority requirement: preserve negative outcomes and replay the *same*
stored feasible itinerary under alternate terrain inputs to isolate the
mechanism (DEM sampling/smoothing vs solver side-effects).
"""

from __future__ import annotations

import json
import math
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
M2 = ROOT / "results/final_evidence/experiments/referee_2026_11_29/m2_dem_processed.csv"

DEM_STORED = ROOT / "data/processed/multiroute/elevation"
DEM_MA30 = ROOT / "data/processed/multiroute/elevation_glo30_ma30"
DEM_MA90 = ROOT / "data/processed/multiroute/elevation_glo30_ma90"


@dataclass(frozen=True)
class ReplayCase:
    od_id: str
    soc_frac: float
    # Optional control: include control OD for “still feasible”
    include: bool = True


CASES: list[ReplayCase] = [
    ReplayCase("casa_agadir", 0.5, True),
    ReplayCase("agadir_casa", 0.8, True),
    ReplayCase("casa_marrakech", 0.5, False),
]

TERRAINS = ["stored", "glo30_ma30", "glo30_ma90"]
TERRAINS_TEST = ["glo30_ma30", "glo30_ma90"]


def _parse_installed_list(installed_cell: Any) -> list[str]:
    if installed_cell is None or (isinstance(installed_cell, float) and math.isnan(installed_cell)):
        return []
    s = str(installed_cell).strip()
    if not s:
        return []
    # Historical CSV uses comma-joined strings; sometimes it is Python-list-like.
    if s.startswith("[") and s.endswith("]"):
        try:
            return [str(x).strip() for x in json.loads(s.replace("'", '"'))]
        except Exception:  # noqa: BLE001
            pass
    # Otherwise: comma-separated or already a single token.
    if "," in s:
        return [x.strip() for x in s.split(",") if x.strip()]
    return [s]


def _window_counts(dist_m: np.ndarray, half_width_m: float) -> np.ndarray:
    """Count of samples (output centers) within [d-half, d+half] for each center."""
    counts = np.empty(len(dist_m), dtype=int)
    for i, d0 in enumerate(dist_m):
        lo = int(np.searchsorted(dist_m, d0 - half_width_m, side="left"))
        hi = int(np.searchsorted(dist_m, d0 + half_width_m, side="right"))
        counts[i] = hi - lo
    return counts


def _weighted_grade_quantiles(grade_pct: np.ndarray, seg_len_m: np.ndarray) -> dict[str, float]:
    """Length-weighted quantiles of grade."""
    if grade_pct.size == 0:
        return {}
    x = grade_pct.astype(float)
    w = seg_len_m.astype(float)
    order = np.argsort(x)
    x = x[order]
    w = w[order]
    cw = np.cumsum(w)
    total = float(cw[-1])
    qs = [0.05, 0.25, 0.5, 0.75, 0.95]
    out: dict[str, float] = {}
    for q in qs:
        target = q * total
        idx = int(np.searchsorted(cw, target, side="left"))
        idx = min(max(idx, 0), len(x) - 1)
        out[f"q{int(q*100):02d}"] = float(x[idx])
    out["mean_weighted"] = float(np.sum(x * w) / np.sum(w))
    return out


def _arc_profile_stats(arc_id: str, *, terrain_dir: Path, half_width_m: float | None = None) -> dict[str, Any]:
    path = terrain_dir / f"arc_{arc_id}.json"
    if not path.exists():
        return {"arc_id": arc_id, "missing_profile": str(path)}
    raw = json.loads(path.read_text(encoding="utf-8"))
    dist = np.asarray(raw["distances_m"], dtype=float)
    elev = np.asarray(raw["elevations_m"], dtype=float)
    if len(dist) < 2:
        return {"arc_id": arc_id, "profile_len": int(len(dist))}
    seg_len = dist[1:] - dist[:-1]
    dz = elev[1:] - elev[:-1]
    grade_pct = 100.0 * dz / np.maximum(seg_len, 1e-9)
    ascent = float(np.sum(np.maximum(dz, 0.0)))
    descent = float(np.sum(np.maximum(-dz, 0.0)))
    max_abs_grade = float(np.max(np.abs(grade_pct)))
    # “Seam” proxy: largest single-step elevation discontinuity.
    max_elev_jump = float(np.max(np.abs(dz)))
    top_idx = np.argsort(np.abs(grade_pct))[-5:][::-1]
    top = [
        {
            "i": int(i),
            "seg_len_m": float(seg_len[i]),
            "grade_pct": float(grade_pct[i]),
            "dz_m": float(dz[i]),
        }
        for i in top_idx
    ]

    out = {
        "arc_id": arc_id,
        "n_points": int(len(dist)),
        "length_m": float(dist[-1]),
        "step_m_mean": float(np.mean(seg_len)),
        "ascent_m": ascent,
        "descent_m": descent,
        "max_abs_grade_pct": max_abs_grade,
        "max_elev_jump_m": max_elev_jump,
        "grade_quantiles_weighted_pct": _weighted_grade_quantiles(grade_pct, seg_len),
        "top_abs_grade_segments": top,
    }
    if half_width_m is not None:
        counts = _window_counts(dist, half_width_m)
        out["window_half_width_m"] = half_width_m
        out["window_counts_summary"] = {
            "min": int(counts.min()),
            "p05": int(np.quantile(counts, 0.05, method="nearest")),
            "median": int(np.median(counts)),
            "p95": int(np.quantile(counts, 0.95, method="nearest")),
            "max": int(counts.max()),
            "n": int(len(counts)),
            "endpoints_0_10pct": {
                "min": int(counts[: max(1, len(counts) // 10)].min()),
                "median": int(np.median(counts[: max(1, len(counts) // 10)])),
                "max": int(counts[: max(1, len(counts) // 10)].max()),
            },
            "interior_20_80pct": {
                "min": int(counts[int(0.2 * len(counts)) : int(0.8 * len(counts))].min()),
                "median": int(
                    np.median(counts[int(0.2 * len(counts)) : int(0.8 * len(counts))])
                ),
                "max": int(counts[int(0.2 * len(counts)) : int(0.8 * len(counts))].max()),
            },
        }
    return out


def _load_trace_actions(trace_path: Path) -> list[dict[str, Any]]:
    d = json.loads(trace_path.read_text(encoding="utf-8"))
    actions = d.get("solver_action_trace_json") or []
    if isinstance(actions, str):
        try:
            actions = json.loads(actions)
        except Exception:  # noqa: BLE001
            return []
    if not isinstance(actions, list):
        return []
    return actions


def _first_violation_action(extras_action_trace: list[dict[str, Any]]) -> dict[str, Any] | None:
    for idx, rec in enumerate(extras_action_trace):
        if rec.get("violation") is not None:
            return {"i": idx, **rec}
    return None


def _powers_summary(micros: list[dict[str, Any]]) -> dict[str, Any]:
    powers = [float(m["P_wheel_kw"]) for m in micros if m.get("P_wheel_kw") is not None]
    if not powers:
        return {"P_wheel_max_kw": None, "P_wheel_p95_kw": None, "n_samples": 0}
    ps = sorted(powers)
    pmax = float(max(ps))
    p95 = float(ps[int(math.floor(0.95 * (len(ps) - 1)))])
    return {"P_wheel_max_kw": pmax, "P_wheel_p95_kw": p95, "n_samples": len(ps)}


def main() -> int:
    df = pd.read_csv(M2)
    df["soc_frac"] = df["soc_frac"].astype(float)
    df = df[df["vehicle_key"] == "eactros_600"]
    df = df[df["terrain_profile_version"].isin(TERRAINS)]

    # Map each OD to its stored feasible row.
    by_od: dict[str, pd.Series] = {}
    for case in CASES:
        stored = df[
            (df["od_id"] == case.od_id)
            & (df["soc_frac"] == case.soc_frac)
            & (df["terrain_profile_version"] == "stored")
            & (df["status"] == "OPTIMAL")
        ]
        if stored.empty:
            raise RuntimeError(f"No stored OPTIMAL row for {case.od_id} soc={case.soc_frac}")
        by_od[case.od_id] = stored.iloc[0]

    out_dir = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step5"
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json"

    rows: list[dict[str, Any]] = []
    from protocol_prepare import prepare_mission  # noqa: E402
    from morocco_etruck.optimization.multiroute_adapter import (
        clone_physics_instance_for_subset,
    )  # noqa: E402
    from morocco_etruck.optimization.multiroute_replay import (  # noqa: E402
        continuous_replay_multiroute,
    )

    for case in CASES:
        if not case.include:
            continue
        base_row = by_od[case.od_id]
        stored_trace = Path(str(base_row["trace_path"]))
        actions = _load_trace_actions(stored_trace)
        if not actions:
            raise RuntimeError(f"Stored trace has no solver actions: {stored_trace}")

        # Record the charger nodes used in the fixed itinerary.
        charge_nodes = sorted({a.get("node") for a in actions if a.get("type") == "CHARGE" and a.get("node")})
        installed_list = _parse_installed_list(base_row.get("installed"))

        base = {
            "od_id": case.od_id,
            "soc_frac": case.soc_frac,
            "stored_objective": float(base_row["objective"]) if not pd.isna(base_row["objective"]) else None,
            "stored_trace_path": str(stored_trace),
            "installed_cell": str(base_row.get("installed")),
            "installed_list": installed_list,
            "charge_nodes_used_in_fixed_itinerary": charge_nodes,
        }

        # Prepare mission specs once per terrain version.
        terrain_preps: dict[str, dict[str, Any]] = {}
        for ver in TERRAINS_TEST:
            prep_pack = prepare_mission(
                vehicle_key=str(base_row["vehicle_key"]),
                od_id=str(base_row["od_id"]),
                payload=float(base_row["payload_kg"]),
                soc=float(base_row["soc_frac"]),
                q=int(base_row["q"]),
                time_step_min=int(base_row["time_step_min"]),
                apply_taper=bool(base_row["apply_taper"]),
                speed_patch=bool(base_row["speed_patch"]),
                refrigeration_on=bool(base_row["refrigeration_on"]),
                weather_id=str(base_row["weather_id"]),
                soc_min=float(base_row["soc_min"]) if not pd.isna(base_row["soc_min"]) else None,
                terrain_profile_version=str(ver),
                weather_points_mode=str(base_row["weather_points_mode"]),
            )
            mid = prep_pack["meta"]["mission_id"]
            terrain_preps[ver] = {"prep_pack": prep_pack, "mid": mid}

        # Replay the stored itinerary under each terrain version.
        for ver in TERRAINS_TEST:
            prep_pack = terrain_preps[ver]["prep_pack"]
            mid = terrain_preps[ver]["mid"]
            ctx = prep_pack["context"]["prepared"][mid].ctx
            tmpl = prep_pack["context"]["prepared"][mid].template
            inst = clone_physics_instance_for_subset(
                tmpl, active_stations=set(charge_nodes), name=f"replay_{case.od_id}_{ver}"
            )
            # Use stored objective as discrete_cost for report only.
            discrete_cost = int(float(base_row["objective"])) if not pd.isna(base_row["objective"]) else None
            crep, extras = continuous_replay_multiroute(
                ctx,
                inst,
                actions,
                discrete_cost=discrete_cost,
                emit_trace=True,
            )
            first_bad = _first_violation_action(extras.action_trace)
            micpow = _powers_summary(extras.micro_trace or [])

            # Profile stats for the failing arc (and one previous arc if present).
            prof_arc_ids = []
            if first_bad and first_bad.get("arc_id"):
                prof_arc_ids.append(first_bad["arc_id"])
                if first_bad["i"] > 0:
                    prev = extras.action_trace[first_bad["i"] - 1]
                    if prev.get("arc_id"):
                        prof_arc_ids.append(prev["arc_id"])
            # If success, still analyze the last drive arc for comparison.
            if not prof_arc_ids:
                last_drive = next((a for a in reversed(extras.action_trace) if a.get("action_type") == "DRIVE"), None)
                if last_drive and last_drive.get("arc_id"):
                    prof_arc_ids = [last_drive["arc_id"]]

            profile_report = []
            for aid in prof_arc_ids[:2]:
                profile_report.append(
                    {
                        "arc_id": aid,
                        "stored": _arc_profile_stats(aid, terrain_dir=DEM_STORED),
                        "ma30": _arc_profile_stats(aid, terrain_dir=DEM_MA30, half_width_m=15.0),
                        "ma90": _arc_profile_stats(aid, terrain_dir=DEM_MA90, half_width_m=45.0),
                    }
                )

            rows.append(
                {
                    **base,
                    "terrain_profile_version": ver,
                    "replay_ok": bool(crep.ok),
                    "replay_reason": crep.reason,
                    "min_soc": extras.min_soc,
                    "arrival_soc": extras.arrival_soc,
                    "n_action_trace": len(extras.action_trace),
                    "first_violation": first_bad,
                    **micpow,
                    "profile_window_and_grade_for_diag_arcs": profile_report,
                }
            )

    # Additionally, compute the “MA30 mostly-unsmoothed” window counts for two diagnostic arcs.
    diag_arcs = ["343a5225681579e5", "64f3faedd8750af7"]
    diag_out = {
        "diagnostic_arcs_window_audit": [
            {
                "arc_id": aid,
                "ma30": _arc_profile_stats(aid, terrain_dir=DEM_MA30, half_width_m=15.0),
                "ma90": _arc_profile_stats(aid, terrain_dir=DEM_MA90, half_width_m=45.0),
            }
            for aid in diag_arcs
        ]
    }

    report = {"protocol": "M2 stored-trajectory fixed-itinerary replay under stored/MA30/MA90", "rows": rows, **diag_out}
    report_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(report_path), "n_rows": len(rows)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

