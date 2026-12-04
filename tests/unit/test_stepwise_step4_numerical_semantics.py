"""Step 4: status/unit/fingerprint/cache adversarial tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.optimization.numerical_semantics import (  # noqa: E402
    CERT_UNRESOLVED_LIMIT,
    canonicalize_certification,
    diagnose_initial_energy,
    energy_fields,
    energy_served_mask,
    reserve_margins,
)
from protocol_prepare import (  # noqa: E402
    build_preparation_content_identity,
    prepare_mission,
    protocol_fingerprint,
)


def test_reserve_margin_units_example():
    m = reserve_margins(min_soc=0.118226345997, reserve_frac=0.10, usable_kwh=600.0)
    assert abs(m["reserve_margin_fraction"] - 0.018226345997) < 1e-12
    assert abs(m["reserve_margin_pp"] - 1.8226345997) < 1e-9
    assert abs(m["reserve_margin_kwh"] - 10.9358075982) < 1e-9


def test_energy_skipped_not_infeasible():
    skipped = energy_fields(evaluated=False)
    assert skipped["energy_evaluated"] is False
    assert skipped["energy_status"] == "SKIPPED"
    assert skipped["energy_feasible"] is None
    assert not energy_served_mask(skipped)
    # Legacy false-when-skipped must not count as energy-served.
    assert not energy_served_mask(
        {"energy_status": "SKIPPED", "energy_feasible": False, "energy_evaluated": False}
    )
    assert not energy_served_mask(
        {"energy_status": "SKIPPED", "energy_feasible": False}  # legacy without flag
    )
    evaluated = energy_fields(evaluated=True, feasible=True)
    evaluated["energy_status"] = "OPTIMAL"
    assert energy_served_mask(evaluated)


def test_certification_aliases():
    assert canonicalize_certification("limit_unresolved") == CERT_UNRESOLVED_LIMIT
    assert canonicalize_certification("unresolved_limit") == CERT_UNRESOLVED_LIMIT


def test_volvo_init_rounding_diagnosis():
    d = diagnose_initial_energy(
        soc_frac=0.5, usable_kwh=475.0, quantum_kwh=2, effective_init_kwh=238
    )
    assert d["nominal_init_kwh"] == 237.5
    assert d["optimistic_round_init_kwh"] == 238
    assert d["corrected_floor_q_init_kwh"] == 236
    assert d["undeclared_init_kwh_vs_floor_q"] == 2.0
    assert d["protocol_change_requires_step8"] is True


def test_migrated_rt34_units_if_present():
    p = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step4/R-T34_reserve_sensitivity_corrected.csv"
    if not p.exists():
        pytest.skip("migration artifact not yet written")
    df = pd.read_csv(p)
    row = df[(df.vehicle_key == "eactros_600") & (df.od_id == "casa_agadir") & (df.soc_min == 0.1)]
    assert len(row)
    r = row.iloc[0]
    assert abs(float(r["reserve_margin_pp"]) - 1.8226345997) < 1e-6
    assert abs(float(r["reserve_margin_fraction"]) - 0.018226345997) < 1e-9


def test_protocol_fingerprint_changes_with_vehicle_yaml_bytes(tmp_path):
    """Negative: same vehicle_key but different YAML bytes ⇒ different content digest."""
    a = tmp_path / "veh_a.yaml"
    b = tmp_path / "veh_b.yaml"
    a.write_text("usable_kwh: 600\n", encoding="utf-8")
    b.write_text("usable_kwh: 601\n", encoding="utf-8")
    base = dict(
        vehicle_yaml=a,
        fridge_yaml=a,
        weather_fixture_paths=[],
        E_truck_init_kwh=300,
        E_truck_min_kwh=60,
        E_truck_cap_kwh=600,
        usable_kwh=600.0,
        station_powers_kw={"s": 350.0},
        hos_rest_nodes=["s"],
        hos_max_continuous_steps=135,
        hos_min_break_steps=23,
        hos_max_daily_steps=270,
        deadline_steps=600,
        terrain_profile_version="stored",
        terrain_hash=None,
        route_mask_hash=None,
        weather_points_effective=[],
        weather_assumed=False,
        effective_vehicle_digest="x",
        effective_fridge_digest="y",
        speed_policy_digest="z",
    )
    c1 = build_preparation_content_identity(**base)
    c2 = build_preparation_content_identity(**{**base, "vehicle_yaml": b})
    assert c1["vehicle_yaml_sha256"] != c2["vehicle_yaml_sha256"]
    fp1 = protocol_fingerprint(
        vehicle_key="eactros_600",
        od_id="casa_rabat",
        payload=5300,
        soc=0.5,
        q=2,
        time_step_min=2,
        speed_patch=True,
        apply_taper=True,
        refrigeration_on=True,
        content_identity=c1,
        full_sha=True,
    )
    fp2 = protocol_fingerprint(
        vehicle_key="eactros_600",
        od_id="casa_rabat",
        payload=5300,
        soc=0.5,
        q=2,
        time_step_min=2,
        speed_patch=True,
        apply_taper=True,
        refrigeration_on=True,
        content_identity=c2,
        full_sha=True,
    )
    assert fp1 != fp2
    assert len(fp1) == 64


def test_unknown_weather_still_fails():
    with pytest.raises(ValueError, match="warm"):
        prepare_mission(
            vehicle_key="eactros_600",
            od_id="casa_rabat",
            payload=5300,
            soc=0.5,
            weather_id="warm",
        )


def test_reserve_change_alters_content_identity_energies():
    """Positive control shape: E_min difference is part of content identity."""
    base = dict(
        vehicle_yaml=None,
        fridge_yaml=None,
        weather_fixture_paths=[],
        E_truck_init_kwh=300,
        E_truck_min_kwh=60,
        E_truck_cap_kwh=600,
        usable_kwh=600.0,
        station_powers_kw={},
        hos_rest_nodes=[],
        hos_max_continuous_steps=135,
        hos_min_break_steps=23,
        hos_max_daily_steps=270,
        deadline_steps=600,
        terrain_profile_version="stored",
        terrain_hash=None,
        route_mask_hash=None,
        weather_points_effective=[],
        weather_assumed=False,
        effective_vehicle_digest=None,
        effective_fridge_digest=None,
        speed_policy_digest=None,
    )
    c10 = build_preparation_content_identity(**base)
    c15 = build_preparation_content_identity(**{**base, "E_truck_min_kwh": 90})
    assert c10 != c15
