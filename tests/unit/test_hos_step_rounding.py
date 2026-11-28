"""Conservative HOS step rounding: floor drive caps, ceil break requirement."""

from __future__ import annotations

import math

import pytest

from morocco_etruck.optimization.problem import ArcData, RoutingInstance, StationData
from morocco_etruck.optimization.resource_transitions import (
    Label,
    apply_drive,
    apply_wait,
    hos_step_limits_from_minutes,
    _hos_limits,
)


@pytest.mark.parametrize(
    "ts,exp_drive,exp_break,exp_daily",
    [
        (1, 270, 45, 540),
        (2, 135, 23, 270),  # ceil(45/2)=23 → 46 min (not round→22/44)
        (3, 90, 15, 180),
        (4, 67, 12, 135),  # floor(270/4)=67 (not round→68)
        (5, 54, 9, 108),
        (7, 38, 7, 77),  # floor(270/7)=38 (not round→39)
    ],
)
def test_hos_step_limits_floor_ceil(ts, exp_drive, exp_break, exp_daily):
    d, b, day = hos_step_limits_from_minutes(ts)
    assert (d, b, day) == (exp_drive, exp_break, exp_daily)
    assert d == int(math.floor(270.0 / ts))
    assert b == int(math.ceil(45.0 / ts))
    assert day == int(math.floor(540.0 / ts))
    # Detect unsafe historical round policy where it differed.
    if ts in (2, 4, 7):
        assert int(round(45.0 / ts)) != b or int(round(270.0 / ts)) != d


def test_ts2_break_of_22_steps_does_not_reset():
    """22×2 min = 44 min must NOT qualify; 23 steps must."""
    stations = {"S": StationData("S", power_kw=60.0, eta=1.0, price_cents_per_grid_kwh=0)}
    inst = RoutingInstance(
        name="hos_ts2",
        nodes=["O", "S", "D"],
        arcs=[
            ArcData("O", "S", dt_steps=100, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=1),
            ArcData("S", "D", dt_steps=100, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=1),
        ],
        origin="O",
        destination="D",
        deadline_steps=500,
        E_truck_cap=500,
        E_truck_min=10,
        E_truck_init=400,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations=stations,
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
        wait_max_steps=30,
        time_step_min=2,
        energy_quantum_kwh=5,
        hos_in_search=True,
        hos_rest_nodes=frozenset({"S"}),
    )
    max_d, min_b, _ = _hos_limits(inst)
    assert min_b == 23
    assert max_d == 135
    lab = Label("S", 0, 400, None, 0, None, {"type": "DRIVE"}, 0, drive_since_break_steps=100)
    w22 = apply_wait(inst, lab, 22, 1)
    assert w22.ok and w22.label is not None
    assert w22.label.drive_since_break_steps == 100  # not reset
    w23 = apply_wait(inst, lab, 23, 2)
    assert w23.ok and w23.label is not None
    assert w23.label.drive_since_break_steps == 0


def test_wait_at_ineligible_node_does_not_reset():
    stations = {"S": StationData("S", power_kw=60.0, eta=1.0, price_cents_per_grid_kwh=0)}
    inst = RoutingInstance(
        name="hos_inelig",
        nodes=["O", "X", "D"],
        arcs=[
            ArcData("O", "X", dt_steps=50, dE_truck_kwh=5, dE_trailer_kwh=0, road_cost=1),
            ArcData("X", "D", dt_steps=50, dE_truck_kwh=5, dE_trailer_kwh=0, road_cost=1),
        ],
        origin="O",
        destination="D",
        deadline_steps=200,
        E_truck_cap=200,
        E_truck_min=10,
        E_truck_init=100,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations=stations,
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
        wait_max_steps=30,
        time_step_min=5,
        energy_quantum_kwh=5,
        hos_in_search=True,
        hos_rest_nodes=frozenset({"S"}),  # X is not eligible
    )
    lab = Label("X", 0, 100, None, 0, None, {"type": "DRIVE"}, 0, drive_since_break_steps=40)
    w = apply_wait(inst, lab, 9, 1)  # 45 min at ineligible node
    assert not w.ok
    assert w.reason == "hos_wait_not_at_rest_node"
