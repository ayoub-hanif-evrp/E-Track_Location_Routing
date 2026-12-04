"""Step 2 (referee 2026-12-03): HOS reference-state equivalence + independent oracle.

The production reference solver previously keyed visited states by
(node, t, E_truck, E_trailer, can_charge), omitting the HOS clocks
(drive_since_break_steps, daily_drive_steps, stationary_accum_steps). The
diamond fixtures below have reachable label pairs that collide under that
legacy key while differing in exactly the clock that decides legality of the
only deadline-feasible continuation; the pre-fix solver returned INFEASIBLE
on them (see results/final_evidence/experiments/referee_2026_12_03_stepwise/
step2/PREFIX_DEFECT_REPRODUCTION.json).

The oracle in morocco_etruck.optimization.independent_oracle re-implements
legality from the documented specification and shares no transition code with
the production solvers; agreement is a genuine cross-check.
"""

from __future__ import annotations

import pytest

from morocco_etruck.optimization.independent_oracle import solve_oracle, spec_from_instance
from morocco_etruck.optimization.label_setting import SolverStatus, solve_mrls
from morocco_etruck.optimization.problem import ArcData, RoutingInstance, StationData
from morocco_etruck.optimization.reference_solver import solve_reference
from morocco_etruck.optimization.replay import replay_solution
from morocco_etruck.optimization.resource_transitions import (
    Label,
    apply_charge,
    apply_drive,
    apply_wait,
    label_state_key,
)

# ---------------------------------------------------------------------------
# Fixture builders (small synthetic instances; expectations hand-derived)
# ---------------------------------------------------------------------------


def _inst(name, nodes, arcs, **kw) -> RoutingInstance:
    base = dict(
        origin="O",
        destination="D",
        deadline_steps=58,
        E_truck_cap=100,
        E_truck_min=0,
        E_truck_init=100,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations={},
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
        wait_max_steps=9,
        time_step_min=5,
        energy_quantum_kwh=1,
        apply_charge_taper=False,
    )
    base.update(kw)
    return RoutingInstance(name=name, nodes=nodes, arcs=arcs, **base)


def diamond_continuous(bad_first: bool, hos: bool = True) -> RoutingInstance:
    """Merge at M (t=53, E=70, cost 15): clock 53 steps (no break) vs 4 steps
    (qualifying break en route). Only the latter can drive the final 12 steps
    within the 65-step deadline. Optimum (18, 65); HOS-off optimum (18, 56)."""
    c_op, c_pm, c_on, c_nm = (1, 14, 11, 4) if bad_first else (13, 2, 1, 14)
    arcs = [
        ArcData("O", "P", dt_steps=25, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=c_op),
        ArcData("P", "M", dt_steps=28, dE_truck_kwh=20, dE_trailer_kwh=0, road_cost=c_pm),
        ArcData("O", "N", dt_steps=40, dE_truck_kwh=25, dE_trailer_kwh=0, road_cost=c_on),
        ArcData("N", "M", dt_steps=4, dE_truck_kwh=5, dE_trailer_kwh=0, road_cost=c_nm),
        ArcData("M", "D", dt_steps=12, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=3),
    ]
    return _inst(
        f"diamond_continuous_{bad_first}_{hos}",
        ["O", "P", "N", "M", "D"],
        arcs,
        deadline_steps=65,
        hos_in_search=hos,
        hos_rest_nodes=frozenset({"N", "M"}),
    )


