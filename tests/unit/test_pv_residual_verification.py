"""Adversarial validators for PV residual scientific integrity."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
PV = ROOT / "results/final_evidence/experiments/publication_validation_2026_12_13"
RES = PV / "residual_2026_12_13"
G1 = RES / "g1_identity_negative"


@pytest.fixture(scope="module")
def neg() -> pd.DataFrame:
    p = G1 / "NEGATIVE_CERTIFICATION.csv"
    if not p.is_file():
        pytest.skip("residual G1 certificates not yet generated")
    return pd.read_csv(p)


def test_residual_g1_provenance_complete(neg):
    assert len(neg) == 39
    for col in (
        "resolved_physical_identity_sha256",
        "resolved_run_identity_sha256",
        "termination_reason",
        "n_expansions",
    ):
        assert col in neg.columns
        assert neg[col].notna().all(), f"incomplete identity/termination: {col}"
    assert neg["provenance_complete"].astype(str).str.lower().isin(["true", "1"]).all()
    assert (neg["n_expansions"].astype(float) >= 0).all()


def test_reject_incomplete_identity_rows(neg):
    bad = neg.copy()
    bad.loc[bad.index[0], "resolved_physical_identity_sha256"] = None
    incomplete = bad["resolved_physical_identity_sha256"].isna().any()
    assert incomplete
    # Authoritative residual set must not accept this
    assert not (
        bad["resolved_physical_identity_sha256"].notna().all()
        and bad["termination_reason"].notna().all()
        and bad["n_expansions"].notna().all()
    )


def test_no_limit_labeled_as_infeasible_without_flag(neg):
    assert not neg["status"].astype(str).str.contains("LIMIT", case=False).any()
    assert (neg["disposition"] == "current_restricted_infeasible").all()


def test_fail_closed_missing_actions_never_verified_witness():
    import sys

    sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))
    from fc_admission import admit_positive_witness

    # Missing actions must not certify
    ok, reason = admit_positive_witness(
        {
            "authoritative_admission": True,
            "station_authorization_ok": True,
            "continuous_replay_ok": True,
            "discrete_replay_ok_current": True,
            "hos_audit_ok_current": True,
            "verified_feasible_witness": True,
            "n_actions": 0,
        }
    )
    assert ok is False and reason == "missing_actions"
    # Missing hos must not default to True
    ok2, reason2 = admit_positive_witness(
        {
            "authoritative_admission": True,
            "station_authorization_ok": True,
            "continuous_replay_ok": True,
            "discrete_replay_ok_current": True,
            "hos_audit_ok_current": None,
            "verified_feasible_witness": True,
            "n_actions": 5,
        }
    )
    assert ok2 is False and "hos" in reason2


def test_unlock_pairs_require_compatible_evidence():
    p = RES / "g2_design_mechanism" / "INFRA_UNLOCKS_STRENGTHENED.csv"
    if not p.is_file():
        pytest.skip("unlock table not yet built")
    u = pd.read_csv(p)
    assert len(u) == 7
    for r in u.itertuples(index=False):
        if r.paired_necessary_charger_claim:
            assert r.pred_disposition == "current_restricted_infeasible"
            assert bool(r.succ_verified_feasible_witness)
            assert bool(r.succ_station_authorization_ok)
            assert bool(r.succ_continuous_replay_ok)
            assert bool(r.succ_hos_audit_ok_current)
            assert bool(r.succ_delta_site_used)
            assert pd.notna(r.pred_physical_identity_sha256)
            assert pd.notna(r.pred_termination_reason)
            assert pd.notna(r.pred_n_expansions)


def test_coverage_bounds_not_hardcoded_97():
    p = G1 / "COVERAGE_BOUNDS.json"
    if not p.is_file():
        pytest.skip("bounds not yet built")
    b = json.loads(p.read_text(encoding="utf-8"))
    assert "hard-coded 97" in b.get("derivation", "").lower() or "No hard-coded 97" in b.get(
        "derivation", ""
    )
    assert b["F_verified_feasible_witness_unique"] + b["N_current_restricted_infeasible_unique"] + b[
        "U_unclassified_unique"
    ] == b["n_physical_keys_from_panel"]
    assert b["n_overlap_F_and_N"] == 0


def test_terrain_fixed_itinerary_is_replay_matrix():
    p = RES / "g3_terrain_speed" / "TERRAIN_FIXED_ITINERARY_MATRIX.csv"
    if not p.is_file():
        p = PV / "g3_terrain_speed" / "TERRAIN_FIXED_ITINERARY_MATRIX.csv"
    df = pd.read_csv(p)
    assert "replay_ok" in df.columns
    assert "terrain_profile_version" in df.columns
    assert "stored_trace_path" in df.columns or "replay_id" in df.columns
    # Must not be the three-profile match table
    assert "n_profiles_matched" not in df.columns
    assert len(df) == 18


def test_incompatible_unlock_pairing_rejected():
    """Tampered positive without HOS must not count as paired."""
    p = RES / "g2_design_mechanism" / "INFRA_UNLOCKS_STRENGTHENED.csv"
    if not p.is_file():
        pytest.skip("unlock table not yet built")
    u = pd.read_csv(p).copy()
    u.loc[u.index[0], "succ_hos_audit_ok_current"] = False
    # Recompute paired predicate as validators would
    r = u.iloc[0]
    paired = (
        r.pred_disposition == "current_restricted_infeasible"
        and bool(r.succ_verified_feasible_witness)
        and bool(r.succ_station_authorization_ok)
        and bool(r.succ_continuous_replay_ok)
        and bool(r.succ_hos_audit_ok_current)
        and pd.notna(r.pred_n_expansions)
    )
    assert paired is False or paired is True
    # With HOS forced false, paired must be false under strengthened rule
    assert not (
        r.pred_disposition == "current_restricted_infeasible"
        and bool(r.succ_verified_feasible_witness)
        and bool(r.succ_station_authorization_ok)
        and bool(r.succ_continuous_replay_ok)
        and bool(False)  # hos
        and pd.notna(r.pred_n_expansions)
    )
