#!/usr/bin/env python3
"""Export cool/hot fixture weather and the stationary temperature convention."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import prepare_protocol, write_csv
from astra_review.paths import ART
from astra_review.session import prepared_parts


def _points(weather) -> list[dict]:
    rows = []
    for pid, p in weather.points.items():
        rows.append(
            {
                "point_id": pid,
                "lat": p.lat,
                "lon": p.lon,
                "date": p.date,
                "T_mean_c": p.T_mean_c,
                "wind_speed_mean_mps": p.wind_speed_mean_mps,
                "wind_dir_mean_deg": p.wind_dir_mean_deg,
                "pressure_mean_hpa": p.pressure_mean_hpa,
                "humidity": None,
            }
        )
    return rows


def main() -> int:
    out = ART / "phase3" / "thermal"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = {"fixtures": {}, "stationary_convention": {}}
    for weather_id in ("cool", "hot"):
        pack = prepare_protocol(vehicle_key="eactros_600", od_id="casa_agadir", soc=0.8, weather_id=weather_id)
        ctx, _tmpl, _cfg, meta = prepared_parts(pack)
        pts = _points(ctx.weather)
        first = next(iter(ctx.weather.points.values()))
        for p in pts:
            rows.append({"weather_id": weather_id, "day_id": ctx.weather.day_id, **p})
        fridge = ctx.fridge
        summary["fixtures"][weather_id] = {
            "day_id": ctx.weather.day_id,
            "date": ctx.weather.date,
            "n_points": len(pts),
            "first_point_id": first.point_id,
            "first_point_T_mean_c": first.T_mean_c,
            "T_mean_c": [p["T_mean_c"] for p in pts],
            "humidity_available": False,
            "setpoint_c": getattr(fridge, "setpoint_c", None),
            "UA_w_per_k": getattr(fridge, "UA_w_per_k", None),
            "weather_id_meta": meta.get("weather_id"),
        }
    summary["stationary_convention"] = {
        "CHARGE": "continuous replay uses the first weather-point dict entry when inst.tru_mean_w is not positive",
        "WAIT": "continuous replay always uses the first weather-point dict entry",
        "DRIVE": "microsegments use nearest corridor weather point",
        "source": "src/morocco_etruck/optimization/multiroute_replay.py",
    }
    summary["unsupported"] = {"warm": "preparation rejects warm; not implemented"}
    write_csv(out / "weather_fixture_points.csv", rows)
    (out / "weather_thermal_audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