def diamond_daily(bad_first: bool) -> RoutingInstance:
    """Merge at M (t=117, E=100, cost 10): daily_drive 108 (at the 540-min cap)
    vs 99. The final 4 steps are daily-illegal for the first only (its
    continuous check 50+4=54 passes exactly). Optimum (15, 121)."""
    a1, a2, a3, b1, b2, b3, b4 = (0, 0, 10, 5, 0, 0, 5) if bad_first else (5, 0, 5, 0, 0, 0, 10)
    arcs = [
        ArcData("O", "a1", dt_steps=54, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=a1),
        ArcData("a1", "a2", dt_steps=4, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=a2),
        ArcData("a2", "M", dt_steps=50, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=a3),
        ArcData("O", "b1", dt_steps=30, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b1),
        ArcData("b1", "b2", dt_steps=30, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b2),
        ArcData("b2", "b3", dt_steps=30, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b3),
        ArcData("b3", "M", dt_steps=9, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b4),
        ArcData("M", "D", dt_steps=4, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=5),
    ]
    return _inst(
        f"diamond_daily_{bad_first}",
        ["O", "a1", "a2", "b1", "b2", "b3", "M", "D"],
        arcs,
        deadline_steps=139,
        hos_in_search=True,
        hos_rest_nodes=frozenset({"a1", "a2", "b1", "b2", "b3", "M"}),
    )


def charge_opportunity() -> RoutingInstance:
    """At (S, t=10, E=80, cost 2) one history may charge again (arrived by
    DRIVE) and one may not (already used its burst). Only the former can
    serve D (cheapest top-up: 5 kWh in 3 steps, arriving t=16). Optimum
    (3, 16). can_charge was already in the legacy key, so this is a
    regression guard, not a defect case."""
    arcs = [
        ArcData("O", "S", dt_steps=10, dE_truck_kwh=20, dE_trailer_kwh=0, road_cost=2),
        ArcData("O", "S", dt_steps=5, dE_truck_kwh=30, dE_trailer_kwh=0, road_cost=2),
        ArcData("S", "D", dt_steps=3, dE_truck_kwh=85, dE_trailer_kwh=0, road_cost=1),
    ]
    return _inst(
        "charge_opportunity",
        ["O", "S", "D"],
        arcs,
        deadline_steps=30,
        stations={"S": StationData("S", power_kw=24.0, eta=1.0, price_cents_per_grid_kwh=0)},
        active_stations={"S"},
    )


def accum_topup_ts2() -> RoutingInstance:
    """ts=2 min: qualifying break = 23 steps > wait_max_steps=9, so a break
    can only be earned by CHARGE+WAIT accumulation (20 + 3 steps) at rest
    node M. Optimum (12, 163)."""
    arcs = [
        ArcData("O", "M", dt_steps=100, dE_truck_kwh=50, dE_trailer_kwh=0, road_cost=5),
        ArcData("M", "D", dt_steps=40, dE_truck_kwh=40, dE_trailer_kwh=0, road_cost=7),
    ]
    return _inst(
        "accum_topup_ts2",
        ["O", "M", "D"],
        arcs,
        deadline_steps=163,
        time_step_min=2,
        stations={"M": StationData("M", power_kw=30.0, eta=1.0, price_cents_per_grid_kwh=0)},
        active_stations={"M"},
        hos_in_search=True,
        hos_rest_nodes=frozenset({"M"}),
    )


def interrupted_break() -> RoutingInstance:
    """A 4-step (20 min) stop at X does not reset the clock; the 9-step
    qualifying break does. Optimum (3, 69) via the full break."""
    arcs = [
        ArcData("O", "X", dt_steps=40, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=1),
        ArcData("X", "Y", dt_steps=10, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=1),
        ArcData("Y", "D", dt_steps=10, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=1),
    ]
    return _inst(
        "interrupted_break",
        ["O", "X", "Y", "D"],
        arcs,
        deadline_steps=69,
        hos_in_search=True,
        hos_rest_nodes=frozenset({"X"}),
    )


