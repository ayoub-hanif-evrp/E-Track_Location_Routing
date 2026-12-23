"""ASTRA Phase 1 representation, identity and admissibility tests."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))
sys.path.insert(0, str(ROOT / "scripts" / "astra_review"))

from morocco_etruck.energy.traction import (  # noqa: E402
    GEOMETRY_ASTRA_ATAN2_HORIZONTAL,
    GEOMETRY_LEGACY_ASIN_HORIZONTAL,
    grade_angle_rad,
    grade_angle_rad_horizontal,
    travel_distance_m,
)
from morocco_etruck.energy.vehicle import conservative_ccs_taper_factor  # noqa: E402
from morocco_etruck.optimization.multiroute_adapter import (  # noqa: E402
    clone_physics_instance_for_subset,
)
from morocco_etruck.optimization.problem import ArcData, RoutingInstance, StationData  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402
from witness_certify_declared_infra import (  # noqa: E402
    installed_ids_for_declared,
    installed_ids_for_infra,
)


def test_taper_breakpoints_and_just_above_95():
    assert conservative_ccs_taper_factor(0.60) == 1.0
    assert abs(conservative_ccs_taper_factor(0.70) - 0.85) < 1e-12
    assert abs(conservative_ccs_taper_factor(0.80) - 0.70) < 1e-12
    assert abs(conservative_ccs_taper_factor(0.95) - 0.35) < 1e-12
    assert conservative_ccs_taper_factor(0.9500001) == 0.20
    assert conservative_ccs_taper_factor(0.949999) > 0.35


def test_u2_net_soc_matches_rt23b_minutes_not_gross():
    sys.path.insert(0, str(ROOT / "scripts" / "astra_review"))
    from charge_check import piecewise_taper_minutes

    soc0 = 0.45211441616457204
    usable = 600.0
    net = (0.7132552969402804 - soc0) * usable
    minutes_net = piecewise_taper_minutes(
        nameplate_kw=350.0,
        eta=0.95,
        soc_start=soc0,
        delta_e_batt_kwh=net,
        usable_kwh=usable,
        n_steps=40,
    )
    minutes_gross = piecewise_taper_minutes(
        nameplate_kw=350.0,
        eta=0.95,
        soc_start=soc0,
        delta_e_batt_kwh=158.0,
        usable_kwh=usable,
        n_steps=40,
    )
    assert abs(minutes_net - 29.45029869515342) < 1e-9
    assert minutes_gross > minutes_net
    assert abs(net - 156.68452846542505) < 1e-9


def test_grade_horizontal_worked_example():
    dx, dz = 100.0, 10.0
    assert abs(grade_angle_rad_horizontal(dz, dx) - math.atan2(dz, dx)) < 1e-15
    assert abs(grade_angle_rad(dz, dx) - math.asin(dz / dx)) < 1e-15
    assert travel_distance_m(dx, dz, geometry_version=GEOMETRY_LEGACY_ASIN_HORIZONTAL) == dx
    assert abs(
        travel_distance_m(dx, dz, geometry_version=GEOMETRY_ASTRA_ATAN2_HORIZONTAL)
        - math.hypot(dx, dz)
    ) < 1e-12
    # Reversed geometry
    assert grade_angle_rad_horizontal(-dz, dx) == -grade_angle_rad_horizontal(dz, dx)
    # Zero elevation
    assert grade_angle_rad_horizontal(0.0, dx) == 0.0
    # Grade work identity with unit mass: m g sin(theta) ds = m g dz
    theta = grade_angle_rad_horizontal(dz, dx)
    ds = math.hypot(dx, dz)
    assert abs(math.sin(theta) * ds - dz) < 1e-12


def test_unknown_infra_rejected():
    with pytest.raises(ValueError, match="unknown infra_tag"):
        installed_ids_for_infra("I9")
    assert installed_ids_for_infra("I0") == set()
    assert installed_ids_for_declared(["y_settat_ca", "y_assilah_tr"]) == {
        "y_settat_ca",
        "y_assilah_tr",
    }
    with pytest.raises(ValueError, match="unknown installation ids"):
        installed_ids_for_declared(["y_not_a_site"])


def _hos_template() -> RoutingInstance:
    st = StationData("S", power_kw=60, eta=1.0, price_cents_per_grid_kwh=2, compatible=True)
    inst = RoutingInstance(
        name="toy",
        nodes=["O", "S", "D"],
        arcs=[
            ArcData("O", "S", 1, 10, 0, road_cost=5, arc_id="os"),
            ArcData("S", "D", 1, 10, 0, road_cost=5, arc_id="sd"),
        ],
        origin="O",
        destination="D",
        deadline_steps=40,
        E_truck_cap=100,
        E_truck_min=10,
        E_truck_init=50,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations={"S": st},
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
        wait_max_steps=6,
        energy_quantum_kwh=10,
        hos_in_search=True,
        hos_max_continuous_driving_steps=9,
        hos_min_break_steps=2,
        hos_max_daily_driving_steps=18,
        hos_rest_nodes=frozenset({"S"}),
    )
    return inst


def test_clone_copies_hos_fields():
    tmpl = _hos_template()
    cloned = clone_physics_instance_for_subset(tmpl, active_stations={"S"})
    assert cloned.hos_in_search is True
    assert cloned.hos_max_continuous_driving_steps == 9
    assert cloned.hos_min_break_steps == 2
    assert cloned.hos_max_daily_driving_steps == 18
    assert cloned.hos_rest_nodes == frozenset({"S"})


def test_shortened_charge_steps_fail_replay():
    tmpl = _hos_template()
    tmpl.hos_in_search = False
    tmpl.active_stations = {"S"}
    tmpl.apply_charge_taper = False
    actions = [
        {"type": "DRIVE", "u": "O", "v": "S", "arc_id": "os", "road_cost": 5, "dt_steps": 1},
        {"type": "CHARGE", "node": "S", "delta_e_kwh": 10, "steps": 1},
        {"type": "DRIVE", "u": "S", "v": "D", "arc_id": "sd", "road_cost": 5, "dt_steps": 1},
    ]
    # First discover the derived duration, then shorten it.
    probe = [
        {"type": "DRIVE", "u": "O", "v": "S", "arc_id": "os", "road_cost": 5, "dt_steps": 1},
        {"type": "CHARGE", "node": "S", "delta_e_kwh": 10},
        {"type": "DRIVE", "u": "S", "v": "D", "arc_id": "sd", "road_cost": 5, "dt_steps": 1},
    ]
    ok = replay_solution(tmpl, probe)
    assert ok.ok
    # Reconstruct stored steps from a successful unstored replay by solving duration.
    from morocco_etruck.optimization.resource_transitions import apply_drive, apply_charge, Label

    # Use instance charge_duration_steps from start-of-charge energy after first drive.
    # Drive O->S consumes 10, so E=40. Charge +10.
    steps = tmpl.charge_duration_steps(tmpl.stations["S"], 10, soc_start=0.4, apply_taper=False)
    good = [
        {"type": "DRIVE", "u": "O", "v": "S", "arc_id": "os", "road_cost": 5, "dt_steps": 1},
        {"type": "CHARGE", "node": "S", "delta_e_kwh": 10, "steps": steps},
        {"type": "DRIVE", "u": "S", "v": "D", "arc_id": "sd", "road_cost": 5, "dt_steps": 1},
    ]
    assert replay_solution(tmpl, good).ok
    bad = [dict(a) for a in good]
    bad[1] = dict(bad[1])
    bad[1]["steps"] = max(0, steps - 1)
    rep = replay_solution(tmpl, bad)
    assert not rep.ok
    assert rep.reason and "charge_steps_mismatch" in rep.reason
