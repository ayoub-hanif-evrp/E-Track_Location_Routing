#!/usr/bin/env python3
"""M1 (referee 2026-11-29 mandatory completion): expanded ERA5 weather fixtures.

Fetches the five additional sampling points (Rabat, Tangier, Fes, Settat-approx,
Benguerir-approx) for the two frozen historical dates from the same ERA5
product used by the pilot fixtures, requesting SI wind (m/s) and *surface*
pressure so WeatherPointDay fields are physically homogeneous with the pilot
fixtures (which store surface pressure, e.g. Marrakech 965 hPa).

Outputs:
- tests/fixtures/weather/{pid}_{date}.json for the five new point ids
- configs/energy/pilot_scenarios_expanded.yaml (pilot config + 8 points)
- campaign weather_raw_expanded/ raw responses + a build report JSON
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.energy.weather import vector_mean_wind  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
RAW_DIR = OUT / "weather_raw_expanded"
FIX_DIR = ROOT / "tests/fixtures/weather"
DATES = ["2025-01-15", "2025-07-15"]

NEW_POINTS = {
    "rabat_north": (34.0209, -6.8416),
    "tangier_north": (35.7595, -5.8340),
    "fes_east": (34.0181, -5.0078),
    "settat_mid": (33.0010, -7.6160),
    "benguerir_mid": (32.2400, -7.9500),
}


def fetch(pid: str, lat: float, lon: float, date: str) -> tuple[dict, str]:
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": date,
        "end_date": date,
        "hourly": "temperature_2m,surface_pressure,wind_speed_10m,wind_direction_10m",
        "wind_speed_unit": "ms",
        "timezone": "UTC",
    }
    url = "https://archive-api.open-meteo.com/v1/era5?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "etruck-research/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8")), url


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "product": "ERA5 via Open-Meteo archive-api (wind_speed_unit=ms, surface_pressure)",
        "retrieval_utc": datetime.now(timezone.utc).isoformat(),
        "dates": DATES,
        "fixtures": [],
    }
    for pid, (lat, lon) in NEW_POINTS.items():
        for date in DATES:
            raw, url = fetch(pid, lat, lon, date)
            raw_path = RAW_DIR / f"{pid}_{date}.json"
            raw_path.write_text(json.dumps(raw, indent=1), encoding="utf-8")
            h = raw["hourly"]
            temps = [float(x) for x in h["temperature_2m"]]
            press = [float(x) for x in h["surface_pressure"]]
            wspd = [float(x) for x in h["wind_speed_10m"]]
            wdir = [float(x) for x in h["wind_direction_10m"]]
            spd_mean, dir_mean = vector_mean_wind(wspd, wdir)
            fixture = {
                "point_id": pid,
                "lat": float(lat),
                "lon": float(lon),
                "date": date,
                "T_mean_c": sum(temps) / len(temps),
                "wind_speed_mean_mps": float(spd_mean),
                "wind_dir_mean_deg": float(dir_mean),
                "pressure_mean_hpa": sum(press) / len(press),
            }
            fpath = FIX_DIR / f"{pid}_{date}.json"
            fpath.write_text(json.dumps(fixture, indent=1), encoding="utf-8")
            report["fixtures"].append(
                {
                    "point_id": pid,
                    "date": date,
                    "fixture": str(fpath.relative_to(ROOT)),
                    "raw": str(raw_path.relative_to(ROOT)),
                    "raw_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                    "returned_lat": raw.get("latitude"),
                    "returned_lon": raw.get("longitude"),
                    "elevation_m": raw.get("elevation"),
                    "url": url,
                    **{k: fixture[k] for k in ("T_mean_c", "wind_speed_mean_mps", "wind_dir_mean_deg", "pressure_mean_hpa")},
                }
            )
            print(pid, date, fixture, flush=True)

    # Expanded pilot scenarios config: identical to pilot except points.
    pilot = yaml.safe_load((ROOT / "configs/energy/pilot_scenarios.yaml").read_text(encoding="utf-8"))
    pts = dict(pilot["corridor_weather_points"])
    labels = {
        "rabat_north": "Rabat-north (expanded ERA5)",
        "tangier_north": "Tangier-north (expanded ERA5)",
        "fes_east": "Fes-east (expanded ERA5)",
        "settat_mid": "Settat-mid approx (expanded ERA5)",
        "benguerir_mid": "Benguerir-mid approx (expanded ERA5)",
    }
    for pid, (lat, lon) in NEW_POINTS.items():
        pts[pid] = {"label": labels[pid], "lat": lat, "lon": lon}
    expanded = dict(pilot)
    expanded["corridor_weather_points"] = pts
    header = (
        "# Expanded weather sampling (referee 2026-11-29 M1): pilot scenarios +\n"
        "# five ERA5 points (Rabat, Tangier, Fes, Settat-approx, Benguerir-approx).\n"
        "# Same frozen dates (cool=2025-01-15, hot=2025-07-15); solver assigns the\n"
        "# nearest point per arc midpoint (CorridorWeatherDay.nearest).\n"
    )
    (ROOT / "configs/energy/pilot_scenarios_expanded.yaml").write_text(
        header + yaml.safe_dump(expanded, sort_keys=False), encoding="utf-8"
    )
    (OUT / "M1_expanded_weather_fixture_report.json").write_text(
        json.dumps(report, indent=1), encoding="utf-8"
    )
    print("expanded config written; fixtures:", len(report["fixtures"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