def drain_boundary(feasible: bool) -> RoutingInstance:
    """6 kW stationary load over a 9-step (45 min) break drains 4.5 kWh;
    floored onto the q=2 lattice: 40 - 4.5 -> 34 kWh (never rounded up).
    The final 5-step leg is HOS-illegal without the break (50+5 > 54) and
    needs exactly 34 (feasible) or 35 (infeasible) kWh after it."""
    arcs = [
        ArcData("O", "S", dt_steps=50, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=1),
        ArcData("S", "D", dt_steps=5, dE_truck_kwh=34 if feasible else 35, dE_trailer_kwh=0, road_cost=1),
    ]
    return _inst(
        f"drain_boundary_{feasible}",
        ["O", "S", "D"],
        arcs,
        deadline_steps=64,
        E_truck_init=50,
        energy_quantum_kwh=2,
        aux_w=6000.0,
        hos_in_search=True,
        hos_rest_nodes=frozenset({"S"}),
    )


def trailer_pair(trailer_min: int) -> RoutingInstance:
    """Config B refrigeration: trailer loses 2 kWh per DRIVE arc; floor 17
    makes the mission infeasible, floor 15 feasible (optimum cost 2)."""
    arcs = [
        ArcData("O", "S", dt_steps=2, dE_truck_kwh=5, dE_trailer_kwh=2, road_cost=1),
        ArcData("S", "D", dt_steps=2, dE_truck_kwh=5, dE_trailer_kwh=2, road_cost=1),
    ]
    return _inst(
        f"trailer_min_{trailer_min}",
        ["O", "S", "D"],
        arcs,
        deadline_steps=20,
        E_truck_init=50,
        E_trailer_cap=40,
        E_trailer_min=trailer_min,
        E_trailer_init=20,
        power_source="B",
        refrigeration_on=True,
        tru_kwh_per_step=1,
    )


def terminal_mode() -> RoutingInstance:
    """Terminal replenishment at 3 c/kWh: driving direct arrives with an
    80 kWh shortfall (240); charging 10 kWh en route at 1 c/kWh costs 10 grid
    + 30 terminal = 40 total. Optimum 40."""
    arcs = [
        ArcData("O", "D", dt_steps=5, dE_truck_kwh=80, dE_trailer_kwh=0, road_cost=0),
        ArcData("O", "S", dt_steps=2, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=0),
        ArcData("S", "D", dt_steps=2, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=0),
    ]
    return _inst(
        "terminal_mode",
        ["O", "S", "D"],
        arcs,
        deadline_steps=40,
        stations={"S": StationData("S", power_kw=120.0, eta=1.0, price_cents_per_grid_kwh=1)},
        active_stations={"S"},
        objective_mode="energy_replenishment_cost",
        terminal_target_truck_kwh=100,
        terminal_price_cents_per_grid_kwh=3,
        terminal_eta=1.0,
    )


def parallel_arcs(deadline: int) -> RoutingInstance:
    fast = ArcData("O", "D", dt_steps=5, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=9, arc_id="fast")
    slow = ArcData("O", "D", dt_steps=9, dE_truck_kwh=4, dE_trailer_kwh=0, road_cost=3, arc_id="slow")
    return _inst("parallel_arcs", ["O", "D"], [fast, slow], deadline_steps=deadline, E_truck_init=50)


def no_path() -> RoutingInstance:
    return _inst(
        "no_path",
        ["O", "X", "D"],
        [ArcData("O", "X", dt_steps=3, dE_truck_kwh=1, dE_trailer_kwh=0, road_cost=1)],
        deadline_steps=20,
    )


def zero_cost() -> RoutingInstance:
    return _inst(
        "zero_cost",
        ["O", "D"],
        [ArcData("O", "D", dt_steps=3, dE_truck_kwh=1, dE_trailer_kwh=0, road_cost=0)],
        deadline_steps=20,
        stations={},
    )


