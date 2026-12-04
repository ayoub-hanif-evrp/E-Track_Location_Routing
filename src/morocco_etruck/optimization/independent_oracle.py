"""Independent tiny finite-state oracle for MRLS/reference verification.

This module is an *independent re-implementation* of the discrete routing
model's legality rules, written from the documented model specification
(physical HOS limits 270/540 min driving and a 45 min qualifying break, the
conservative floor/ceil step rounding, stationary-drain accounting, the
one-charge-burst-per-visit rule and the documented restricted WAIT policy).

Independence contract: it consumes only a plain ``dict`` specification of an
instance (data), and deliberately does **not** import
``resource_transitions``, ``label_setting``, ``reference_solver`` or
``dominance``. Two solvers agreeing with this oracle therefore cross-check
two separately written transition implementations against one specification.

Scope limits (explicit): synthetic fixed-effect arcs only (no state-dependent
DRIVE tables); constant-power charging only (``apply_taper`` must be False in
the source instance -- the SOC taper curve is production physics, separately
tested); finite horizon and tiny capacities so enumeration is bounded.
"""

from __future__ import annotations

import math
from heapq import heappop, heappush
from typing import Any

# Physical regulation parameters (data): Decree 2-10-314 screening values as
# documented for the model: 4.5 h continuous / 9 h daily driving, 45 min break.
CONTINUOUS_LIMIT_MIN = 270.0
DAILY_LIMIT_MIN = 540.0
BREAK_MIN = 45.0


def hos_step_limits(time_step_min: int) -> tuple[int, int, int]:
    """(max continuous steps, min break steps, max daily steps).

    Conservative rounding: driving caps floor (never exceed physical minutes),
    the qualifying break ceils (a shorter block never resets the clock).
    """
    ts = max(1, int(time_step_min))
    return (
        int(math.floor(CONTINUOUS_LIMIT_MIN / ts)),
        int(math.ceil(BREAK_MIN / ts)),
        int(math.floor(DAILY_LIMIT_MIN / ts)),
    )


def spec_from_instance(inst: Any) -> dict[str, Any]:
    """Extract a plain-data oracle spec from a RoutingInstance (fields only).

    Reads instance *data*; HOS step limits come from explicit overrides when
    set, else from the documented physical-minute rule above. Asserts the
    instance lies inside the oracle's declared scope.
    """
    assert not any(a.drive_table is not None for a in inst.arcs), "oracle: no DRIVE tables"
    assert bool(inst.apply_charge_taper) is False, "oracle: constant-power charging only"
    assert all(st.compatible for st in inst.stations.values()), "oracle: compatible stations only"
    d_cont, d_break, d_daily = hos_step_limits(int(inst.time_step_min))
    hos = {
        "enabled": bool(getattr(inst, "hos_in_search", False)),
        "max_cont_steps": int(inst.hos_max_continuous_driving_steps or d_cont),
        "min_break_steps": int(inst.hos_min_break_steps or d_break),
        "max_daily_steps": int(inst.hos_max_daily_driving_steps or d_daily),
        "rest_nodes": (
            sorted(inst.hos_rest_nodes) if inst.hos_rest_nodes is not None else None
        ),
    }
    terminal = None
    if getattr(inst, "objective_mode", "enroute_incremental_cost") == "energy_replenishment_cost":
        assert inst.terminal_price_cents_per_grid_kwh is not None
        assert inst.terminal_eta is not None
        terminal = {
            "target_truck": (
                int(inst.terminal_target_truck_kwh)
                if inst.terminal_target_truck_kwh is not None
                else int(inst.E_truck_cap)
            ),
            "target_trailer": (
                int(inst.terminal_target_trailer_kwh)
                if inst.terminal_target_trailer_kwh is not None
                else (int(inst.E_trailer_cap) if inst.E_trailer_cap is not None else None)
            ),
            "price": int(inst.terminal_price_cents_per_grid_kwh),
            "eta": float(inst.terminal_eta),
        }
    return {
        "name": str(inst.name),
        "nodes": list(inst.nodes),
        "arcs": [
            {
                "u": a.u,
                "v": a.v,
                "dt": int(a.dt_steps),
                "dE_truck": int(a.dE_truck_kwh),
                "dE_trailer": int(a.dE_trailer_kwh),
                "cost": int(a.road_cost),
                "power_ok": bool(a.power_ok),
                "arc_id": (str(a.arc_id) if a.arc_id is not None else None),
            }
            for a in inst.arcs
        ],
        "origin": inst.origin,
        "destination": inst.destination,
        "deadline": int(inst.deadline_steps),
        "E_truck_cap": int(inst.E_truck_cap),
        "E_truck_min": int(inst.E_truck_min),
        "E_truck_init": int(inst.E_truck_init),
        "E_trailer_cap": (int(inst.E_trailer_cap) if inst.E_trailer_cap is not None else None),
        "E_trailer_min": (int(inst.E_trailer_min) if inst.E_trailer_min is not None else None),
        "E_trailer_init": (int(inst.E_trailer_init) if inst.E_trailer_init is not None else None),
        "stations": {
            sid: {
                "power_kw": float(st.power_kw),
                "eta": float(st.eta),
                "price": int(st.price_cents_per_grid_kwh),
            }
            for sid, st in inst.stations.items()
        },
        "active_stations": sorted(inst.active_stations),
        "power_source": str(inst.power_source),
        "refrigeration_on": bool(inst.refrigeration_on),
        "aux_kwh_per_step": int(inst.aux_kwh_per_step),
        "tru_kwh_per_step": int(inst.tru_kwh_per_step),
        "aux_w": float(inst.aux_w),
        "tru_mean_w": float(inst.tru_mean_w),
        "wait_max_steps": int(inst.wait_max_steps),
        "time_step_min": int(inst.time_step_min),
        "energy_quantum_kwh": int(inst.energy_quantum_kwh),
        "hos": hos,
        "terminal": terminal,
    }


