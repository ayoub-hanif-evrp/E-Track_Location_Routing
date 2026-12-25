"""Independent charging deliverability and R-T23b interval reconstruction."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.refrigeration import refrigeration_energy_j  # noqa: E402
from morocco_etruck.energy.vehicle import (  # noqa: E402
    conservative_ccs_taper_factor,
    effective_charge_power_kw,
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
    soc_max: float = 1.0,
) -> float:
    """Midpoint integration matching ``tapered_battery_charge_minutes``."""
    return tapered_battery_charge_minutes(
        nameplate_power_kw=nameplate_kw,
        eta=eta,
        soc_start=soc_start,
        delta_e_batt_kwh=delta_e_batt_kwh,
        usable_kwh=usable_kwh,
        soc_max=soc_max,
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
    soc_max: float = 1.0,
    apply_taper: bool = True,
) -> float:
    """Independent fine-grid check of the same taper, not the 40-midpoint routine."""
    de = float(delta_e_batt_kwh)
    if de <= 1e-12:
        return 0.0
    usable = max(1e-9, float(usable_kwh))
    s0 = max(0.0, min(float(soc_start), float(soc_max)))
    s1 = max(s0, min(s0 + de / usable, float(soc_max)))
    batt = (s1 - s0) * usable
    if batt <= 1e-12:
        return 0.0
    minutes = 0.0
    for i in range(n_fine):
        soc_mid = s0 + (s1 - s0) * ((i + 0.5) / n_fine)
        p_grid = float(nameplate_kw) * (
            conservative_ccs_taper_factor(soc_mid) if apply_taper else 1.0
        )
        p_batt = max(1e-9, p_grid * float(eta))
        minutes += ((batt / n_fine) / p_batt) * 60.0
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
    soc_max: float = 1.0,
    apply_taper: bool = True,
) -> dict[str, float]:
    """Forward integrate battery SOC over a planned duration. Never shrinks silently."""
    t = 0.0
    usable = float(usable_kwh)
    ceiling = usable * float(soc_max)
    e = float(soc_start) * usable
    e0 = e
    grid = 0.0
    duration_s = float(duration_min) * 60.0
    while t < duration_s - 1e-12:
        step = min(dt_s, duration_s - t)
        soc = e / usable
        taper = conservative_ccs_taper_factor(soc) if apply_taper else 1.0
        p_grid = nameplate_kw * taper
        p_batt_in = p_grid * eta
        if load_coupled:
            p_net = p_batt_in - (p_aux_w + p_tru_w) / 1000.0
        else:
            p_net = p_batt_in
        e = min(ceiling, e + p_net * step / 3600.0)
        grid += p_grid * step / 3600.0
        t += step
    return {
        "soc_end": e / usable,
        "net_kwh": e - e0,
        "grid_kwh": grid,
        "duration_min": duration_min,
        "load_coupled": float(load_coupled),
        "usable_kwh": usable,
        "soc_max": float(soc_max),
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


def check_charge_action(
    *,
    nameplate_kw: float,
    eta: float,
    soc_start: float,
    delta_e_batt_kwh: float,
    usable_kwh: float,
    stored_steps: int | None,
    time_step_min: float,
    p_aux_w: float,
    p_tru_w: float,
    soc_max: float = 1.0,
    apply_taper: bool = True,
) -> dict:
    """Independent charge-action audit from actual pre-charge energy."""
    taper0 = conservative_ccs_taper_factor(soc_start) if apply_taper else 1.0
    if nameplate_kw <= 0 or taper0 <= 0:
        return {
            "ok": False,
            "reason": "zero_effective_power",
            "soc_start": soc_start,
            "delta_e_batt_kwh": delta_e_batt_kwh,
        }
    headroom = usable_kwh * (float(soc_max) - soc_start)
    physical_min = analytic_piecewise_minutes(
        nameplate_kw=nameplate_kw,
        eta=eta,
        soc_start=soc_start,
        delta_e_batt_kwh=delta_e_batt_kwh,
        usable_kwh=usable_kwh,
        soc_max=soc_max,
        apply_taper=apply_taper,
    )
    planned = None if stored_steps is None else float(stored_steps) * float(time_step_min)
    delivered = None
    if planned is not None:
        delivered = deliver_in_duration(
            nameplate_kw=nameplate_kw,
            eta=eta,
            soc_start=soc_start,
            duration_min=planned,
            usable_kwh=usable_kwh,
            p_aux_w=p_aux_w,
            p_tru_w=p_tru_w,
            load_coupled=True,
            soc_max=soc_max,
            apply_taper=apply_taper,
        )
    shortened = None
    if stored_steps is not None and stored_steps > 0:
        shortened = deliver_in_duration(
            nameplate_kw=nameplate_kw,
            eta=eta,
            soc_start=soc_start,
            duration_min=max(0.0, (stored_steps - 1) * time_step_min),
            usable_kwh=usable_kwh,
            p_aux_w=p_aux_w,
            p_tru_w=p_tru_w,
            load_coupled=True,
            soc_max=soc_max,
            apply_taper=apply_taper,
        )
    batt_in = None
    grid = None
    net = None
    loads = None
    if delivered is not None:
        loads = (float(p_aux_w) + float(p_tru_w)) * float(planned) / 60.0 / 1000.0
        net = float(delivered["net_kwh"])
        grid = float(delivered["grid_kwh"])
        batt_in = net + loads
    duration_ok = planned is None or planned + 1e-9 >= physical_min
    headroom_ok = headroom + 1e-9 >= delta_e_batt_kwh
    inflow_ok = batt_in is None or batt_in + 1e-6 >= float(delta_e_batt_kwh)
    ok = headroom_ok and duration_ok and inflow_ok
    reason = None
    if not ok:
        if not headroom_ok:
            reason = "headroom"
        elif not duration_ok:
            reason = "duration"
        else:
            reason = "inflow"
    return {
        "ok": bool(ok),
        "reason": reason,
        "soc_start": soc_start,
        "delta_e_batt_kwh": delta_e_batt_kwh,
        "headroom_kwh": headroom,
        "physical_min_min": physical_min,
        "stored_steps": stored_steps,
        "planned_min": planned,
        "delivered": delivered,
        "shortened_one_step": shortened,
        "grid_kwh": grid,
        "battery_inflow_kwh": batt_in,
        "stationary_load_kwh": loads,
        "net_soc_kwh": net,
        "near_full": soc_start >= 0.95,
        "crosses_95": soc_start < 0.95 <= (soc_start + delta_e_batt_kwh / usable_kwh),
        "headroom_before_clamp": headroom,
        "usable_kwh": usable_kwh,
        "soc_max": soc_max,
        "nameplate_kw": nameplate_kw,
        "p_aux_w": p_aux_w,
        "p_tru_w": p_tru_w,
        "apply_taper": apply_taper,
    }


def operating_charge_params(inst, ctx, *, planned_min: float | None = None) -> dict:
    """Physical usable capacity and the same operating loads used by continuous replay."""
    if ctx is None or getattr(ctx, "vehicle", None) is None:
        raise ValueError("charge audit requires the prepared vehicle context")
    vehicle = ctx.vehicle
    usable = float(vehicle.usable_kwh)
    soc_max = float(vehicle.soc_max)
    aux_w = float(getattr(inst, "aux_w", 0.0) or 0.0)
    if aux_w <= 0:
        aux_w = float(vehicle.P_aux_w)
    refrigeration_on = bool(getattr(ctx, "refrigeration_on", getattr(inst, "refrigeration_on", False)))
    tru_w = 0.0
    if refrigeration_on:
        if float(getattr(inst, "tru_mean_w", 0.0) or 0.0) > 0:
            tru_w = float(inst.tru_mean_w)
        elif planned_min is not None and planned_min > 0 and getattr(ctx, "fridge", None) is not None:
            weather = getattr(ctx, "weather", None)
            t_amb = 20.0
            if weather is not None and getattr(weather, "points", None):
                t_amb = float(next(iter(weather.points.values())).T_mean_c)
            duration_s = float(planned_min) * 60.0
            tru_w = refrigeration_energy_j(
                duration_s=duration_s,
                T_amb_c=t_amb,
                params=ctx.fridge,
                refrigeration_on=True,
            ) / max(duration_s, 1e-9)
        else:
            tru_w = float(getattr(inst, "tru_mean_w", 0.0) or 0.0)
    return {
        "usable_kwh": usable,
        "soc_max": soc_max,
        "p_aux_w": aux_w,
        "p_tru_w": tru_w,
        "ccs_max_charge_kw": None if vehicle.ccs_max_charge_kw is None else float(vehicle.ccs_max_charge_kw),
        "apply_taper": bool(getattr(inst, "apply_charge_taper", True)),
        "refrigeration_on": refrigeration_on,
        "discrete_cap_kwh": float(getattr(inst, "E_truck_cap", usable)),
        "vehicle_id": vehicle.vehicle_id,
    }


def audit_witness_charges(inst, solver_actions: list[dict], physical_actions: list[dict], ctx=None) -> dict:
    """Apply the independent charge check to every CHARGE in an accepted witness."""
    phys_charges = [a for a in physical_actions if str(a.get("action_type")) == "CHARGE"]
    sol_charges = [a for a in solver_actions if str(a.get("type")) == "CHARGE"]
    if len(phys_charges) != len(sol_charges):
        return {
            "ok": False,
            "reason": "charge_count_mismatch",
            "n_solver": len(sol_charges),
            "n_physical": len(phys_charges),
            "charges": [],
        }
    if ctx is None:
        return {"ok": False, "reason": "missing_vehicle_context", "n_charges": 0, "charges": []}
    rows = []
    all_ok = True
    ts = float(getattr(inst, "time_step_min", 2) or 2)
    for sol, phys in zip(sol_charges, phys_charges):
        node = str(sol.get("node") or phys.get("node") or "")
        st = (getattr(inst, "stations", {}) or {}).get(node)
        if st is None:
            rec = {"ok": False, "reason": "unknown_station", "node": node}
            rows.append(rec)
            all_ok = False
            continue
        soc_start = phys.get("soc_before")
        if soc_start is None:
            rec = {"ok": False, "reason": "missing_precharge_soc", "node": node}
            rows.append(rec)
            all_ok = False
            continue
        stored_steps = None if sol.get("steps") is None else int(sol["steps"])
        planned = None if stored_steps is None else float(stored_steps) * ts
        ops = operating_charge_params(inst, ctx, planned_min=planned)
        nameplate = effective_charge_power_kw(ctx.vehicle, float(st.power_kw))
        rec = check_charge_action(
            nameplate_kw=nameplate,
            eta=float(st.eta),
            soc_start=float(soc_start),
            delta_e_batt_kwh=float(sol.get("delta_e_kwh") or 0.0),
            usable_kwh=ops["usable_kwh"],
            stored_steps=stored_steps,
            time_step_min=ts,
            p_aux_w=ops["p_aux_w"],
            p_tru_w=ops["p_tru_w"],
            soc_max=ops["soc_max"],
            apply_taper=ops["apply_taper"],
        )
        rec["charger_kw"] = float(st.power_kw)
        rec["ccs_max_charge_kw"] = ops["ccs_max_charge_kw"]
        rec["discrete_cap_kwh"] = ops["discrete_cap_kwh"]
        rec["vehicle_id"] = ops["vehicle_id"]
        rec["node"] = node
        rec["physical_dt_s"] = phys.get("dt_s")
        rec["physical_soc_after"] = phys.get("soc_after")
        rec["solver_grid_kwh"] = sol.get("grid_kwh")
        rows.append(rec)
        if rec.get("ok") is not True:
            all_ok = False
    return {
        "ok": bool(all_ok),
        "reason": None if all_ok else "charge_audit_failed",
        "n_charges": len(rows),
        "charges": rows,
    }


def reconstruct_rt23b() -> list[dict]:
    path = FE / "tables/results/R-T23b_charging_identical_soc_interval.csv"
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            from morocco_etruck.energy.vehicle import load_vehicle

            veh_path = ROOT / (
                "configs/vehicles/eactros_600.yaml"
                if r["vehicle_key"].startswith("eactros")
                else "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml"
            )
            usable = float(load_vehicle(veh_path).usable_kwh)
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
