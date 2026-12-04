#!/usr/bin/env python3
"""
Step 5 — extract terrain profile actually used in physics replay
for the first failing DRIVE arc (from the Step-5 replay diagnosis JSON).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

from protocol_prepare import prepare_mission  # noqa: E402

OUT_JSON = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step5"
    / "AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json"
)

M2 = ROOT / "results/final_evidence/experiments/referee_2026_11_29/m2_dem_processed.csv"


def _load_diag() -> dict[str, Any]:
    return json.loads(OUT_JSON.read_text(encoding="utf-8"))


def _arc_profile_from_any(terrain_obj: Any) -> tuple[np.ndarray, np.ndarray] | None:
    """Extract (distances_m, elevations_m) from macro.terrain."""
    if terrain_obj is None:
        return None
    if isinstance(terrain_obj, dict):
        if "distances_m" in terrain_obj and "elevations_m" in terrain_obj:
            return (
                np.asarray(terrain_obj["distances_m"], dtype=float),
                np.asarray(terrain_obj["elevations_m"], dtype=float),
            )
    for attr_d, attr_z in (("distances_m", "elevations_m"), ("dist", "z")):
        if hasattr(terrain_obj, attr_d) and hasattr(terrain_obj, attr_z):
            d = getattr(terrain_obj, attr_d)
            z = getattr(terrain_obj, attr_z)
            return np.asarray(d, dtype=float), np.asarray(z, dtype=float)
    return None


def _grade_stats(dist: np.ndarray, elev: np.ndarray) -> dict[str, float]:
    if dist.size < 2:
        return {}
    seg = dist[1:] - dist[:-1]
    dz = elev[1:] - elev[:-1]
    grade_pct = 100.0 * dz / np.maximum(seg, 1e-9)
    return {
        "n_points": int(dist.size),
        "length_m": float(dist[-1]),
        "ascent_m": float(np.sum(np.maximum(dz, 0.0))),
        "descent_m": float(np.sum(np.maximum(-dz, 0.0))),
        "max_abs_grade_pct": float(np.max(np.abs(grade_pct))),
        "mean_grade_pct": float(np.sum(grade_pct * seg) / np.sum(seg)),
        "p95_abs_grade_pct": float(np.quantile(np.abs(grade_pct), 0.95, method="nearest")),
    }


def main() -> int:
    diag = _load_diag()
    df = pd.read_csv(M2)
    df["soc_frac"] = df["soc_frac"].astype(float)
    df = df[df["vehicle_key"] == "eactros_600"]

    # Only handle rows where we have a first failing arc.
    targets = []
    for r in diag["rows"]:
        fv = r.get("first_violation") or {}
        arc_id = fv.get("arc_id")
        if not arc_id:
            continue
        targets.append(
            {
                "od_id": r["od_id"],
                "soc_frac": r["soc_frac"],
                "terrain_profile_version": r["terrain_profile_version"],
                "failing_arc_id": arc_id,
            }
        )

    out_rows = []
    for t in targets:
        stored = df[
            (df["od_id"] == t["od_id"])
            & (df["soc_frac"] == float(t["soc_frac"]))
            & (df["terrain_profile_version"] == "stored")
            & (df["status"] == "OPTIMAL")
        ]
        if stored.empty:
            raise RuntimeError(f"Missing stored OPTIMAL row for {t}")
        row = stored.iloc[0]
        prep_pack = prepare_mission(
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
            terrain_profile_version=str(t["terrain_profile_version"]),
            weather_points_mode=str(row["weather_points_mode"]),
        )
        mid = prep_pack["meta"]["mission_id"]
        ctx = prep_pack["context"]["prepared"][mid].ctx

        arc_id = str(t["failing_arc_id"])
        macro = ctx.macros_by_arc_id.get(arc_id)
        if macro is None:
            # Some macros may store arc_id differently; best-effort fallback.
            # This should not happen for primary failing arcs.
            raise RuntimeError(f"arc_id {arc_id} not found in ctx.macros_by_arc_id for {t}")

        terrain = getattr(macro, "terrain", None)
        extracted = _arc_profile_from_any(terrain)
        if extracted is None:
            extracted = _arc_profile_from_any(getattr(macro, "macro_terrain", None))
        if extracted is None:
            raise RuntimeError(f"Could not extract elevation arrays for arc {arc_id} in {t}")
        dist, elev = extracted

        out_rows.append(
            {
                **t,
                "macro_meta": getattr(macro, "meta", None),
                "terrain_stats": _grade_stats(dist, elev),
            }
        )
        print(
            f"extracted {t['od_id']} {t['terrain_profile_version']} arc={arc_id}"
        )

    out_path = (
        OUT_JSON.parent / "AGADIR_TERRAIN_FAILING_ARC_MACRO_TERRAIN_STATS.json"
    )
    out_path.write_text(json.dumps({"rows": out_rows}, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out_path), "n": len(out_rows)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

