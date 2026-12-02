#!/usr/bin/env python3
"""P0.1 — Instrument the warm→synthetic weather failure and prove hot loads."""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from morocco_etruck.optimization.morocco_adapter import load_weather  # noqa: E402
from morocco_etruck.optimization.multiroute_physics import (  # noqa: E402
    load_weather_for_multiroute,
)
import yaml  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
PILOT = ROOT / "configs/optimization/morocco_pilot.yaml"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load(PILOT.read_text(encoding="utf-8"))
    report: dict = {"mechanism": [], "tests": {}}

    # 1) Unknown warm key
    try:
        load_weather(cfg, weather_id="warm", root=ROOT)
        report["tests"]["warm_keyerror"] = {"passed": False, "error": "did not raise"}
    except KeyError as e:
        report["tests"]["warm_keyerror"] = {"passed": True, "message": str(e)}
        report["mechanism"].append(
            "load_weather raises KeyError for weather_id='warm' (not in pilot_scenarios.yaml)"
        )

    # 2) Old silent fallback path would have returned synthetic — now rejected
    try:
        load_weather_for_multiroute(
            root=ROOT, morocco_pilot_yaml=PILOT, weather_id="warm", allow_synthetic=False
        )
        report["tests"]["warm_no_synthetic"] = {"passed": False, "error": "did not raise"}
    except ValueError as e:
        report["tests"]["warm_no_synthetic"] = {"passed": True, "message": str(e)}
        report["mechanism"].append(
            "load_weather_for_multiroute(allow_synthetic=False) rejects warm instead of "
            "substituting synthetic 20°C/2 m/s/1013.25 hPa"
        )

    # 3) Valid cool / hot
    for wid in ("cool", "hot"):
        w, assumed = load_weather_for_multiroute(
            root=ROOT, morocco_pilot_yaml=PILOT, weather_id=wid, allow_synthetic=False
        )
        temps = {pid: float(p.T_mean_c) for pid, p in w.points.items()}
        report["tests"][f"load_{wid}"] = {
            "passed": not assumed and len(temps) >= 3,
            "assumed": assumed,
            "date": w.date,
            "day_id": w.day_id,
            "n_points": len(temps),
            "T_mean_c": temps,
        }
        report["mechanism"].append(
            f"{wid}: date={w.date}, n_points={len(temps)}, assumed={assumed}"
        )

    # 4) Differing cool vs hot inputs
    cool_T = report["tests"]["load_cool"]["T_mean_c"]
    hot_T = report["tests"]["load_hot"]["T_mean_c"]
    differ = cool_T != hot_T
    report["tests"]["cool_hot_differ"] = {
        "passed": differ,
        "cool": cool_T,
        "hot": hot_T,
    }

    # 5) Replay rejection of synthetic (documented historical mechanism)
    report["mechanism"].append(
        "multiroute_replay fails continuous certification when ctx.weather_assumed "
        "with reason weather_assumed_not_historical — matches R-T35 warm OPTIMAL+replay_fail"
    )
    report["root_cause"] = (
        "run_referee_p2_refrigeration_family.py used weather_id='warm'; "
        "pilot_scenarios.yaml defines only hot/cool; KeyError → former Exception catch in "
        "load_weather_for_multiroute → synthetic placeholder → search could still return "
        "OPTIMAL while continuous replay rejected weather_assumed_not_historical."
    )
    report["fix"] = "Use configured weather_id='hot' (2025-07-15 fixtures); reject unknown keys."

    all_ok = all(t.get("passed") for t in report["tests"].values())
    report["all_passed"] = all_ok
    path = OUT / "P0_1_weather_root_cause.json"
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("WROTE", path, "all_passed", all_ok)
    return 0 if all_ok else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        traceback.print_exc()
        raise SystemExit(2)
