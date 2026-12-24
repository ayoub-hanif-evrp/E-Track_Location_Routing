#!/usr/bin/env python3
"""Manufacturer 20–80% charge-time fixture. One endpoint cannot validate the curve."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.vehicle import (  # noqa: E402
    conservative_ccs_taper_factor,
    tapered_battery_charge_minutes,
)
from astra_review.charge_check import analytic_piecewise_minutes  # noqa: E402
from astra_review.eval_ops import write_csv  # noqa: E402
from astra_review.paths import ART  # noqa: E402

ETA = 0.95
SOC0 = 0.20
SOC1 = 0.80


def session(*, vehicle: str, usable_kwh: float, vehicle_cap_kw: float, site_cap_kw: float, advertised_min: float, advertised_kw: float) -> dict:
    nameplate = min(vehicle_cap_kw, site_cap_kw)
    delta = (SOC1 - SOC0) * usable_kwh
    minutes_40 = tapered_battery_charge_minutes(
        nameplate_power_kw=nameplate,
        eta=ETA,
        soc_start=SOC0,
        delta_e_batt_kwh=delta,
        usable_kwh=usable_kwh,
        n_steps=40,
        apply_taper=True,
    )
    minutes_fine = analytic_piecewise_minutes(
        nameplate_kw=nameplate,
        eta=ETA,
        soc_start=SOC0,
        delta_e_batt_kwh=delta,
        usable_kwh=usable_kwh,
    )
    minutes_const = tapered_battery_charge_minutes(
        nameplate_power_kw=nameplate,
        eta=ETA,
        soc_start=SOC0,
        delta_e_batt_kwh=delta,
        usable_kwh=usable_kwh,
        apply_taper=False,
    )
    return {
        "vehicle": vehicle,
        "usable_kwh": usable_kwh,
        "soc_start": SOC0,
        "soc_end": SOC1,
        "delta_e_batt_kwh": delta,
        "vehicle_ccs_kw": vehicle_cap_kw,
        "site_or_benchmark_kw": site_cap_kw,
        "resolved_nameplate_kw": nameplate,
        "eta": ETA,
        "taper_at_20": conservative_ccs_taper_factor(0.20),
        "taper_at_60": conservative_ccs_taper_factor(0.60),
        "taper_at_70": conservative_ccs_taper_factor(0.70),
        "taper_at_80": conservative_ccs_taper_factor(0.80),
        "modeled_minutes_40": minutes_40,
        "modeled_minutes_fine": minutes_fine,
        "constant_power_minutes": minutes_const,
        "advertised_minutes": advertised_min,
        "advertised_kw": advertised_kw,
        "deviation_min": minutes_fine - advertised_min,
        "soc_basis": "usable_kwh * (0.80-0.20); manufacturer claims are not independently instrumented",
        "note": "One advertised endpoint cannot calibrate and independently validate the research taper.",
    }


def main() -> int:
    out = ART / "phase1"
    out.mkdir(parents=True, exist_ok=True)
    rows = [
        session(
            vehicle="volvo_475",
            usable_kwh=475.0,
            vehicle_cap_kw=350.0,
            site_cap_kw=350.0,
            advertised_min=65.0,
            advertised_kw=350.0,
        ),
        session(
            vehicle="eactros_600",
            usable_kwh=600.0,
            vehicle_cap_kw=400.0,
            site_cap_kw=400.0,
            advertised_min=60.0,
            advertised_kw=400.0,
        ),
        session(
            vehicle="eactros_600_at_stage_c_site",
            usable_kwh=600.0,
            vehicle_cap_kw=400.0,
            site_cap_kw=350.0,
            advertised_min=60.0,
            advertised_kw=400.0,
        ),
    ]
    write_csv(out / "manufacturer_charge_benchmark.csv", rows)
    report = {
        "n": len(rows),
        "volvo_modeled_min": rows[0]["modeled_minutes_fine"],
        "volvo_advertised_min": 65.0,
        "eactros_modeled_min": rows[1]["modeled_minutes_fine"],
        "eactros_advertised_min": 60.0,
        "eactros_stage_c_min": rows[2]["modeled_minutes_fine"],
        "limitation": "Research taper and 0.95 efficiency. Volvo claim is 20-80% at 350 kW. eActros claim is roughly 60 min at up to 400 kW under favorable conditions. Stage C sites are 350 kW.",
    }
    (out / "manufacturer_charge_benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
