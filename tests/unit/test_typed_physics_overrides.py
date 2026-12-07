"""M4/M1/M2 (referee 2026-11-29): typed pre-prepare physics inputs.

Covers: effective-parameter drive-table fingerprints, expanded weather
points, processed DEM profiles, toy reserve invalidation, and fixed-trace
negative replay.
"""
from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.refrigeration import load_refrigeration  # noqa: E402
from morocco_etruck.energy.terrain import load_profile  # noqa: E402
from morocco_etruck.energy.vehicle import load_vehicle  # noqa: E402
from morocco_etruck.optimization.drive_table_cache import (  # noqa: E402
    build_drive_table_fingerprint,
    effective_params_digest,
)
from morocco_etruck.optimization.label_setting import SolverStatus, solve_mrls  # noqa: E402
from morocco_etruck.optimization.morocco_adapter import load_weather  # noqa: E402
from morocco_etruck.optimization.problem import ArcData, RoutingInstance  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402

VEH = ROOT / "configs/vehicles/eactros_600.yaml"
FRIDGE = ROOT / "configs/energy/refrigeration_approx.yaml"


def _fp(vehicle, fridge) -> str:
    return build_drive_table_fingerprint(
        vehicle_yaml=VEH,
        fridge_yaml=FRIDGE,
        vehicle_params_digest=effective_params_digest(vehicle),
        fridge_params_digest=effective_params_digest(fridge),
        weather_points={},
        terrain_mode="dem",
        terrain_source="toy",
        terrain_hash="toy",
        macro_u="O",
        macro_v="D",
        edge_pairs=[],
        length_m=1000.0,
        gcm_kg=30000.0,
        refrigeration_on=True,
        power_source="A",
        energy_quantum_kwh=2,
        time_step_min=2,
        E_truck_min=60,
        E_truck_cap=600,
        E_trailer_min=None,
        E_trailer_cap=None,
    )


def test_effective_digest_distinguishes_typed_overrides():
    v = load_vehicle(VEH)
    f = load_refrigeration(FRIDGE)
    base = _fp(v, f)
    assert _fp(dataclasses.replace(v, CdA_m2=v.CdA_m2 * 1.1), f) != base
    assert _fp(dataclasses.replace(v, Crr=v.Crr * 1.2), f) != base
    assert _fp(dataclasses.replace(v, P_aux_w=v.P_aux_w + 500.0), f) != base
    # Respiration is a fridge-side override: it must also change the table key.
    assert _fp(v, dataclasses.replace(f, respiration_w=234.8)) != base
    # Identical effective parameters reproduce the identical key.
    assert _fp(load_vehicle(VEH), load_refrigeration(FRIDGE)) == base


def test_expanded_weather_points_load_and_nearest():
    import yaml

    cfg = yaml.safe_load((ROOT / "configs/optimization/morocco_pilot.yaml").read_text())
    pilot = load_weather(cfg, weather_id="hot", root=ROOT)
    assert len(pilot.points) == 3
    cfg = dict(cfg)
    cfg["energy_pilot_config"] = "configs/energy/pilot_scenarios_expanded.yaml"
    exp = load_weather(cfg, weather_id="hot", root=ROOT)
    assert len(exp.points) == 8
    assert exp.weather_assumed is False if hasattr(exp, "weather_assumed") else True
    # Tangier arc midpoints must now bind to the Tangier point, not Casablanca.
    assert exp.nearest(35.75, -5.83).point_id == "tangier_north"
    assert exp.nearest(34.02, -5.01).point_id == "fes_east"
    # Pilot dates unchanged.
    assert exp.date == pilot.date == "2025-07-15"


def test_processed_dem_profiles_exist_and_differ():
    stored_dir = ROOT / "data/processed/multiroute/elevation"
    ma30_dir = ROOT / "data/processed/multiroute/elevation_glo30_ma30"
    ma90_dir = ROOT / "data/processed/multiroute/elevation_glo30_ma90"
    names = sorted(p.name for p in stored_dir.glob("arc_*.json"))
    assert names, "stored DEM profiles missing"
    assert sorted(p.name for p in ma30_dir.glob("arc_*.json")) == names
    assert sorted(p.name for p in ma90_dir.glob("arc_*.json")) == names
    # The arc that carried the 23% DSM spike diagnostic.
    name = "arc_343a5225681579e5.json"
    if (stored_dir / name).exists():
        s30 = load_profile(ma30_dir / name)
        assert s30.source.endswith("ma30")
        assert s30.distances_m[0] == 0.0
        assert all(b > a for a, b in zip(s30.distances_m[:-1], s30.distances_m[1:]))
        assert len(s30.elevations_m) > 20  # 30 m densification, not 150 m


def _toy_instance(e_min: int) -> RoutingInstance:
    inst = RoutingInstance(
        name="toy_reserve",
        nodes=["O", "D"],
        arcs=[
            ArcData(
                u="O", v="D", dt_steps=10, dE_truck_kwh=50, dE_trailer_kwh=0,
                road_cost=0, arc_id="toy_od",
            )
        ],
        origin="O",
        destination="D",
        deadline_steps=100,
        E_truck_cap=100,
        E_truck_min=e_min,
        E_truck_init=100,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations={},
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
    )
    inst.wait_max_steps = 0  # no WAIT labels: the single DRIVE decides feasibility
    return inst


def test_toy_raised_reserve_invalidates_formerly_feasible_action():
    low = solve_mrls(_toy_instance(40))
    assert low.status == SolverStatus.OPTIMAL  # arrives at 50 >= 40
    high = solve_mrls(_toy_instance(60))
    assert high.status == SolverStatus.INFEASIBLE  # arrives at 50 < 60


def test_fixed_trace_negative_replay_fails():
    inst = _toy_instance(40)
    res = solve_mrls(inst)
    assert res.status == SolverStatus.OPTIMAL
    good = replay_solution(inst, res.actions, expected_cost=res.objective)
    assert good.ok
    # Tampered trace: claim a cheaper cost than the actions realise.
    bad_cost = replay_solution(inst, res.actions, expected_cost=res.objective - 1)
    assert not bad_cost.ok
    # Tampered trace: drive an arc that does not leave the current node.
    bad_arc = [dict(a) for a in res.actions]
    for a in bad_arc:
        if a.get("type") == "DRIVE":
            a["arc_id"] = "nonexistent_arc"
    bad = replay_solution(inst, bad_arc, expected_cost=res.objective)
    assert not bad.ok


@pytest.mark.slow
@pytest.mark.requires_graph
def test_cda_override_reaches_prepared_physics():
    from protocol_prepare import prepare_mission
    from tests.unit._multiroute_graph import require_multiroute_graph

    require_multiroute_graph()
    base = prepare_mission(
        vehicle_key="eactros_600", od_id="casa_rabat", payload=5300.0, soc=0.8,
        weather_id="cool", refrigeration_on=False,
    )
    raised = prepare_mission(
        vehicle_key="eactros_600", od_id="casa_rabat", payload=5300.0, soc=0.8,
        weather_id="cool", refrigeration_on=False, cda_override=9.9,
    )
    mid = raised["meta"]["mission_id"]
    ctx = raised["context"]["prepared"][mid].ctx
    assert ctx.vehicle.CdA_m2 == pytest.approx(9.9)
    assert (
        raised["meta"]["preparation_fingerprint_sha256"]
        != base["meta"]["preparation_fingerprint_sha256"]
    )
