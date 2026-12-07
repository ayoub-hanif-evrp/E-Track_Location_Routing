#!/usr/bin/env python3
"""Independent finite-state oracle with state-dependent DRIVE tables and SOC taper.

Closeout Phase B2. Plain-data only: does **not** import resource_transitions,
label_setting, reference_solver, dominance, replay, or energy.vehicle.

Taper envelope is the documented research piecewise CCS factor (numbers frozen
in this module as specification data, not a production import):
  SOC ≤ 0.60 → 1.00
  0.60–0.80  → linear 1.00 → 0.70
  0.80–0.95  → linear 0.70 → 0.35
  SOC ≥ 0.95 → 0.20
"""
from __future__ import annotations

import math
from heapq import heappop, heappush
from typing import Any


CONTINUOUS_LIMIT_MIN = 270.0
DAILY_LIMIT_MIN = 540.0
BREAK_MIN = 45.0


def hos_step_limits(time_step_min: int) -> tuple[int, int, int]:
    ts = max(1, int(time_step_min))
    return (
        int(math.floor(CONTINUOUS_LIMIT_MIN / ts)),
        int(math.ceil(BREAK_MIN / ts)),
        int(math.floor(DAILY_LIMIT_MIN / ts)),
    )


def taper_factor(soc: float) -> float:
    """Documented research CCS taper (specification data)."""
    s = float(soc)
    if s <= 0.60:
        return 1.0
    if s <= 0.80:
        return 1.0 - 0.30 * (s - 0.60) / 0.20
    if s <= 0.95:
        return 0.70 - 0.35 * (s - 0.80) / 0.15
    return 0.20


def charge_minutes(
    *,
    power_kw: float,
    eta: float,
    soc_start: float,
    delta_e_kwh: float,
    usable_kwh: float,
    apply_taper: bool,
    n_steps: int = 40,
) -> float:
    de = float(delta_e_kwh)
    if de <= 1e-12:
        return 0.0
    usable = max(1e-9, float(usable_kwh))
    s0 = max(0.0, min(float(soc_start), 1.0))
    s1 = max(s0, min(s0 + de / usable, 1.0))
    batt = (s1 - s0) * usable
    if batt <= 1e-12:
        return 0.0
    eta_c = max(1e-9, float(eta))
    p_name = max(1e-9, float(power_kw))
    if not apply_taper:
        return (batt / (p_name * eta_c)) * 60.0
    minutes = 0.0
    n = max(1, int(n_steps))
    dt_batt = batt / float(n)
    for i in range(n):
        soc_mid = s0 + (s1 - s0) * ((i + 0.5) / n)
        p_batt = max(1e-9, p_name * taper_factor(soc_mid) * eta_c)
        minutes += (dt_batt / p_batt) * 60.0
    return minutes


def _rest_nodes(spec: dict[str, Any]) -> set[str]:
    rn = (spec.get("hos") or {}).get("rest_nodes")
    if rn is not None:
        return set(rn)
    return set(spec.get("active_stations") or []) | set((spec.get("stations") or {}).keys())


def _snap(spec: dict[str, Any], e_truck: float, e_trailer: float | None) -> tuple[int, int | None] | None:
    q = max(1, int(spec["energy_quantum_kwh"]))
    e_tr = int(math.floor(e_truck / q) * q) if float(spec.get("aux_w") or 0) > 0 else int(e_truck)
    if float(spec.get("aux_w") or 0) <= 0 and float(spec.get("tru_mean_w") or 0) <= 0:
        e_tr = int(e_truck)
    e_tl = None if e_trailer is None else int(e_trailer)
    if e_tr > int(spec["E_truck_cap"]):
        e_tr = int(spec["E_truck_cap"])
    if e_tl is not None and spec.get("E_trailer_cap") is not None and e_tl > int(spec["E_trailer_cap"]):
        e_tl = int(spec["E_trailer_cap"])
    if e_tr < int(spec["E_truck_min"]):
        return None
    if (
        spec.get("power_source") == "B"
        and spec.get("refrigeration_on")
        and e_tl is not None
        and spec.get("E_trailer_min") is not None
        and e_tl < int(spec["E_trailer_min"])
    ):
        return None
    return e_tr, e_tl


def _stationary_drain(spec: dict[str, Any], steps: int) -> tuple[float, float]:
    aux = float(spec.get("aux_kwh_per_step") or 0) * steps
    tru = float(spec.get("tru_kwh_per_step") or 0) * steps if spec.get("refrigeration_on") else 0.0
    if spec.get("power_source") == "A":
        return aux + tru, 0.0
    return aux, tru