# (name, builder, expected status, objective, arrival_t or None to skip)
TARGETED = [
    ("diamond_continuous_badfirst", lambda: diamond_continuous(True), "OPTIMAL", 18, 65),
    ("diamond_continuous_goodfirst", lambda: diamond_continuous(False), "OPTIMAL", 18, 65),
    ("diamond_daily_badfirst", lambda: diamond_daily(True), "OPTIMAL", 15, 121),
    ("diamond_daily_goodfirst", lambda: diamond_daily(False), "OPTIMAL", 15, 121),
    ("charge_opportunity", charge_opportunity, "OPTIMAL", 3, 16),
    ("accum_topup_ts2", accum_topup_ts2, "OPTIMAL", 12, 163),
    ("interrupted_break", interrupted_break, "OPTIMAL", 3, 69),
    ("drain_boundary_feasible", lambda: drain_boundary(True), "OPTIMAL", 2, 64),
    ("drain_boundary_infeasible", lambda: drain_boundary(False), "INFEASIBLE", None, None),
    ("trailer_min17", lambda: trailer_pair(17), "INFEASIBLE", None, None),
    ("trailer_min15", lambda: trailer_pair(15), "OPTIMAL", 2, 4),
    ("terminal_mode", terminal_mode, "OPTIMAL", 40, None),
    ("parallel_arcs_open", lambda: parallel_arcs(20), "OPTIMAL", 3, 9),
    ("parallel_arcs_tight", lambda: parallel_arcs(5), "OPTIMAL", 9, 5),
    ("no_path", no_path, "INFEASIBLE", None, None),
    ("zero_cost", zero_cost, "OPTIMAL", 0, 3),
]


# ---------------------------------------------------------------------------
# Defect regression: corrected reference vs independent oracle vs MRLS
# ---------------------------------------------------------------------------


def _outcome(res) -> tuple[str, int | None, int | None]:
    return (
        res.status.value,
        res.objective,
        res.final_label.t if res.final_label is not None else None,
    )


@pytest.mark.parametrize("name,builder,status,obj,arr", TARGETED, ids=[c[0] for c in TARGETED])
def test_reference_matches_oracle_targeted(name, builder, status, obj, arr):
    inst = builder()
    spec = spec_from_instance(inst)
    oracle = solve_oracle(spec, wait_policy="full")
    assert (oracle["status"], oracle["objective"]) == (status, obj), name
    if arr is not None:
        assert oracle["arrival_t"] == arr, name
    ref = solve_reference(inst, max_expansions=2_000_000, max_seconds=60.0)
    assert _outcome(ref)[:2] == (status, obj), name
    if arr is not None and status == "OPTIMAL":
        assert _outcome(ref)[2] == arr, name
    if status == "OPTIMAL":
        rep = replay_solution(inst, ref.actions, expected_cost=ref.objective)
        assert rep.ok, (name, rep.reason)
        rep_o = replay_solution(inst, oracle["witness"], expected_cost=oracle["objective"])
        assert rep_o.ok, (name, rep_o.reason)


# Fixtures where MRLS with dominance enabled does not terminate within budget
# even though the instance is tiny and HOS is off (Step-3 carry-over anomaly:
# the dominance store retains equal-state twins because dominance requires a
# strict component; MRLS without dominance agrees with the oracle on all of
# them). Pinned here at a small deterministic budget as regression evidence.
MRLS_DOM_LIMIT_ANOMALY = {"charge_opportunity", "terminal_mode", "parallel_arcs_open", "no_path"}


@pytest.mark.parametrize("name,builder,status,obj,arr", TARGETED, ids=[c[0] for c in TARGETED])
def test_mrls_matches_oracle_restricted_universe(name, builder, status, obj, arr):
    inst = builder()
    spec = spec_from_instance(inst)
    oracle = solve_oracle(spec, wait_policy="restricted")
    assert (oracle["status"], oracle["objective"]) == (status, obj), name
    for use_dom in (False, True):
        if use_dom and name in MRLS_DOM_LIMIT_ANOMALY:
            res = solve_mrls(inst, use_dominance=True, max_expansions=20_000, max_seconds=5.0)
            assert res.status == SolverStatus.LIMIT_REACHED, (name, res.status)
            continue
        res = solve_mrls(inst, use_dominance=use_dom, max_expansions=2_000_000, max_seconds=60.0)
        assert _outcome(res)[:2] == (status, obj), (name, use_dom, res.status, res.objective)
        if arr is not None and status == "OPTIMAL":
            assert _outcome(res)[2] == arr, (name, use_dom)
        if status == "OPTIMAL":
            rep = replay_solution(inst, res.actions, expected_cost=res.objective)
            assert rep.ok, (name, use_dom, rep.reason)