def _rest_nodes(spec: dict[str, Any]) -> set[str]:
    rn = spec["hos"]["rest_nodes"]
    if rn is not None:
        return set(rn)
    return set(spec["active_stations"]) | set(spec["stations"].keys())


def _uses_watts(spec: dict[str, Any]) -> bool:
    return float(spec["aux_w"]) > 0.0 or float(spec["tru_mean_w"]) > 0.0


def _stationary_drain(spec: dict[str, Any], steps: int) -> tuple[float, float]:
    """(truck kWh, trailer kWh) drained over a stationary action."""
    if _uses_watts(spec):
        dt_h = steps * int(spec["time_step_min"]) / 60.0
        aux = float(spec["aux_w"]) * dt_h / 1000.0
        tru = float(spec["tru_mean_w"]) * dt_h / 1000.0 if spec["refrigeration_on"] else 0.0
        if spec["power_source"] == "A":
            return aux + tru, 0.0
        return aux, tru
    aux = float(spec["aux_kwh_per_step"] * steps)
    tru = float(spec["tru_kwh_per_step"] * steps) if spec["refrigeration_on"] else 0.0
    if spec["power_source"] == "A":
        return aux + tru, 0.0
    return aux, tru


def _snap(spec: dict[str, Any], e_truck: float, e_trailer: float | None) -> tuple[int, int | None] | None:
    """Floor continuous energies onto the quantum grid; check SOC floors."""
    q = max(1, int(spec["energy_quantum_kwh"]))
    if _uses_watts(spec):
        e_tr = int(math.floor(e_truck / q) * q)
        e_tl = None if e_trailer is None else int(math.floor(e_trailer / q) * q)
    else:
        e_tr = int(e_truck)
        e_tl = None if e_trailer is None else int(e_trailer)
    if e_tr > int(spec["E_truck_cap"]):
        e_tr = int(spec["E_truck_cap"])
    if e_tl is not None and spec["E_trailer_cap"] is not None and e_tl > int(spec["E_trailer_cap"]):
        e_tl = int(spec["E_trailer_cap"])
    if e_tr < int(spec["E_truck_min"]):
        return None
    if (
        spec["power_source"] == "B"
        and spec["refrigeration_on"]
        and e_tl is not None
        and spec["E_trailer_min"] is not None
        and e_tl < int(spec["E_trailer_min"])
    ):
        return None
    return e_tr, e_tl


def _stationary_update(spec: dict[str, Any], state: tuple, node: str, steps: int) -> tuple[int, int]:
    """(drive_since_break, stationary_accum) after a CHARGE/WAIT of `steps`."""
    _node, _t, _e, _tl, _cc, dsb, _daily, accum, prev_stat = state
    if not spec["hos"]["enabled"]:
        return int(dsb), 0
    new_accum = int(accum) + int(steps) if prev_stat else int(steps)
    if new_accum >= int(spec["hos"]["min_break_steps"]) and node in _rest_nodes(spec):
        return 0, new_accum
    return int(dsb), new_accum


def _terminal_cost(spec: dict[str, Any], e_truck: int, e_trailer: int | None) -> int:
    term = spec.get("terminal")
    if not term:
        return 0
    eta = float(term["eta"])
    price = int(term["price"])
    short_tr = max(0, int(term["target_truck"]) - int(e_truck))
    total = price * (int(math.ceil(short_tr / eta)) if short_tr > 0 else 0)
    if term["target_trailer"] is not None and e_trailer is not None:
        short_tl = max(0, int(term["target_trailer"]) - int(e_trailer))
        total += price * (int(math.ceil(short_tl / eta)) if short_tl > 0 else 0)
    return total


