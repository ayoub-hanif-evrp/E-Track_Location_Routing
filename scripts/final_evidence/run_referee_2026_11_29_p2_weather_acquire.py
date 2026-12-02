#!/usr/bin/env python3
"""P2.1 — Attempt ERA5 historical weather acquisition via Open-Meteo archive API.

If network/API fails, record the blocker and stop (do not fabricate points).
"""
from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
RAW = OUT / "weather_raw"
TAB = ROOT / "results/final_evidence/tables/dataset"

# Deduplicated ~0.25° ERA5 cells covering corridors + north/east
POINTS = [
    ("casablanca", 33.5731, -7.5898),
    ("rabat", 34.0209, -6.8416),
    ("tangier", 35.7595, -5.8340),
    ("fes", 34.0181, -5.0078),
    ("marrakech", 31.6295, -7.9811),
    ("agadir", 30.4278, -9.5981),
    ("settat_approx", 33.0010, -7.6160),
    ("benguerir_approx", 32.2400, -7.9500),
]
DATES = ["2025-01-15", "2025-07-15"]
API = "https://archive-api.open-meteo.com/v1/era5"


def fetch_one(lat: float, lon: float, date: str) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": date,
        "end_date": date,
        "hourly": "temperature_2m,pressure_msl,wind_speed_10m,wind_direction_10m",
        "timezone": "UTC",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "E-Track-research/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
    return {"url": url, "bytes": raw, "json": json.loads(raw.decode("utf-8"))}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "product": "ERA5 via Open-Meteo archive-api",
        "docs": "https://open-meteo.com/en/docs/historical-weather-api",
        "retrieval_utc": datetime.now(timezone.utc).isoformat(),
        "dates": DATES,
        "points_requested": [
            {"id": i, "lat": la, "lon": lo} for i, la, lo in POINTS
        ],
        "results": [],
        "status": "in_progress",
    }
    try:
        for pid, lat, lon in POINTS:
            for date in DATES:
                print(f"fetch {pid} {date}", flush=True)
                try:
                    got = fetch_one(lat, lon, date)
                except Exception as e:  # noqa: BLE001
                    report["results"].append(
                        {
                            "id": pid,
                            "date": date,
                            "ok": False,
                            "error": f"{type(e).__name__}: {e}",
                        }
                    )
                    report["status"] = "blocked_api_or_network"
                    (OUT / "P2_1_weather_acquisition_report.json").write_text(
                        json.dumps(report, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8",
                    )
                    print("BLOCKED", e)
                    return 1
                h = hashlib.sha256(got["bytes"]).hexdigest()
                fpath = RAW / f"{pid}_{date}.json"
                fpath.write_bytes(got["bytes"] + b"\n")
                j = got["json"]
                hourly = j.get("hourly") or {}
                temps = hourly.get("temperature_2m") or []
                report["results"].append(
                    {
                        "id": pid,
                        "date": date,
                        "ok": True,
                        "sha256": h,
                        "returned_lat": j.get("latitude"),
                        "returned_lon": j.get("longitude"),
                        "elevation_m": j.get("elevation"),
                        "n_hours": len(temps),
                        "T_mean_c": sum(temps) / len(temps) if temps else None,
                        "path": str(fpath.relative_to(ROOT)).replace("\\", "/"),
                        "url": got["url"],
                    }
                )
        report["status"] = "acquired"
        rows = [r for r in report["results"] if r.get("ok")]
        import pandas as pd

        TAB.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(
            TAB / "D-T_weather_expanded_era5_sample.csv", index=False, lineterminator="\n"
        )
        pd.DataFrame(rows).to_csv(
            OUT / "weather_expanded_era5_sample.csv", index=False, lineterminator="\n"
        )
    finally:
        (OUT / "P2_1_weather_acquisition_report.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    print("STATUS", report["status"], "n_ok", sum(1 for r in report["results"] if r.get("ok")))
    return 0 if report["status"] == "acquired" else 1


if __name__ == "__main__":
    raise SystemExit(main())
