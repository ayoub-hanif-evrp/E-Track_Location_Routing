"""Conservative dominance unit tests."""

from __future__ import annotations

from morocco_etruck.optimization.dominance import DominanceStore, dominates
from morocco_etruck.optimization.resource_transitions import Label


def _L(node="n", t=0, E=50, cost=10, trailer=None, can_charge=True, lid=0, **kw):
    return Label(
        node, t, E, trailer, cost, None, {"type": "X"}, lid, can_charge,
        drive_since_break_steps=int(kw.get("drive_since_break_steps", 0)),
        daily_drive_steps=int(kw.get("daily_drive_steps", 0)),
        stationary_accum_steps=int(kw.get("stationary_accum_steps", 0)),
    )


def test_dominates_requires_same_node_time():
    assert not dominates(_L(t=0), _L(t=1))
    assert not dominates(_L(node="a"), _L(node="b"))


def test_default_dominance_requires_energy_equality():
    """Conservative default: unequal energies never dominate (headroom/taper)."""
    a = _L(E=60, cost=5)
    b = _L(E=50, cost=10)
    assert not dominates(a, b)
    assert not dominates(b, a)
    # Equal energy: lower cost dominates.
    assert dominates(_L(E=50, cost=5), _L(E=50, cost=10))


def test_opt_in_energy_monotone_dominance():
    """Unsafe opt-in retained for diagnostics; not the production default."""
    a = _L(E=60, cost=5)
    b = _L(E=50, cost=10)
    assert dominates(a, b, compare_energy=True)
    assert not dominates(b, a, compare_energy=True)


def test_earlier_time_does_not_dominate():
    a = _L(t=0, E=60, cost=5)
    b = _L(t=1, E=50, cost=10)
    assert not dominates(a, b)
    assert not dominates(a, b, compare_energy=True)


def test_store_rejects_dominated_equal_energy():
    store = DominanceStore(enabled=True)  # conservative default
    assert store.accept(_L(E=50, cost=10, lid=1))
    assert not store.accept(_L(E=50, cost=20, lid=2))  # worse cost, same energy
    assert store.dominated_count >= 1
    # Different energy is kept under conservative rule.
    assert store.accept(_L(E=40, cost=10, lid=3))


def test_store_exact_state_dedup_even_with_dominance():
    store = DominanceStore(enabled=True)
    assert store.accept(_L(E=50, cost=10, lid=1))
    assert not store.accept(_L(E=50, cost=10, lid=2))  # exact twin


def test_can_charge_resource():
    a = _L(E=50, cost=10, can_charge=True)
    b = _L(E=50, cost=10, can_charge=False)
    assert dominates(a, b)
    assert not dominates(b, a)


def test_solve_mrls_rejects_unsafe_compare_energy_without_diagnostic_mode():
    """Production/certification path must not enable energy-monotone dominance."""
    import pytest
    from morocco_etruck.optimization.label_setting import solve_mrls
    from morocco_etruck.optimization.problem import ArcData, RoutingInstance

    inst = RoutingInstance(
        name="tiny",
        nodes=["O", "D"],
        arcs=[ArcData("O", "D", dt_steps=1, dE_truck_kwh=1, dE_trailer_kwh=0, road_cost=1)],
        origin="O",
        destination="D",
        deadline_steps=10,
        E_truck_cap=100,
        E_truck_min=0,
        E_truck_init=50,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations={},
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
    )
    with pytest.raises(ValueError, match="diagnostic_mode"):
        solve_mrls(inst, compare_energy=True, diagnostic_mode=False, max_expansions=10)