def _stationary_update(spec: dict[str, Any], state: tuple, node: str, steps: int) -> tuple[int, int]:
    hos = spec.get("hos") or {}
    _n, _t, _e, _tl, _cc, dsb, _daily, accum, prev_stat = state
    if not hos.get("enabled"):
        return int(dsb), 0
    new_accum = int(accum) + int(steps) if prev_stat else int(steps)
    if new_accum >= int(hos["min_break_steps"]) and node in _rest_nodes(spec):
        return 0, new_accum
    return int(dsb), new_accum


def _wait_candidates(spec: dict[str, Any], state: tuple, wait_policy: str) -> list[int]:
    node = state[0]
    wmax = int(spec.get("wait_max_steps") or 0)
    hos = spec.get("hos") or {}
    if not hos.get("enabled"):
        return list(range(1, wmax + 1))
    if node not in _rest_nodes(spec):
        return []
    if wait_policy == "full":
        return list(range(1, wmax + 1))
    accum = int(state[7]) if state[8] else 0
    need = max(0, int(hos["min_break_steps"]) - accum)
    out: list[int] = []
    for k in (need, int(hos["min_break_steps"])):
        if 1 <= k <= wmax and k not in out:
            out.append(k)
    return out


def _drive_outcome(arc: dict[str, Any], e_tr: int, e_tl: int | None) -> dict[str, Any] | None:
    """Resolve fixed-effect or state-dependent DRIVE table entry."""
    table = arc.get("drive_table")
    if not table:
        return {
            "feasible": bool(arc.get("power_ok", True)),
            "dt": int(arc["dt"]),
            "E_end_truck": int(e_tr) - int(arc["dE_truck"]),
            "E_end_trailer": (
                None if e_tl is None else int(e_tl) - int(arc.get("dE_trailer") or 0)
            ),
            "cost": int(arc["cost"]),
        }
    key = f"{int(e_tr)},{e_tl}"
    # Also try None trailer as 'None' string
    if key not in table:
        key_alt = f"{int(e_tr)},None"
        if key_alt in table:
            key = key_alt
        else:
            return None
    ent = table[key]
    if not ent.get("feasible", False):
        return None
    return {
        "feasible": True,
        "dt": int(ent["dt"]),
        "E_end_truck": int(ent["E_end_truck"]),
        "E_end_trailer": (
            None if ent.get("E_end_trailer") is None else int(ent["E_end_trailer"])
        ),
        "cost": int(arc["cost"]),
    }