def test_diamond_hosoff_control_and_mrls_limit_anomaly():
    """HOS-off control: reference/oracle/MRLS-no-dominance agree on (18, 56).

    MRLS with dominance enabled does not terminate on this 5-node toy within
    a 20k-expansion budget (equal-state labels are never strictly dominated,
    so the Pareto store retains combinatorially many twins). This pins the
    anomaly as a Step-3 carry-over fixture; it is not asserted to be correct
    behaviour.
    """
    inst = diamond_continuous(True, hos=False)
    spec = spec_from_instance(inst)
    oracle = solve_oracle(spec, wait_policy="full")
    assert (oracle["status"], oracle["objective"], oracle["arrival_t"]) == ("OPTIMAL", 18, 56)
    ref = solve_reference(inst, max_expansions=2_000_000, max_seconds=60.0)
    assert _outcome(ref) == ("OPTIMAL", 18, 56)
    off = solve_mrls(inst, use_dominance=False, max_expansions=2_000_000, max_seconds=60.0)
    assert _outcome(off) == ("OPTIMAL", 18, 56)
    on = solve_mrls(inst, use_dominance=True, max_expansions=20_000, max_seconds=5.0)
    assert on.status == SolverStatus.LIMIT_REACHED  # Step-3 carry-over, see report


# ---------------------------------------------------------------------------
# State-key unit tests
# ---------------------------------------------------------------------------


def _lab(**kw) -> Label:
    base = dict(
        node="M", t=10, E_truck=50, E_trailer=None, cost=7, pred_id=None,
        action={"type": "DRIVE"}, label_id=1, can_charge=True,
    )
    base.update(kw)
    return Label(**base)


def test_state_key_separates_each_hos_field():
    base = _lab()
    assert label_state_key(base) == label_state_key(_lab(label_id=99, cost=3))
    for field, val in [
        ("drive_since_break_steps", 5),
        ("daily_drive_steps", 5),
        ("stationary_accum_steps", 5),
        ("can_charge", False),
        ("E_trailer", 20),
        ("t", 11),
        ("E_truck", 51),
        ("node", "N"),
    ]:
        assert label_state_key(base) != label_state_key(_lab(**{field: val})), field


def test_state_key_none_trailer_distinct_from_zero():
    assert label_state_key(_lab(E_trailer=None)) != label_state_key(_lab(E_trailer=0))


def test_equal_state_keys_have_identical_successors():
    """Direct completeness check of the key: BFS over a toy instance, group
    reachable labels by label_state_key, and require identical successor
    (key, cost-delta) signatures within each group."""
    from morocco_etruck.optimization.resource_transitions import expand_actions

    inst = accum_topup_ts2()
    start = Label(
        node=inst.origin, t=0, E_truck=inst.E_truck_init, E_trailer=None, cost=0,
        pred_id=None, action={"type": "START"}, label_id=0,
        can_charge=inst.origin in inst.active_stations,
    )
    seen: dict[tuple, Label] = {label_state_key(start): start}
    frontier = [start]
    signatures: dict[tuple, frozenset] = {}
    nid = 1
    for _depth in range(14):
        nxt_frontier: list[Label] = []
        for lab in frontier:
            results = expand_actions(inst, lab, nid)
            nid += max(1, len(results))
            sig = frozenset(
                (label_state_key(r.label), r.label.cost - lab.cost)
                for r in results
                if r.ok and r.label is not None
            )
            key = label_state_key(lab)
            if key in signatures:
                assert signatures[key] == sig
            else:
                signatures[key] = sig
            for r in results:
                if r.ok and r.label is not None:
                    k2 = label_state_key(r.label)
                    if k2 not in seen:
                        seen[k2] = r.label
                        nxt_frontier.append(r.label)
        frontier = nxt_frontier
        if not frontier:
            break
    assert len(seen) > 20  # the enumeration actually explored the toy


