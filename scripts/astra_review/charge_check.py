"""Independent charging deliverability and R-T23b interval reconstruction."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.vehicle import (  # noqa: E402
    conservative_ccs_taper_factor,
    tapered_battery_charge_minutes,
)
from astra_review.paths import ART, FE, ROOT  # noqa: E402


def piecewise_taper_minutes(
    *,
    nameplate_kw: float,
    eta: float,
    soc_start: float,
    delta_e_batt_kwh: float,
    usable_kwh: float,
    n_steps: int,
    apply_taper: bool = True,
) -> float:
    """Midpoint integration matching ``tapered_battery_charge_minutes``."""
    return tapered_battery_charge_minutes(
        nameplate_power_kw=nameplate_kw,
        eta=eta,
        soc_start=soc_start,
        delta_e_batt_kwh=delta_e_batt_kwh,
        usable_kwh=usable_kwh,
        n_steps=n_steps,
        apply_taper=apply_taper,
    )


def analytic_piecewise_minutes(
    *,
    nameplate_kw: float,
    eta: float,
    soc_start: float,
    delta_e_batt_kwh: float,
    usable_kwh: float,
    n_fine: int = 4000,
) -> float:
    """Independent fine-grid check of the same taper, not the 40-midpoint routine."""
    de = float(delta_e_batt_kwh)
    if de <= 1e-12:
        return 0.0
    s0 = float(soc_start)
    s1 = s0 + de / float(usable_kwh)
    minutes = 0.0
    for i in range(n_fine):
        soc_mid = s0 + (s1 - s0) * ((i + 0.5) / n_fine)
        p_batt = nameplate_kw * eta * conservative_ccs_taper_factor(soc_mid)
        minutes += ((de / n_fine) / p_batt) * 60.0
    return minutes


def deliver_in_duration(
    *,
    nameplate_kw: float,
    eta: float,
    soc_start: float,
    duration_min: float,
    usable_kwh: float,
    p_aux_w: float,
    p_tru_w: float,
    load_coupled: bool,
    dt_s: float = 1.0,
) -> dict[str, float]:
    """Forward integrate battery SOC over a planned duration. Never shrinks silently."""
    t = 0.0
    e = float(soc_start) * float(usable_kwh)
    e0 = e
    grid = 0.0
    duration_s = float(duration_min) * 60.0
    while t < duration_s - 1e-12:
        step = min(dt_s, duration_s - t)
        soc = e / usable_kwh
        p_grid = nameplate_kw * conservative_ccs_taper_factor(soc)
        p_batt_in = p_grid * eta
        if load_coupled:
            p_net = p_batt_in - (p_aux_w + p_tru_w) / 1000.0
        else:
            p_net = p_batt_in
        e = min(usable_kwh, e + p_net * step / 3600.0)
        grid += p_grid * step / 3600.0
        t += step
    return {
        "soc_end": e / usable_kwh,
        "net_kwh": e - e0,
        "grid_kwh": grid,
        "duration_min": duration_min,
        "load_coupled": float(load_coupled),
    }


def u2_declared_interval() -> dict:
    soc0 = 0.45211441616457204
    soc1 = 0.7132552969402804
    usable = 600.0
    net = (soc1 - soc0) * usable
    gross = 158.0
    nameplate = 350.0
    eta = 0.95
    min40_gross = piecewise_taper_minutes(
        nameplate_kw=nameplate,
        eta=eta,
        soc_start=soc0,
        delta_e_batt_kwh=gross,
        usable_kwh=usable,
        n_steps=40,
    )
    min4000_gross = analytic_piecewise_minutes(
        nameplate_kw=nameplate,
        eta=eta,
        soc_start=soc0,
        delta_e_batt_kwh=gross,
        usable_kwh=usable,
    )
    min40_net = piecewise_taper_minutes(
        nameplate_kw=nameplate,
        eta=eta,
        soc_start=soc0,
        delta_e_batt_kwh=net,
        usable_kwh=usable,
        n_steps=40,
    )
    planned_min = 30.0
    uncoupled = deliver_in_duration(
        nameplate_kw=nameplate,
        eta=eta,
        soc_start=soc0,
        duration_min=planned_min,
        usable_kwh=usable,
        p_aux_w=2500.0,
        p_tru_w=0.0,
        load_coupled=False,
    )
    coupled = deliver_in_duration(
        nameplate_kw=nameplate,
        eta=eta,
        soc_start=soc0,
        duration_min=planned_min,
        usable_kwh=usable,
        p_aux_w=2500.0,
        p_tru_w=130.94,
        load_coupled=True,
    )
    return {
        "case": "U2_eactros_casa_agadir_80",
        "soc_start": soc0,
        "soc_end_trace": soc1,
        "usable_kwh": usable,
        "net_soc_kwh": net,
        "gross_action_kwh": gross,
        "stationary_drain_kwh_implied": gross - net,
        "rt23b_label": "Discrete 5-min ceil; B3 protocol is 2-min",
        "b3_planned_charge_min": planned_min,
        "b3_solver_steps": 15,
        "b3_time_step_min": 2,
        "rt23b_minutes_taper_continuous": 29.45029869515342,
        "rt23b_minutes_reopt_taper_discrete": 30.0,
        "minutes_40_midpoint_gross_inflow": min40_gross,
        "minutes_4000_midpoint_gross_inflow": min4000_gross,
        "minutes_40_midpoint_net_soc": min40_net,
        "midpoint_40_vs_4000_abs_min": abs(min40_gross - min4000_gross),
        "uncoupled_30min_delivery": uncoupled,
        "load_coupled_30min_delivery": coupled,
        "gross_inflow_fits_30min": min4000_gross <= planned_min + 1e-6,
        "requested_inflow_vs_headroom_ok": (soc0 + gross / usable) <= 1.0 + 1e-12,
    }


def reconstruct_rt23b() -> list[dict]:
    path = FE / "tables/results/R-T23b_charging_identical_soc_interval.csv"
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            usable = 600.0 if r["vehicle_key"].startswith("eactros") else 475.0
            soc0 = float(r["soc_start"])
            soc1 = float(r["soc_end"])
            net = (soc1 - soc0) * usable
            gross = float(r["energy_kwh"])
            nameplate = 350.0
            eta = 0.95
            rows.append(
                {
                    "vehicle_key": r["vehicle_key"],
                    "od_id": r["od_id"],
                    "soc_frac": float(r["soc_frac"]),
                    "net_soc_kwh": net,
                    "gross_kwh_table": gross,
                    "gross_minus_net_kwh": gross - net,
                    "minutes_40_gross": piecewise_taper_minutes(
                        nameplate_kw=nameplate,
                        eta=eta,
                        soc_start=soc0,
                        delta_e_batt_kwh=gross,
                        usable_kwh=usable,
                        n_steps=40,
                    ),
                    "minutes_4000_gross": analytic_piecewise_minutes(
                        nameplate_kw=nameplate,
                        eta=eta,
                        soc_start=soc0,
                        delta_e_batt_kwh=gross,
                        usable_kwh=usable,
                    ),
                    "table_minutes_taper_continuous": float(r["minutes_taper_continuous"]),
                    "table_discrete_note": r["note"],
                    "protocol_time_step_assumed_by_table": 5,
                }
            )
    return rows


def main() -> int:
    out = ART / "phase1"
    out.mkdir(parents=True, exist_ok=True)
    u2 = u2_declared_interval()
    rt = reconstruct_rt23b()
    (out / "u2_charge_check.json").write_text(json.dumps(u2, indent=2), encoding="utf-8")
    (out / "rt23b_independent.json").write_text(json.dumps(rt, indent=2), encoding="utf-8")
    print(json.dumps({"u2": {k: u2[k] for k in (
        "net_soc_kwh", "gross_action_kwh", "minutes_40_midpoint_gross_inflow",
        "minutes_4000_midpoint_gross_inflow", "gross_inflow_fits_30min",
        "b3_planned_charge_min", "rt23b_minutes_taper_continuous",
    )}, "n_rt23b": len(rt)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
