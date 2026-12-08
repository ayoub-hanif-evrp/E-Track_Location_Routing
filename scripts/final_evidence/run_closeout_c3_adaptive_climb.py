#!/usr/bin/env python3
"""Phase C3 — adaptive climbing diagnostic on frozen itineraries (non-production)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c3"
M2 = ROOT / "results/final_evidence/experiments/referee_2026_11_29/m2_dem_processed.csv"
STEP7 = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step7"
    / "STEP7_SPEED_POLICY.csv"
)

CASES = [
    ("casa_agadir", 0.5, "failure"),
    ("agadir_casa", 0.8, "failure"),
    ("casa_marrakech", 0.5, "control"),
]
TERRAINS = ("stored", "glo30_ma30", "glo30_ma90")
POLICIES = (
    ("no_adapt", False, 40.0 / 3.6),
    ("adapt_40kmh", True, 40.0 / 3.6),
)


def _parse_installed(cell: Any) -> set[str]:
    if cell is None or (isinstance(cell, float) and math.isnan(cell)):
        return set()
    s = str(cell).strip()
    if not s:
        return set()
    return {x.strip() for x in s.split(",") if x.strip()}


def _load_actions(path: Path) -> list[dict[str, Any]]:
    d = json.loads(path.read_text(encoding="utf-8"))
    acts = d.get("solver_action_trace_json") or []
    if isinstance(acts, str):
        acts = json.loads(acts)
    return list(acts) if isinstance(acts, list) else []


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    from protocol_prepare import prepare_mission  # noqa: E402
    from morocco_etruck.optimization.multiroute_adapter import (  # noqa: E402
        clone_physics_instance_for_subset,
    )
    from morocco_etruck.optimization.multiroute_replay import (  # noqa: E402
        continuous_replay_multiroute,
    )
    from witness_certify_declared_infra import effective_permitted_stations  # noqa: E402

    m2 = pd.read_csv(M2)
    m2["soc_frac"] = m2["soc_frac"].astype(float)
    rows: list[dict[str, Any]] = []

    for od_id, soc, role in CASES:
        stored = m2[
            (m2["vehicle_key"] == "eactros_600")
            & (m2["od_id"] == od_id)
            & (m2["soc_frac"] == soc)
            & (m2["terrain_profile_version"] == "stored")
            & (m2["status"] == "OPTIMAL")
        ]
        if stored.empty:
            continue
        base = stored.iloc[0]
        actions = _load_actions(Path(str(base["trace_path"])))
        installed = _parse_installed(base.get("installed"))
        for terrain in TERRAINS:
            pack = prepare_mission(
                vehicle_key=str(base["vehicle_key"]),
                od_id=str(base["od_id"]),
                payload=float(base["payload_kg"]),
                soc=float(base["soc_frac"]),
                q=int(base["q"]),
                time_step_min=int(base["time_step_min"]),
                apply_taper=bool(base["apply_taper"]),
                speed_patch=bool(base["speed_patch"]),
                refrigeration_on=bool(base["refrigeration_on"]),
                weather_id=str(base["weather_id"]),
                soc_min=float(base["soc_min"]) if not pd.isna(base["soc_min"]) else None,
                terrain_profile_version=terrain,
                weather_points_mode=str(base["weather_points_mode"]),
            )
            mid = pack["meta"]["mission_id"]
            ctx = pack["context"]["prepared"][mid].ctx
            tmpl = pack["context"]["prepared"][mid].template
            permitted = effective_permitted_stations(pack, installed)
            inst = clone_physics_instance_for_subset(
                tmpl, active_stations=set(permitted), name=f"c3_{od_id}_{terrain}"
            )
            for pol_name, adapt, vmin in POLICIES:
                ctx.adapt_speed_to_peak_power = bool(adapt)
                ctx.adapt_speed_to_continuous_power = False
                ctx.min_adapt_speed_mps = float(vmin)
                crep, extras = continuous_replay_multiroute(
                    ctx, inst, actions, emit_trace=True
                )
                first = None
                for i, a in enumerate(extras.action_trace or []):
                    if a.get("violation") is not None:
                        first = {"i": i, "arc_id": a.get("arc_id"), "violation": a.get("violation")}
                        break
                micros = [
                    m
                    for m in (extras.micro_trace or [])
                    if first and str(m.get("arc_id")) == str(first.get("arc_id"))
                ]
                speeds = [float(m["speed_mps"]) for m in micros if m.get("speed_mps") is not None]
                adapted = sum(1 for m in micros if m.get("speed_adapted"))
                powers = [float(m["P_wheel_kw"]) for m in micros if m.get("P_wheel_kw") is not None]
                rows.append(
                    {
                        "role": role,
                        "od_id": od_id,
                        "soc_frac": soc,
                        "terrain_profile_version": terrain,
                        "policy": pol_name,
                        "adapt_speed_to_peak_power": adapt,
                        "min_adapt_speed_kmh": vmin * 3.6,
                        "replay_ok": bool(crep.ok),
                        "replay_reason": crep.reason,
                        "first_violation_arc": (first or {}).get("arc_id"),
                        "first_violation": (first or {}).get("violation"),
                        "min_soc": extras.min_soc,
                        "arrival_soc": extras.arrival_soc,
                        "n_micro_on_fail_arc": len(micros),
                        "n_speed_adapted_on_fail_arc": adapted,
                        "speed_mps_min_on_fail_arc": min(speeds) if speeds else None,
                        "speed_mps_max_on_fail_arc": max(speeds) if speeds else None,
                        "P_wheel_max_kw_on_fail_arc": max(powers) if powers else None,
                        "production_policy_unchanged": True,
                    }
                )
                print(
                    f"C3 {od_id} {terrain} {pol_name} ok={crep.ok} reason={crep.reason} "
                    f"viol={(first or {}).get('violation')}",
                    flush=True,
                )

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "C3_ADAPTIVE_CLIMB_RESULTS.csv", index=False, lineterminator="\n")

    # Reference Step 7 70/90 without re-running
    step7_note = None
    if STEP7.exists():
        s7 = pd.read_csv(STEP7)
        step7_note = {
            "path": str(STEP7.relative_to(ROOT)).replace("\\", "/"),
            "n": int(len(s7)),
            "note": "Stored-terrain 70/90 + peak_adapt cells; not MA30/MA90 power cures",
        }

    # Failure-mode transitions
    transitions = []
    for (od, terr), g in df.groupby(["od_id", "terrain_profile_version"]):
        noa = g[g["policy"] == "no_adapt"]
        ada = g[g["policy"] == "adapt_40kmh"]
        if noa.empty or ada.empty:
            continue
        transitions.append(
            {
                "od_id": od,
                "terrain": terr,
                "no_adapt_violation": noa.iloc[0]["first_violation"],
                "adapt_violation": ada.iloc[0]["first_violation"],
                "no_adapt_ok": bool(noa.iloc[0]["replay_ok"]),
                "adapt_ok": bool(ada.iloc[0]["replay_ok"]),
                "mode_shift": (
                    str(noa.iloc[0]["first_violation"]) != str(ada.iloc[0]["first_violation"])
                    or bool(noa.iloc[0]["replay_ok"]) != bool(ada.iloc[0]["replay_ok"])
                ),
            }
        )

    summary = {
        "protocol": "closeout_c3_adaptive_climb_diagnostic",
        "protocol_doc": "C3_ADAPTIVE_CLIMB_PROTOCOL.md",
        "n_cells": int(len(df)),
        "n_ok": int(df["replay_ok"].sum()),
        "production_adapt_flag": False,
        "step7_70_90_reference": step7_note,
        "failure_mode_transitions": transitions,
    }
    def _clean(o: Any) -> Any:
        if isinstance(o, dict):
            return {k: _clean(v) for k, v in o.items()}
        if isinstance(o, list):
            return [_clean(v) for v in o]
        if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
            return None
        return o

    (OUT / "C3_ADAPTIVE_CLIMB_SUMMARY.json").write_text(
        json.dumps(_clean(summary), indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"C3 wrote {len(df)} cells ok={int(df['replay_ok'].sum())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