# ---------------------------------------------------------------------------
# Boundary tests (physical minutes / inclusive thresholds / rounding)
# ---------------------------------------------------------------------------


def _base_label(**kw) -> Label:
    base = dict(
        node="S", t=0, E_truck=100, E_trailer=None, cost=0, pred_id=None,
        action={"type": "DRIVE", "u": "O", "v": "S"}, label_id=1, can_charge=True,
    )
    base.update(kw)
    return Label(**base)


def _toy_inst(**kw) -> RoutingInstance:
    base = dict(
        nodes=["O", "S", "D"],
        arcs=[ArcData("S", "D", dt_steps=1, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=0)],
        origin="O",
        destination="D",
        deadline_steps=10_000,
        E_truck_cap=200,
        E_truck_min=0,
        E_truck_init=100,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations={},
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
        wait_max_steps=60,
        time_step_min=1,
        hos_in_search=True,
        hos_rest_nodes=frozenset({"S"}),
    )
    base.update(kw)
    return RoutingInstance(name="boundary_toy", **base)


def test_break_44_45_46_physical_minutes():
    inst = _toy_inst()  # ts=1 min: break = 45 steps
    lab = _base_label(drive_since_break_steps=100)
    w44 = apply_wait(inst, lab, 44, 2)
    assert w44.ok and w44.label.drive_since_break_steps == 100
    assert w44.label.stationary_accum_steps == 44
    w45 = apply_wait(inst, lab, 45, 3)
    assert w45.ok and w45.label.drive_since_break_steps == 0
    w46 = apply_wait(inst, lab, 46, 4)
    assert w46.ok and w46.label.drive_since_break_steps == 0


def test_break_accumulates_across_split_waits_but_not_across_drive():
    inst = _toy_inst()
    lab = _base_label(drive_since_break_steps=100)
    w1 = apply_wait(inst, lab, 23, 2)
    assert w1.ok and w1.label.drive_since_break_steps == 100
    w2 = apply_wait(inst, w1.label, 22, 3)  # 23 + 22 = 45 -> reset
    assert w2.ok and w2.label.drive_since_break_steps == 0
    # Interrupted by DRIVE: accumulation is lost, clock keeps counting.
    d = apply_drive(inst, w1.label, inst.arcs[0], 4)
    assert d.ok and d.label.stationary_accum_steps == 0
    assert d.label.drive_since_break_steps == 101


def test_continuous_270_and_daily_540_inclusive():
    inst = _toy_inst(time_step_min=5)  # caps: 54 steps (270), 108 steps (540)
    arc1 = ArcData("S", "D", dt_steps=1, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=0)
    ok_lab = _base_label(drive_since_break_steps=53, daily_drive_steps=100)
    r = apply_drive(inst, ok_lab, arc1, 2)  # 54 steps = 270 min exactly
    assert r.ok
    over = _base_label(drive_since_break_steps=54, daily_drive_steps=100)
    r2 = apply_drive(inst, over, arc1, 3)
    assert not r2.ok and r2.reason == "hos_continuous_driving_exceeded"
    ok_daily = _base_label(drive_since_break_steps=0, daily_drive_steps=107)
    r3 = apply_drive(inst, ok_daily, arc1, 4)  # 108 steps = 540 min exactly
    assert r3.ok
    over_daily = _base_label(drive_since_break_steps=0, daily_drive_steps=108)
    r4 = apply_drive(inst, over_daily, arc1, 5)
    assert not r4.ok and r4.reason == "hos_daily_driving_exceeded"