def _wait_candidates(spec: dict[str, Any], state: tuple, wait_policy: str) -> list[int]:
    node = state[0]
    wmax = int(spec["wait_max_steps"])
    if not spec["hos"]["enabled"]:
        return list(range(1, wmax + 1))
    if node not in _rest_nodes(spec):
        return []
    if wait_policy == "full":
        return list(range(1, wmax + 1))
    # Restricted MRLS policy: qualifying break, or remainder after a short
    # stationary block at this rest node.
    accum = int(state[7]) if state[8] else 0
    need = max(0, int(spec["hos"]["min_break_steps"]) - accum)
    out: list[int] = []
    for k in (need, int(spec["hos"]["min_break_steps"])):
        if 1 <= k <= wmax and k not in out:
            out.append(k)
    return out


def solve_oracle(
    spec: dict[str, Any],
    *,
    wait_policy: str = "full",
    repeat_charge: bool = False,
    max_states: int = 500_000,
) -> dict[str, Any]:
    """Exhaustive Dijkstra over explicit states; independent legality rules.

    State: (node, t, E_truck, E_trailer, can_charge, drive_since_break,
    daily_drive, stationary_accum, prev_stationary). Returns status,
    objective (en-route + terminal), earliest arrival among optimal
    destination states, reached-state count, and a witness action list.
    """
    assert wait_policy in ("full", "restricted")
    hos = spec["hos"]
    hos_on = bool(hos["enabled"])
    active = set(spec["active_stations"])
    stations = spec["stations"]
    q = max(1, int(spec["energy_quantum_kwh"]))

    start = (
        spec["origin"],
        0,
        int(spec["E_truck_init"]),
        spec["E_trailer_init"],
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
    best_dest: tuple[int, int, tuple] | None = None  # (total, t, state)
    arcs_from: dict[str, list[dict[str, Any]]] = {}
    for a in spec["arcs"]:
        arcs_from.setdefault(a["u"], []).append(a)

    has_terminal = spec.get("terminal") is not None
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
            total = cost + _terminal_cost(spec, e_tr, e_tl)
            if best_dest is None or total < best_dest[0] or (total == best_dest[0] and t < best_dest[1]):
                best_dest = (total, t, state)
            continue
        if best_dest is not None and not has_terminal and cost >= best_dest[0]:
            # En-route mode: Dijkstra pops in (cost, t) order, so the first
            # destination pop is already the lexicographic optimum and no
            # unfinished state can improve it; prune the exhaustive tail.
            # (Terminal mode stays exhaustive so arrival-time ties among
            # equal totals are resolved exactly.)
            break

        def relax(nstate: tuple, ncost: int, action: dict[str, Any]) -> None:
            nonlocal counter
            if ncost < dist.get(nstate, math.inf):
                dist[nstate] = ncost
                parent[nstate] = (state, action)
                counter += 1
                heappush(heap, (ncost, nstate[1], counter, nstate))

        # DRIVE
        for a in arcs_from.get(node, []):
            if not a["power_ok"]:
                continue
            t2 = t + int(a["dt"])
            if t2 > int(spec["deadline"]):
                continue
            if hos_on:
                if dsb + int(a["dt"]) > int(hos["max_cont_steps"]):
                    continue
                if daily + int(a["dt"]) > int(hos["max_daily_steps"]):
                    continue
            n_tr = int(e_tr) - int(a["dE_truck"])
            if n_tr > int(spec["E_truck_cap"]):
                n_tr = int(spec["E_truck_cap"])
            n_tl = e_tl
            if n_tl is not None:
                n_tl = int(n_tl) - int(a["dE_trailer"])
                if spec["E_trailer_cap"] is not None and n_tl > int(spec["E_trailer_cap"]):
                    n_tl = int(spec["E_trailer_cap"])
            if n_tr < int(spec["E_truck_min"]):
                continue
            if (
                spec["power_source"] == "B"
                and spec["refrigeration_on"]
                and n_tl is not None
                and spec["E_trailer_min"] is not None
                and n_tl < int(spec["E_trailer_min"])
            ):
                continue
            action = {
                "type": "DRIVE",
                "u": a["u"],
                "v": a["v"],
                "road_cost": int(a["cost"]),
                "dt_steps": int(a["dt"]),
                "dE_truck_kwh": int(a["dE_truck"]),
            }
            if a.get("arc_id") is not None:
                action["arc_id"] = a["arc_id"]
            relax(
                (a["v"], t2, n_tr, n_tl, True,
                 int(dsb) + int(a["dt"]), int(daily) + int(a["dt"]), 0, False),
                cost + int(a["cost"]),
                action,
            )

        # CHARGE (one burst per visit unless the fuller universe is requested)
        if node in active and node in stations and (can_charge or repeat_charge):
            st = stations[node]
            headroom = int(spec["E_truck_cap"]) - int(e_tr)
            de = q
            while de <= headroom:
                minutes = (de / (float(st["power_kw"]) * float(st["eta"]))) * 60.0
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
                            {
                                "type": "CHARGE",
                                "node": node,
                                "delta_e_kwh": int(de),
                                "steps": int(steps),
                            },
                        )
                de += q

        # WAIT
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