def solve_oracle_nonlinear(
    spec: dict[str, Any],
    *,
    wait_policy: str = "restricted",
    repeat_charge: bool = False,
    max_states: int = 500_000,
) -> dict[str, Any]:
    """Exhaustive Dijkstra over explicit states with tables / taper."""
    assert wait_policy in ("full", "restricted")
    hos = spec.get("hos") or {"enabled": False, "max_cont_steps": 999, "min_break_steps": 1, "max_daily_steps": 999}
    hos_on = bool(hos.get("enabled"))
    active = set(spec.get("active_stations") or [])
    stations = spec.get("stations") or {}
    q = max(1, int(spec["energy_quantum_kwh"]))
    apply_taper = bool(spec.get("apply_charge_taper", False))
    usable = float(spec.get("usable_kwh") or spec["E_truck_cap"])

    start = (
        spec["origin"],
        0,
        int(spec["E_truck_init"]),
        spec.get("E_trailer_init"),
        spec["origin"] in active,
        0,
        0,
        0,
        False,
    )
    dist: dict[tuple, int] = {start: 0}
    parent: dict[tuple, tuple[tuple, dict[str, Any]] | None] = {start: None}
    heap: list[tuple[int, int, int, tuple]] = [(0, 0, 0, start)]
    counter = 0
    best_dest: tuple[int, int, tuple] | None = None
    arcs_from: dict[str, list[dict[str, Any]]] = {}
    for a in spec["arcs"]:
        arcs_from.setdefault(a["u"], []).append(a)

    while heap:
        cost, _t, _c, state = heappop(heap)
        if cost > dist.get(state, cost):
            continue
        node, t, e_tr, e_tl, can_charge, dsb, daily, accum, prev_stat = state
        if len(dist) > max_states:
            return {
                "status": "UNRESOLVED_LIMIT",
                "objective": None,
                "arrival_t": None,
                "states": len(dist),
                "witness": [],
            }
        if node == spec["destination"]:
            if best_dest is None or cost < best_dest[0] or (cost == best_dest[0] and t < best_dest[1]):
                best_dest = (cost, t, state)
            continue
        if best_dest is not None and cost >= best_dest[0]:
            break

        def relax(nstate: tuple, ncost: int, action: dict[str, Any]) -> None:
            nonlocal counter
            if ncost < dist.get(nstate, math.inf):
                dist[nstate] = ncost
                parent[nstate] = (state, action)
                counter += 1
                heappush(heap, (ncost, nstate[1], counter, nstate))

        for a in arcs_from.get(node, []):
            out = _drive_outcome(a, int(e_tr), e_tl if e_tl is None else int(e_tl))
            if out is None or not out["feasible"]:
                continue
            dt = int(out["dt"])
            t2 = t + dt
            if t2 > int(spec["deadline"]):
                continue
            if hos_on:
                if dsb + dt > int(hos["max_cont_steps"]):
                    continue
                if daily + dt > int(hos["max_daily_steps"]):
                    continue
            n_tr = int(out["E_end_truck"])
            n_tl = out["E_end_trailer"]
            # Regen saturation: never exceed caps
            if n_tr > int(spec["E_truck_cap"]):
                n_tr = int(spec["E_truck_cap"])
            if n_tl is not None and spec.get("E_trailer_cap") is not None and n_tl > int(spec["E_trailer_cap"]):
                n_tl = int(spec["E_trailer_cap"])
            if n_tr < int(spec["E_truck_min"]):
                continue
            if (
                spec.get("power_source") == "B"
                and spec.get("refrigeration_on")
                and n_tl is not None
                and spec.get("E_trailer_min") is not None
                and n_tl < int(spec["E_trailer_min"])
            ):
                continue
            action = {
                "type": "DRIVE",
                "u": a["u"],
                "v": a["v"],
                "road_cost": int(out["cost"]),
                "dt_steps": dt,
                "arc_id": a.get("arc_id"),
            }
            relax(
                (a["v"], t2, n_tr, n_tl, True, int(dsb) + dt, int(daily) + dt, 0, False),
                cost + int(out["cost"]),
                action,
            )

        if node in active and node in stations and (can_charge or repeat_charge):
            st = stations[node]
            headroom = int(spec["E_truck_cap"]) - int(e_tr)
            de = q
            while de <= headroom:
                soc0 = float(e_tr) / float(usable) if usable > 0 else 0.0
                minutes = charge_minutes(
                    power_kw=float(st["power_kw"]),
                    eta=float(st["eta"]),
                    soc_start=soc0,
                    delta_e_kwh=float(de),
                    usable_kwh=usable,
                    apply_taper=apply_taper,
                )
                steps = max(1, int(math.ceil(minutes / float(spec["time_step_min"]))))
                t2 = t + steps
                if t2 <= int(spec["deadline"]):
                    drain_tr, drain_tl = _stationary_drain(spec, steps)
                    snapped = _snap(
                        spec,
                        float(e_tr) + float(de) - drain_tr,
                        None if e_tl is None else float(e_tl) - drain_tl,
                    )
                    if snapped is not None:
                        n_tr, n_tl = snapped
                        n_dsb, n_accum = _stationary_update(spec, state, node, steps)
                        grid = int(math.ceil(de / float(st["eta"])))
                        relax(
                            (node, t2, n_tr, n_tl, False, n_dsb, int(daily), n_accum, True),
                            cost + int(st["price"]) * grid,
                            {"type": "CHARGE", "node": node, "delta_e_kwh": int(de), "steps": int(steps)},
                        )
                de += q

        for k in _wait_candidates(spec, state, wait_policy):
            t2 = t + k
            if t2 > int(spec["deadline"]):
                continue
            drain_tr, drain_tl = _stationary_drain(spec, k)
            snapped = _snap(
                spec,
                float(e_tr) - drain_tr,
                None if e_tl is None else float(e_tl) - drain_tl,
            )
            if snapped is None:
                continue
            n_tr, n_tl = snapped
            n_dsb, n_accum = _stationary_update(spec, state, node, k)
            relax(
                (node, t2, n_tr, n_tl, bool(can_charge), n_dsb, int(daily), n_accum, True),
                cost,
                {"type": "WAIT", "steps": int(k)},
            )

    if best_dest is None:
        return {
            "status": "INFEASIBLE",
            "objective": None,
            "arrival_t": None,
            "states": len(dist),
            "witness": [],
        }
    total, t_arr, dest_state = best_dest
    witness: list[dict[str, Any]] = []
    cur: tuple | None = dest_state
    while cur is not None and parent.get(cur) is not None:
        prev, action = parent[cur]  # type: ignore[misc]
        witness.append(action)
        cur = prev
    witness.reverse()
    return {
        "status": "OPTIMAL",
        "objective": int(total),
        "arrival_t": int(t_arr),
        "states": len(dist),
        "witness": witness,
    }
