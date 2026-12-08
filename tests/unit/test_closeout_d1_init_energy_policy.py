"""Phase D1 — init_energy_policy (legacy_round vs conservative_floor_q)."""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.battery_bounds import (  # noqa: E402
    INIT_ENERGY_POLICY_CONSERVATIVE_FLOOR_Q,
    INIT_ENERGY_POLICY_LEGACY_ROUND,
    ceil_q,
    declared_init_kwh_from_soc,
    derive_discrete_energy_bounds,
    floor_q,
)
from morocco_etruck.energy.vehicle import load_vehicle  # noqa: E402
from tests.unit._multiroute_graph import requires_graph, skip_without_multiroute_graph  # noqa: E402

VOLVO475 = ROOT / "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml"


def test_declared_init_q_grid_and_fractional_soc():
    # q=1/2/5, fractional SOC
    assert declared_init_kwh_from_soc(0.5, 475.0, quantum_kwh=1, policy="legacy_round") == 238
    assert declared_init_kwh_from_soc(0.5, 475.0, quantum_kwh=1, policy="conservative_floor_q") == 237
    assert declared_init_kwh_from_soc(0.5, 475.0, quantum_kwh=2, policy="legacy_round") == 238
    assert declared_init_kwh_from_soc(0.5, 475.0, quantum_kwh=2, policy="conservative_floor_q") == 236
    assert declared_init_kwh_from_soc(0.5, 475.0, quantum_kwh=5, policy="conservative_floor_q") == 235
    assert declared_init_kwh_from_soc(0.333, 600.0, quantum_kwh=2, policy="conservative_floor_q") == 198
    assert declared_init_kwh_from_soc(0.333, 600.0, quantum_kwh=2, policy="legacy_round") == 200


def test_cap_reserve_noninteger_battery_boundary():
    v = load_vehicle(VOLVO475)
    emin, einit, ecap, notes = derive_discrete_energy_bounds(
        v, energy_quantum_kwh=2, E_truck_init_kwh=236.0
    )
    assert ecap == 474  # floor_q(475)
    assert emin == 48  # ceil_q(47.5)
    assert einit == 236
    assert "capacity_quantize" in notes

    # Non-integer usable pack
    v2 = dataclasses.replace(v, usable_kwh=477.5)
    emin2, einit2, ecap2, _ = derive_discrete_energy_bounds(
        v2, energy_quantum_kwh=2, soc_init=0.5
    )
    assert ecap2 == floor_q(477.5, 2) == 476
    assert emin2 == ceil_q(0.1 * 477.5, 2) == 48
    assert einit2 == floor_q(0.5 * 477.5, 2) == 238

    # Boundary: init exactly on quantum remains unchanged under floor
    assert floor_q(380.0, 2) == 380
    assert (
        declared_init_kwh_from_soc(0.8, 475.0, quantum_kwh=2, policy="conservative_floor_q")
        == 380
    )

    # Boundary: init just above reserve after floor is accepted
    declared = declared_init_kwh_from_soc(
        0.105, 475.0, quantum_kwh=2, policy="conservative_floor_q"
    )
    assert declared == 48  # floor_q(49.875)=48 == E_min
    emin_b, einit_b, _, _ = derive_discrete_energy_bounds(
        v, energy_quantum_kwh=2, E_truck_init_kwh=float(declared)
    )
    assert einit_b == emin_b == 48


def test_unknown_policy_rejected():
    with pytest.raises(ValueError, match="Unknown init_energy_policy"):
        declared_init_kwh_from_soc(0.5, 475.0, policy="optimistic_ceil")


def test_default_policy_is_legacy_round():
    assert INIT_ENERGY_POLICY_LEGACY_ROUND == "legacy_round"
    assert INIT_ENERGY_POLICY_CONSERVATIVE_FLOOR_Q == "conservative_floor_q"
    assert declared_init_kwh_from_soc(0.5, 475.0) == 238


@requires_graph
@skip_without_multiroute_graph
def test_prepare_mission_conservative_floor_volvo_50():
    from protocol_prepare import prepare_mission

    pack = prepare_mission(
        vehicle_key="volvo_475",
        od_id="casa_marrakech",
        payload=5300.0,
        soc=0.5,
        q=2,
        time_step_min=2,
        init_energy_policy="conservative_floor_q",
    )
    assert int(pack["meta"]["E_truck_init_kwh"]) == 236
    mid = pack["meta"]["mission_id"]
    assert int(pack["context"]["prepared"][mid].template.E_truck_init) == 236
    assert pack["meta"]["init_energy_policy"] == "conservative_floor_q"
    assert int(pack["meta"]["E_truck_cap_kwh"]) == 474
    assert int(pack["meta"]["E_truck_min_kwh"]) == 48


@requires_graph
@skip_without_multiroute_graph
def test_prepare_mission_legacy_default_volvo_50_is_238():
    from protocol_prepare import prepare_mission

    pack = prepare_mission(
        vehicle_key="volvo_475",
        od_id="casa_marrakech",
        payload=5300.0,
        soc=0.5,
        q=2,
        time_step_min=2,
    )
    assert pack["meta"]["init_energy_policy"] == "legacy_round"
    assert int(pack["meta"]["E_truck_init_kwh"]) == 238
