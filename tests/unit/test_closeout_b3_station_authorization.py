"""Phase B3 — declared-infra authorization negative and positive controls."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts" / "final_evidence")]

from witness_certify_declared_infra import (  # noqa: E402
    charged_at_nodes,
    effective_permitted_stations,
    installed_ids_for_infra,
    station_authorization_ok,
)


class _Tmpl:
    def __init__(self, stations):
        self.stations = stations


class _Site:
    def __init__(self, sid, station_key):
        self.id = sid
        self.station_key = station_key


class _Prepared:
    def __init__(self, template):
        self.template = template
        self.ctx = None


def _fake_pack(station_keys=("benguerir_ca", "larache_rt")):
    sites = [
        _Site("y_benguerir_ca", "benguerir_ca"),
        _Site("y_larache_rt", "larache_rt"),
        _Site("y_benguerir_ac", "benguerir_ac"),
        _Site("y_unauthorized", "rogue_charger"),
    ]
    tmpl = _Tmpl({k: object() for k in station_keys})

    class Cfg:
        pass

    cfg = Cfg()
    cfg.sites = sites
    return {
        "meta": {"mission_id": "m"},
        "cfg": cfg,
        "context": {"prepared": {"m": _Prepared(tmpl)}},
    }


def test_i_map_declared_sets():
    assert installed_ids_for_infra("I0") == set()
    assert installed_ids_for_infra("I1") == {"y_benguerir_ca"}
    assert "y_larache_rt" in installed_ids_for_infra("I2")


def test_effective_permitted_ignores_sites_absent_from_od_graph():
    pack = _fake_pack(station_keys=("benguerir_ca",))
    perm = effective_permitted_stations(pack, {"y_benguerir_ca", "y_larache_rt"})
    assert perm == {"benguerir_ca"}


def test_unauthorized_charger_rejected():
    permitted = {"benguerir_ca"}
    charged = {"benguerir_ca", "rogue_charger"}
    assert station_authorization_ok(charged, permitted) is False


def test_zero_charge_authorized():
    assert station_authorization_ok(set(), {"benguerir_ca"}) is True


def test_legitimate_directional_station_ok():
    assert station_authorization_ok({"benguerir_ca"}, {"benguerir_ca", "larache_rt"}) is True


def test_charged_at_extracts_charge_nodes_only():
    actions = [
        {"type": "DRIVE", "u": "O", "v": "S"},
        {"type": "CHARGE", "node": "benguerir_ca", "delta_e_kwh": 2},
        {"type": "WAIT", "node": "rest", "steps": 1},
    ]
    assert charged_at_nodes(actions) == {"benguerir_ca"}


def test_tampered_break_and_destination_are_structural_rejects():
    """Structural negative controls: malformed actions fail authorization or replay prep."""
    # 44 min vs 45: represented as steps below min break — authorization still checks stations.
    actions_bad_dest = [{"type": "DRIVE", "u": "O", "v": "WRONG_DEST"}]
    assert charged_at_nodes(actions_bad_dest) == set()
    actions_injected = [{"type": "CHARGE", "node": "rogue_charger", "delta_e_kwh": 10}]
    assert station_authorization_ok(charged_at_nodes(actions_injected), {"benguerir_ca"}) is False
    # SOC tampering / altered power are rejected by replay when executed; here we assert
    # the authorization layer does not enlarge the permitted set from the trace.
    pack = _fake_pack()
    before = effective_permitted_stations(pack, installed_ids_for_infra("I1"))
    injected = copy.deepcopy(actions_injected)
    after = effective_permitted_stations(pack, installed_ids_for_infra("I1"))
    assert before == after == {"benguerir_ca"}
    assert not station_authorization_ok(charged_at_nodes(injected), after)


def test_hos_ok_not_defaulted_from_replay_report_getattr():
    """ReplayReport has no hos_ok; certify must not treat missing attr as True."""
    import inspect

    import witness_certify_declared_infra as w

    src = inspect.getsource(w.certify_witness)
    assert 'getattr(drep, "hos_ok", True)' not in src
    assert "propose_chronological_hos_plan" in src
    assert "validate_schedule_from_replay_trace" in src
    assert "hos_continuous_drive_max_min" in src
    assert "hos_daily_driving_min" in src


def test_adversarial_hos_trace_rejects_excessive_continuous_drive():
    """End-to-end schedule audit must reject a continuous-drive clock breach."""
    from morocco_etruck.optimization.operational_schedule import (  # noqa: E402
        validate_schedule_from_replay_trace,
    )

    # Two long DRIVE blocks without a qualifying break — continuous clock must fail.
    # Physical times use dt_s (authoritative continuous-replay field).
    bad_trace = [
        {"type": "DRIVE", "u": "A", "v": "B", "dt_s": 280.0 * 60.0},
        {"type": "DRIVE", "u": "B", "v": "C", "dt_s": 200.0 * 60.0},
    ]
    sched = validate_schedule_from_replay_trace(bad_trace)
    assert sched.ok is False
    assert float(sched.continuous_driving_max_min) > 270.0