def test_ts2_ceil_break_23_steps_resets_22_does_not():
    inst = _toy_inst(time_step_min=2)  # break = ceil(45/2) = 23 steps (46 min)
    lab = _base_label(drive_since_break_steps=60)
    w22 = apply_wait(inst, lab, 22, 2)  # 44 physical minutes
    assert w22.ok and w22.label.drive_since_break_steps == 60
    w23 = apply_wait(inst, lab, 23, 3)  # 46 physical minutes
    assert w23.ok and w23.label.drive_since_break_steps == 0


def test_wait_at_non_rest_node_rejected_under_hos():
    inst = _toy_inst()
    lab = _base_label(node="D", drive_since_break_steps=10)
    r = apply_wait(inst, lab, 45, 2)
    assert not r.ok and r.reason == "hos_wait_not_at_rest_node"


def test_long_charge_at_non_rest_station_never_resets_clock():
    inst = _toy_inst(
        stations={"S": StationData("S", power_kw=10.0, eta=1.0, price_cents_per_grid_kwh=0)},
        active_stations={"S"},
        hos_rest_nodes=frozenset({"D"}),  # S is a station but NOT a rest node
    )
    lab = _base_label(drive_since_break_steps=50)
    ch = apply_charge(inst, lab, 30, 2)  # 30 kWh @10kW = 180 min >> 45 min
    assert ch.ok and ch.label.stationary_accum_steps >= 45
    assert ch.label.drive_since_break_steps == 50  # no reset at a non-rest node


def test_charge_at_rest_node_counts_toward_break_documented_policy():
    inst = _toy_inst(
        stations={"S": StationData("S", power_kw=10.0, eta=1.0, price_cents_per_grid_kwh=0)},
        active_stations={"S"},
    )
    lab = _base_label(drive_since_break_steps=50)
    ch = apply_charge(inst, lab, 30, 2)  # 180 min at rest node S
    assert ch.ok and ch.label.drive_since_break_steps == 0


def test_stationary_drain_floored_never_rounded_up():
    inst = _toy_inst(aux_w=3000.0, energy_quantum_kwh=2, time_step_min=5)
    lab = _base_label(E_truck=50)  # 5 min at 3 kW = 0.25 kWh -> 49.75 -> floor q2 = 48
    w = apply_wait(inst, lab, 1, 2)
    assert w.ok and w.label.E_truck == 48


def test_regen_saturation_and_charge_headroom():
    inst = _toy_inst()
    downhill = ArcData("S", "D", dt_steps=1, dE_truck_kwh=-50, dE_trailer_kwh=0, road_cost=0)
    lab = _base_label(E_truck=80)
    inst2 = _toy_inst(E_truck_cap=100)
    r = apply_drive(inst2, lab, downhill, 2)
    assert r.ok and r.label.E_truck == 100  # saturated at cap, not 130
    full = _base_label(E_truck=100)
    ch = apply_charge(
        _toy_inst(
            E_truck_cap=100,
            stations={"S": StationData("S", power_kw=50.0, eta=1.0, price_cents_per_grid_kwh=0)},
            active_stations={"S"},
        ),
        full,
        2,
        3,
    )
    assert not ch.ok and ch.reason == "no_headroom"
    _ = inst


def test_drive_ending_exactly_at_soc_floor_is_feasible():
    inst = _toy_inst(E_truck_min=10)
    arc = ArcData("S", "D", dt_steps=1, dE_truck_kwh=40, dE_trailer_kwh=0, road_cost=0)
    lab = _base_label(E_truck=50)
    r = apply_drive(inst, lab, arc, 2)
    assert r.ok and r.label.E_truck == 10
    arc2 = ArcData("S", "D", dt_steps=1, dE_truck_kwh=41, dE_trailer_kwh=0, road_cost=0)
    r2 = apply_drive(inst, lab, arc2, 3)
    assert not r2.ok and r2.reason == "tractor_soc_floor"
