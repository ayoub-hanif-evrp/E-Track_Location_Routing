"""Phase A5 — adversarial tests for resolved-input provenance and safe reuse."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from evidence_reuse import (  # noqa: E402
    REUSE_SCHEMA_VERSION,
    attach_reuse_metadata,
    can_reuse_record,
)
from resolved_input_provenance import (  # noqa: E402
    ProvenanceError,
    build_full_run_identity,
    build_infrastructure_identity,
    build_physical_preparation_identity,
    digest_obj,
    graph_member_provenance,
    synthetic_terrain_provenance,
    terrain_directory_provenance,
    weather_fixture_provenance,
)
from tests.unit._multiroute_graph import require_multiroute_graph


def _tmp_profile(dirpath: Path, name: str, payload: dict) -> Path:
    dirpath.mkdir(parents=True, exist_ok=True)
    p = dirpath / name
    p.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return p


def test_canonical_unordered_maps_same_fingerprint():
    # Unordered maps must serialize identically after canonical sorting.
    i1 = build_infrastructure_identity(
        declared_station_ids=["y_b", "y_a"],
        effective_station_powers_kw={"y_b": 1.0, "y_a": 2.0},
        hos_rest_nodes=["y_b", "y_a"],
    )
    i2 = build_infrastructure_identity(
        declared_station_ids=["y_a", "y_b"],
        effective_station_powers_kw={"y_a": 2.0, "y_b": 1.0},
        hos_rest_nodes=["y_a", "y_b"],
    )
    assert i1["identity_sha256"] == i2["identity_sha256"]


def test_terrain_file_byte_change_is_detected(tmp_path: Path):
    d = tmp_path / "elev"
    _tmp_profile(d, "arc_a.json", {"elevations_m": [1.0, 2.0]})
    before = terrain_directory_provenance(d, profile_version="test", require_profiles=True)
    _tmp_profile(d, "arc_a.json", {"elevations_m": [1.0, 2.1]})
    after = terrain_directory_provenance(d, profile_version="test", require_profiles=True)
    assert before["content_digest_sha256"] != after["content_digest_sha256"]


def test_one_byte_terrain_change_changes_digest(tmp_path: Path):
    d = tmp_path / "elev"
    _tmp_profile(d, "arc_x.json", {"elevations_m": [100.0, 110.0]})
    before = terrain_directory_provenance(d, profile_version="t", require_profiles=True)
    p = d / "arc_x.json"
    p.write_bytes(p.read_bytes() + b" ")
    after = terrain_directory_provenance(d, profile_version="t", require_profiles=True)
    assert before["content_digest_sha256"] != after["content_digest_sha256"]


def test_missing_weather_fixtures_fail_closed(tmp_path: Path):
    with pytest.raises(ProvenanceError, match="historical weather"):
        weather_fixture_provenance(
            [tmp_path / "missing.json"],
            weather_id="cool",
            weather_date="2020-01-15",
            weather_points=["casablanca"],
            weather_assumed=False,
            mode="pilot",
            require_real=True,
        )


def test_synthetic_weather_allowed_without_files():
    w = weather_fixture_provenance(
        [],
        weather_id="flat",
        weather_date="synthetic",
        weather_points=[],
        weather_assumed=True,
        mode="pilot",
        require_real=False,
    )
    assert w["kind"] == "synthetic_assumed"
    assert w["content_digest_sha256"]


def test_missing_dem_directory_fail_closed(tmp_path: Path):
    with pytest.raises(ProvenanceError, match="elevation directory missing"):
        terrain_directory_provenance(tmp_path / "nope", profile_version="glo30_ma30")


def test_empty_dem_directory_fail_closed(tmp_path: Path):
    d = tmp_path / "empty"
    d.mkdir()
    with pytest.raises(ProvenanceError, match="no arc_"):
        terrain_directory_provenance(d, profile_version="glo30_ma30", require_profiles=True)


def test_reordered_route_geometry_changes_digest():
    a = digest_obj({"path_nodes": [1, 2, 3]})
    b = digest_obj({"path_nodes": [3, 2, 1]})
    assert a != b


def test_reordered_station_set_same_digest():
    i1 = build_infrastructure_identity(
        declared_station_ids=["b", "a"],
        effective_station_powers_kw={"b": 300.0, "a": 150.0},
        hos_rest_nodes=["a", "b"],
    )
    i2 = build_infrastructure_identity(
        declared_station_ids=["a", "b"],
        effective_station_powers_kw={"a": 150.0, "b": 300.0},
        hos_rest_nodes=["b", "a"],
    )
    assert i1["identity_sha256"] == i2["identity_sha256"]


def test_reuse_rejects_case_id_only_and_limit_status():
    physical = build_physical_preparation_identity(
        graph={"inventory_sha256": "g"},
        terrain=synthetic_terrain_provenance(profile_version="stored", reason="unit"),
        weather=weather_fixture_provenance(
            [],
            weather_id="flat",
            weather_date="synthetic",
            weather_points=[],
            weather_assumed=True,
            mode="pilot",
            require_real=False,
        ),
        vehicle_yaml_sha256="v",
        fridge_yaml_sha256="f",
        effective_vehicle_digest="ev",
        effective_fridge_digest="ef",
        speed_policy_digest="sp",
        energy={"E_truck_init_kwh": 100},
        hos={"deadline_steps": 1},
        grids={"q": 2},
        route_mask_hash="m",
        od_id="casa_rabat",
        treatment_labels={"vehicle_key": "eactros_600"},
    )
    infra = build_infrastructure_identity(
        declared_station_ids=[],
        effective_station_powers_kw={},
        hos_rest_nodes=[],
    )
    run_id = build_full_run_identity(physical=physical, infrastructure=infra)
    row = attach_reuse_metadata(
        {"case_id": "x", "solver_status": "LIMIT_REACHED", "verified_feasible_witness": False},
        run_identity=run_id,
    )
    assert row["reuse_schema_version"] == REUSE_SCHEMA_VERSION
    decision = can_reuse_record(
        row,
        required_run_identity_sha256=run_id["run_identity_sha256"],
        required_certificate_types=("verified_feasible_witness",),
    )
    assert decision.ok is False
    assert "certificate" in decision.reason or "non_certificate" in decision.reason or "missing" in decision.reason

    # Same case_id but different identity must be rejected.
    other = dict(row)
    other["run_identity_sha256"] = "deadbeef"
    d2 = can_reuse_record(
        other,
        required_run_identity_sha256=run_id["run_identity_sha256"],
    )
    assert d2.ok is False
    assert d2.reason == "run_identity_mismatch"


@pytest.mark.requires_graph
def test_graph_member_provenance_and_prepare_nonnull_digests():
    require_multiroute_graph()
    graph = graph_member_provenance(require_present=True)
    assert "road_nodes.csv" in graph["members"]
    assert graph["members"]["road_nodes.csv"]["data_rows"] == 391653
    assert graph["members"]["road_edges.csv"]["data_rows"] == 397255

    from protocol_prepare import prepare_mission

    out = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_rabat",
        payload=5300.0,
        soc=0.8,
        weather_id="cool",
        refrigeration_on=False,
        terrain_profile_version="stored",
    )
    meta = out["meta"]
    assert meta["terrain_hash"]
    assert meta["terrain_hash"] != "None"
    assert meta["weather_fixture_sha256"], "historical cool weather must resolve fixture digests"
    assert meta["resolved_run_identity_sha256"]
    # Positive control: changing CdA changes the preparation fingerprint.
    raised = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_rabat",
        payload=5300.0,
        soc=0.8,
        weather_id="cool",
        refrigeration_on=False,
        terrain_profile_version="stored",
        cda_override=9.9,
    )
    assert (
        raised["meta"]["preparation_fingerprint_sha256"]
        != meta["preparation_fingerprint_sha256"]
    )
    assert raised["meta"]["resolved_run_identity_sha256"] != meta["resolved_run_identity_sha256"]
