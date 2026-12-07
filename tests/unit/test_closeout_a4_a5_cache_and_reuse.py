"""Phase A4/A5 — stale cache invalidation and unsafe resume rejection."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.optimization.drive_table_cache import (  # noqa: E402
    build_drive_table_fingerprint,
    fingerprint_payload,
    load_cached_table,
    save_cached_table,
)
from evidence_reuse import (  # noqa: E402
    REUSE_SCHEMA_VERSION,
    attach_reuse_metadata,
    can_reuse_record,
    decide_resume,
)
from historical_runner_policy import (  # noqa: E402
    CLASS_HISTORICAL_CASE_ID,
    admit_authoritative_row,
    declare_runner,
    guard_authoritative_write,
)


def _base_fp_kwargs(tmp_path: Path, **overrides):
    veh = tmp_path / "veh.yaml"
    fridge = tmp_path / "fridge.yaml"
    veh.write_text("mass_kg: 10000\nCdA: 5.0\n", encoding="utf-8")
    fridge.write_text("UA: 100\n", encoding="utf-8")
    base = {
        "vehicle_yaml": veh,
        "fridge_yaml": fridge,
        "weather_points": {"T": 20.0, "RH": 50.0},
        "vehicle_params_digest": fingerprint_payload({"mass_kg": 10000, "CdA": 5.0}),
        "fridge_params_digest": fingerprint_payload({"UA": 100}),
        "terrain_mode": "dem",
        "terrain_source": "test",
        "terrain_hash": fingerprint_payload({"z": [0.0, 1.0, 2.0]}),
        "macro_u": "O",
        "macro_v": "D",
        "edge_pairs": [("n1", "n2")],
        "length_m": 1000.0,
        "gcm_kg": 25000.0,
        "refrigeration_on": True,
        "power_source": "tractor",
        "energy_quantum_kwh": 2,
        "time_step_min": 2,
        "E_truck_min": 20,
        "E_truck_cap": 200,
        "E_trailer_min": None,
        "E_trailer_cap": None,
        "speed_schedule": [80 / 3.6],
        "speed_policy": {"cruise_cap_kmh": 80},
    }
    base.update(overrides)
    return base


def test_stale_terrain_weather_vehicle_solver_invalidate_drive_cache(tmp_path):
    base = _base_fp_kwargs(tmp_path)
    fp0 = build_drive_table_fingerprint(**base)

    terrain = dict(base)
    terrain["terrain_hash"] = fingerprint_payload({"z": [0.0, 1.0, 2.1]})  # one-byte semantic
    assert build_drive_table_fingerprint(**terrain) != fp0

    weather = dict(base)
    weather["weather_points"] = {"T": 21.0, "RH": 50.0}
    assert build_drive_table_fingerprint(**weather) != fp0

    vehicle = dict(base)
    vehicle["vehicle_params_digest"] = fingerprint_payload({"mass_kg": 10000, "CdA": 5.1})
    assert build_drive_table_fingerprint(**vehicle) != fp0

    solver_grid = dict(base)
    solver_grid["energy_quantum_kwh"] = 1
    assert build_drive_table_fingerprint(**solver_grid) != fp0

    graph_mask = dict(base)
    graph_mask["edge_pairs"] = [("n1", "n3")]
    assert build_drive_table_fingerprint(**graph_mask) != fp0

    # Cached payload under fp0 must miss when queried with any stale fingerprint.
    from morocco_etruck.optimization.problem import DriveTableEntry

    cache_path = tmp_path / "drive_cache.json"
    save_cached_table(
        cache_path,
        fp0,
        {(100, None): DriveTableEntry(True, 1, 90, None, None)},
    )
    assert load_cached_table(cache_path, fp0) is not None
    assert load_cached_table(cache_path, build_drive_table_fingerprint(**terrain)) is None
    assert load_cached_table(cache_path, build_drive_table_fingerprint(**weather)) is None
    assert load_cached_table(cache_path, build_drive_table_fingerprint(**vehicle)) is None
    assert load_cached_table(cache_path, build_drive_table_fingerprint(**solver_grid)) is None
    assert load_cached_table(cache_path, build_drive_table_fingerprint(**graph_mask)) is None


def test_same_case_id_changed_identity_rejects_resume():
    historical = {
        "case_id": "vk|od|0.8|I2",
        "reuse_schema_version": REUSE_SCHEMA_VERSION,
        "run_identity_sha256": "aaa",
        "status": "OPTIMAL",
        "cert_pass": True,
    }
    assert decide_resume(historical, required_run_identity_sha256="bbb") == "rerun"
    decision = can_reuse_record(historical, required_run_identity_sha256="bbb")
    assert decision.ok is False
    assert decision.reason == "run_identity_mismatch"


def test_case_id_only_historical_row_is_quarantined_not_admitted():
    bare = {"case_id": "vk|od|0.8|I2", "status": "OPTIMAL", "objective": 123.0}
    assert decide_resume(bare, required_run_identity_sha256="abc") == (
        "quarantine_incomplete_provenance"
    )
    assert admit_authoritative_row(bare) is False
    stamped = attach_reuse_metadata(
        dict(bare),
        run_identity={
            "identity_schema_version": "closeout-a3-v1",
            "run_identity_sha256": "abc",
            "physical_preparation": {"identity_sha256": "p"},
            "infrastructure_optimization": {"identity_sha256": "i"},
        },
    )
    stamped["authoritative_admission"] = True
    stamped["provenance_status"] = "resolved"
    assert admit_authoritative_row(stamped) is True
    assert decide_resume(stamped, required_run_identity_sha256="abc") == "reuse"


def test_limit_reached_never_certifies_infeasibility():
    rec = {
        "reuse_schema_version": REUSE_SCHEMA_VERSION,
        "run_identity_sha256": "abc",
        "solver_status": "LIMIT_REACHED",
    }
    d = can_reuse_record(
        rec,
        required_run_identity_sha256="abc",
        current_attempt_budget={"max_seconds": 600},
    )
    assert d.ok is False
    assert "non_certificate" in d.reason or "unresolved" in d.reason


def test_historical_runner_cannot_write_authoritative_tables(tmp_path):
    declare_runner("run_referee_p0_direction_blind.py", classification=CLASS_HISTORICAL_CASE_ID)
    target = ROOT / "results/final_evidence/tables/results/R-T_fake_blocked.csv"
    with pytest.raises(RuntimeError, match="HISTORICAL_RUNNER_BLOCKED"):
        guard_authoritative_write(target)


def test_unordered_inputs_stable_ordered_geometry_diverges():
    a = fingerprint_payload({"stations": sorted(["b", "a"]), "edges": [["1", "2"], ["2", "3"]]})
    b = fingerprint_payload({"stations": sorted(["a", "b"]), "edges": [["1", "2"], ["2", "3"]]})
    assert a == b
    c = fingerprint_payload({"stations": sorted(["a", "b"]), "edges": [["2", "3"], ["1", "2"]]})
    assert a != c


def test_tampered_trace_changes_run_identity():
    prep = "prepdigest"
    t1 = hashlib.sha256(b"trace-a").hexdigest()
    t2 = hashlib.sha256(b"trace-b").hexdigest()
    id1 = hashlib.sha256(f"{prep}|{t1}|I2".encode()).hexdigest()
    id2 = hashlib.sha256(f"{prep}|{t2}|I2".encode()).hexdigest()
    assert id1 != id2
    rec = {
        "reuse_schema_version": REUSE_SCHEMA_VERSION,
        "run_identity_sha256": id1,
        "cert_pass": True,
        "status": "OPTIMAL",
    }
    assert decide_resume(rec, required_run_identity_sha256=id2) == "rerun"
