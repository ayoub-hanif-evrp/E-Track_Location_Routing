"""Multi-resource label-setting solver (Task 03A / 06B)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from heapq import heappop, heappush
from typing import Any

from morocco_etruck.optimization.dominance import DominanceStore
from morocco_etruck.optimization.problem import (
    RoutingInstance,
    total_objective_cents,
    validate_routing_instance,
)
from morocco_etruck.optimization.replay import replay_solution
from morocco_etruck.optimization.resource_transitions import (
    Label,
    apply_charge,
    apply_drive,
    apply_wait,
)


class SolverStatus(str, Enum):
    OPTIMAL = "OPTIMAL"
    INFEASIBLE = "INFEASIBLE"
    LIMIT_REACHED = "LIMIT_REACHED"


@dataclass
class SolveResult:
    status: SolverStatus
    objective: int | None
    path_nodes: list[str]
    actions: list[dict[str, Any]]
    final_label: Label | None
    stats: dict[str, Any] = field(default_factory=dict)


def _reconstruct(labels_by_id: dict[int, Label], lab: Label) -> tuple[list[str], list[dict[str, Any]]]:
    actions: list[dict[str, Any]] = []
    nodes_rev: list[str] = []
    cur: Label | None = lab
    while cur is not None:
        nodes_rev.append(cur.node)
        if cur.action.get("type") != "START":
            actions.append(cur.action)
        if cur.pred_id is None:
            break
        cur = labels_by_id.get(cur.pred_id)
    actions.reverse()
    nodes_rev.reverse()
    # Compress consecutive duplicate nodes from WAIT/CHARGE
    path: list[str] = []
    for n in nodes_rev:
        if not path or path[-1] != n:
            path.append(n)
    return path, actions


def _uses_terminal_valuation(inst: RoutingInstance) -> bool:
    return getattr(inst, "objective_mode", "enroute_incremental_cost") == "energy_replenishment_cost"


def _limit_result(
    *,
    best: Label | None,
    best_total: int | None,
    labels_by_id: dict[int, Label],
    inst: RoutingInstance,
    generated: int,
    expanded: int,
    dominated: int,
    t0: float,
    reason: str,
) -> SolveResult:
    """LIMIT_REACHED with reconstructed incumbent when one exists.

    An independently replay-valid incumbent certifies modeled feasibility of
    that itinerary but **not** optimality. Objective is reported as the
    incumbent value (a feasible upper bound on the optimum); it is not a
    proved dual bound. Without a destination incumbent the objective is null.
    """
    path: list[str] = []
    actions: list[dict[str, Any]] = []
    witness_ok = False
    witness_reason: str | None = None
    if best is not None and best_total is not None:
        path, actions = _reconstruct(labels_by_id, best)
        rep = replay_solution(inst, actions, expected_cost=best_total)
        witness_ok = bool(rep.ok)
        witness_reason = None if rep.ok else rep.reason
        if not rep.ok:
            # Keep diagnostics but do not advertise a failed itinerary as a witness.
            path, actions = [], []
    stats = _stats(generated, expanded, dominated, t0, best, best_total)
    stats.update(
        {
            "termination_reason": reason,
            "optimality_proven": False,
            "feasible_incumbent_verified": witness_ok,
            "incumbent_replay_ok": witness_ok,
            "incumbent_replay_reason": witness_reason,
            # Feasible incumbent objective is an upper bound on the true optimum
            # when the witness verifies; otherwise unknown.
            "objective_bound_kind": ("feasible_ub" if witness_ok else None),
            "objective_bound": (best_total if witness_ok else None),
        }
    )
    return SolveResult(
        status=SolverStatus.LIMIT_REACHED,
        objective=best_total if witness_ok else (best_total if best is not None else None),
        path_nodes=path,
        actions=actions,
        final_label=best if witness_ok else best,
        stats=stats,
    )


def solve_mrls(
    inst: RoutingInstance,
    *,
    use_dominance: bool = True,
    compare_energy: bool = False,
    diagnostic_mode: bool = False,
    max_expansions: int | None = 200_000,
    max_seconds: float | None = 30.0,
) -> SolveResult:
    """
    Exact MRLS for the finite discrete instance (with optional computational limits).

    Priority: minimize total objective cost, then arrival time among equal totals.

    Dominance (default): conservative same-(node,time) rule that requires energy
    equality (``compare_energy=False``). Energy-monotone pruning is available only
    under ``diagnostic_mode=True`` with ``compare_energy=True`` and is known to be
    unsound with charge quanta / headroom and SOC taper — see Step 3 verification
    report. Production and certification callers must leave ``diagnostic_mode``
    false.

    ``enroute_incremental_cost``: first destination label popped is optimal.
    ``energy_replenishment_cost``: continue while unfinished labels can beat the
    best completed total (en-route + nonnegative terminal shortfall); prune when
    ``lab.cost > incumbent_total`` (strict). Equal-cost unfinished labels are kept
    so an equal-total earlier arrival is not discarded.
    """
    if compare_energy and not diagnostic_mode:
        raise ValueError(
            "unsafe energy-monotone dominance (compare_energy=True) requires "
            "diagnostic_mode=True; production/certification must use the "
            "conservative equal-energy default"
        )
    validate_routing_instance(inst)
    t0 = time.perf_counter()
    store = DominanceStore(enabled=use_dominance, compare_energy=compare_energy)
    labels_by_id: dict[int, Label] = {}
    next_id = 0
    terminal_mode = _uses_terminal_valuation(inst)

    start = Label(
        node=inst.origin,
        t=0,
        E_truck=inst.E_truck_init,
        E_trailer=inst.E_trailer_init,
        cost=0,
        pred_id=None,
        action={"type": "START"},
        label_id=next_id,
        can_charge=inst.origin in inst.active_stations,
    )
    next_id += 1
    labels_by_id[start.label_id] = start
    store.accept(start)

    # heap entries: (cost, t, label_id)
    heap: list[tuple[int, int, int]] = []
    heappush(heap, (start.cost, start.t, start.label_id))

    generated = 1
    expanded = 0
    best: Label | None = None
    best_total: int | None = None

    while heap:
        if max_seconds is not None and (time.perf_counter() - t0) > max_seconds:
            return _limit_result(
                best=best,
                best_total=best_total,
                labels_by_id=labels_by_id,
                inst=inst,
                generated=generated,
                expanded=expanded,
                dominated=store.dominated_count,
                t0=t0,
                reason="max_seconds",
            )
        if max_expansions is not None and expanded >= max_expansions:
            return _limit_result(
                best=best,
                best_total=best_total,
                labels_by_id=labels_by_id,
                inst=inst,
                generated=generated,
                expanded=expanded,
                dominated=store.dominated_count,
                t0=t0,
                reason="max_expansions",
            )

        _c, _t, lid = heappop(heap)
        lab = labels_by_id[lid]

        # Strict prune under terminal valuation: residual en-route + terminal ≥ 0,
        # so cost > incumbent_total cannot improve; cost == incumbent_total may
        # still reach an equal-total earlier arrival.
        if terminal_mode and best_total is not None and lab.cost > best_total:
            continue

        if lab.node == inst.destination:
            total = total_objective_cents(inst, lab.cost, lab.E_truck, lab.E_trailer)
            better = best_total is None or total < best_total
            tie_faster = (
                best_total is not None
                and total == best_total
                and best is not None
                and lab.t < best.t
            )
            if better or tie_faster:
                best = lab
                best_total = total
            if not terminal_mode:
                path, actions = _reconstruct(labels_by_id, lab)
                return SolveResult(
                    status=SolverStatus.OPTIMAL,
                    objective=total,
                    path_nodes=path,
                    actions=actions,
                    final_label=lab,
                    stats=_stats(generated, expanded, store.dominated_count, t0, lab, total),
                )
            # Terminal mode: do not expand from destination; keep searching.
            continue

        expanded += 1

        # DRIVE
        for arc in inst.outgoing(lab.node):
            r = apply_drive(inst, lab, arc, next_id)
            if not r.ok or r.label is None:
                continue
            generated += 1
            nxt = r.label
            next_id += 1
            if terminal_mode and best_total is not None and nxt.cost > best_total:
                continue
            if store.accept(nxt):
                labels_by_id[nxt.label_id] = nxt
                heappush(heap, (nxt.cost, nxt.t, nxt.label_id))

        # CHARGE (at most one burst per visit; see Label.can_charge)
        if lab.can_charge and lab.node in inst.active_stations:
            headroom = inst.E_truck_cap - lab.E_truck
            q = max(1, int(inst.energy_quantum_kwh))
            for de in range(q, headroom + 1, q):
                r = apply_charge(inst, lab, de, next_id)
                if not r.ok or r.label is None:
                    continue
                generated += 1
                nxt = r.label
                next_id += 1
                if terminal_mode and best_total is not None and nxt.cost > best_total:
                    continue
                if store.accept(nxt):
                    labels_by_id[nxt.label_id] = nxt
                    heappush(heap, (nxt.cost, nxt.t, nxt.label_id))

        # WAIT (HOS-in-search: qualifying break, or remainder after short CHARGE)
        if getattr(inst, "hos_in_search", False):
            from morocco_etruck.optimization.resource_transitions import (
                _hos_limits,
                _hos_rest_nodes,
            )

            _max_d, min_break, _max_daily = _hos_limits(inst)
            wait_ks: list[int] = []
            prev = str((lab.action or {}).get("type") or "")
            accum0 = (
                int(lab.stationary_accum_steps)
                if prev in ("CHARGE", "WAIT") and lab.node in _hos_rest_nodes(inst)
                else 0
            )
            need = max(0, int(min_break) - accum0)
            for k in (need, min_break):
                if 1 <= k <= int(inst.wait_max_steps) and k not in wait_ks:
                    wait_ks.append(k)
        else:
            wait_ks = list(range(1, inst.wait_max_steps + 1))
        for k in wait_ks:
            r = apply_wait(inst, lab, k, next_id)
            if not r.ok or r.label is None:
                continue
            generated += 1
            nxt = r.label
            next_id += 1
            if terminal_mode and best_total is not None and nxt.cost > best_total:
                continue
            if store.accept(nxt):
                labels_by_id[nxt.label_id] = nxt
                heappush(heap, (nxt.cost, nxt.t, nxt.label_id))

    if best is not None and best_total is not None:
        path, actions = _reconstruct(labels_by_id, best)
        return SolveResult(
            status=SolverStatus.OPTIMAL,
            objective=best_total,
            path_nodes=path,
            actions=actions,
            final_label=best,
            stats=_stats(generated, expanded, store.dominated_count, t0, best, best_total),
        )

    return SolveResult(
        status=SolverStatus.INFEASIBLE,
        objective=None,
        path_nodes=[],
        actions=[],
        final_label=None,
        stats=_stats(generated, expanded, store.dominated_count, t0, None, None),
    )


def _stats(
    generated: int,
    expanded: int,
    dominated: int,
    t0: float,
    best: Label | None,
    best_total: int | None,
) -> dict[str, Any]:
    return {
        "labels_generated": generated,
        "labels_expanded": expanded,
        "labels_dominated": dominated,
        "runtime_s": time.perf_counter() - t0,
        "best_cost": best_total if best_total is not None else (best.cost if best else None),
        "best_enroute_cost": best.cost if best else None,
    }
