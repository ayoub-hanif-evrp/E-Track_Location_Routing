"""Functional adversarial tests for focused-closure admission predicates."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

from fc_admission import (  # noqa: E402
    admit_negative_certificate,
    admit_positive_witness,
    classify_unlock_pair,
    coverage_strata,
    delta_site_used,
)


def _good_neg(**over):
    row = {
        "disposition": "current_restricted_infeasible",
        "status": "INFEASIBLE",
        "hit_limit": False,
        "resolved_physical_identity_sha256": "a" * 64,
        "resolved_run_identity_sha256": "b" * 64,
        "termination_reason": "infeasible_frontier_exhausted",
        "n_expansions": 100,
    }
    row.update(over)
    return row


def _good_pos(**over):
    row = {
        "authoritative_admission": True,
        "station_authorization_ok": True,
        "continuous_replay_ok": True,
        "discrete_replay_ok_current": True,
        "hos_audit_ok_current": True,
        "verified_feasible_witness": True,
        "charged_at_nodes": "benguerir_ca",
        "n_actions": 11,
    }
    row.update(over)
    return row


def test_positive_known_good():
    ok, reason = admit_positive_witness(_good_pos())
    assert ok and reason == "ok"


def test_positive_rejects_missing_hos():
    ok, reason = admit_positive_witness(_good_pos(hos_audit_ok_current=None))
    assert not ok and reason == "missing_flag:hos_audit_ok_current"


def test_positive_rejects_false_auth():
    ok, reason = admit_positive_witness(_good_pos(station_authorization_ok=False))
    assert not ok and reason == "flag_false:station_authorization_ok"


def test_positive_rejects_zero_actions():
    ok, reason = admit_positive_witness(_good_pos(n_actions=0))
    assert not ok and reason == "missing_actions"


def test_positive_rejects_missing_n_actions():
    ok, reason = admit_positive_witness(_good_pos(n_actions=None))
    assert not ok and reason == "missing_n_actions"


def test_positive_rejects_nan_n_actions():
    ok, reason = admit_positive_witness(_good_pos(n_actions=float("nan")))
    assert not ok and reason == "missing_n_actions"


def test_positive_rejects_negative_n_actions():
    ok, reason = admit_positive_witness(_good_pos(n_actions=-3))
    assert not ok and reason == "missing_actions"


def test_positive_rejects_nonintegral_n_actions():
    ok, reason = admit_positive_witness(_good_pos(n_actions=2.5))
    assert not ok and reason == "malformed_n_actions_nonintegral"


def test_positive_rejects_bool_n_actions():
    ok, reason = admit_positive_witness(_good_pos(n_actions=True))
    assert not ok and reason == "malformed_n_actions_bool"


def test_positive_accepts_derived_trace_actions():
    row = _good_pos()
    del row["n_actions"]
    row["n_actions"] = None
    row["n_actions_derived_from_trace"] = 7
    row["trace_actions_verified"] = True
    ok, reason = admit_positive_witness(row)
    assert ok and reason == "ok"


def test_positive_rejects_required_delta_not_charged():
    ok, reason = admit_positive_witness(
        _good_pos(required_delta_sites="y_benguerir_ca", charged_at_nodes="other")
    )
    assert not ok and reason == "delta_site_not_charged"


def test_negative_known_good():
    ok, reason = admit_negative_certificate(_good_neg())
    assert ok and reason == "ok"


def test_negative_rejects_limit_flag():
    ok, reason = admit_negative_certificate(_good_neg(hit_limit=True))
    assert not ok and reason == "limit_not_allowed"


def test_negative_rejects_missing_hit_limit():
    row = _good_neg()
    del row["hit_limit"]
    ok, reason = admit_negative_certificate(row)
    assert not ok and reason == "missing_hit_limit"


def test_negative_rejects_nan_hit_limit():
    ok, reason = admit_negative_certificate(_good_neg(hit_limit=float("nan")))
    assert not ok and reason == "missing_hit_limit"


def test_negative_rejects_missing_termination():
    ok, reason = admit_negative_certificate(_good_neg(termination_reason=None))
    assert not ok and reason.startswith("missing:")


def test_negative_rejects_arbitrary_termination():
    ok, reason = admit_negative_certificate(_good_neg(termination_reason="something_weird"))
    assert not ok and reason.startswith("invalid_termination:")


def test_negative_rejects_empty_hash():
    ok, reason = admit_negative_certificate(_good_neg(resolved_physical_identity_sha256=""))
    assert not ok


def test_negative_rejects_malformed_hash():
    ok, reason = admit_negative_certificate(
        _good_neg(resolved_physical_identity_sha256="not_a_hash")
    )
    assert not ok and "malformed_hash" in reason


def test_negative_rejects_limit_status():
    ok, reason = admit_negative_certificate(_good_neg(status="LIMIT"))
    assert not ok


def test_delta_site_y_prefix():
    assert delta_site_used("benguerir_ca", "y_benguerir_ca")
    assert not delta_site_used("larache_rt", "y_benguerir_ca")


def test_unlock_strict_vs_qualified():
    claim, _ = classify_unlock_pair(
        pred=_good_neg(),
        succ=_good_pos(),
        delta_sites="y_benguerir_ca",
        non_infra_compatible=True,
        phys_digest_equal=True,
    )
    assert claim == "STRICT_INFRA_UNLOCK"
    claim2, _ = classify_unlock_pair(
        pred=_good_neg(),
        succ=_good_pos(),
        delta_sites="y_benguerir_ca",
        non_infra_compatible=False,
        phys_digest_equal=False,
    )
    assert claim2 == "QUALIFIED_STRUCTURAL_PAIR"


def test_unlock_missing_identity_not_compatible():
    claim, reason = classify_unlock_pair(
        pred=_good_neg(),
        succ=_good_pos(),
        delta_sites="y_benguerir_ca",
        non_infra_compatible=None,
        phys_digest_equal=None,
    )
    assert claim == "QUALIFIED_STRUCTURAL_PAIR"
    assert reason == "compatibility_unresolved"


def test_unlock_rejects_no_delta_charge():
    claim, reason = classify_unlock_pair(
        pred=_good_neg(),
        succ=_good_pos(charged_at_nodes="other_site"),
        delta_sites="y_benguerir_ca",
        non_infra_compatible=True,
        phys_digest_equal=True,
    )
    assert claim == "UNRESOLVED_PAIR"
    assert reason in {"delta_site_not_charged", "succ:delta_site_not_charged"}


def test_coverage_overlap_fail_closed():
    out = coverage_strata(
        panel_keys={"a", "b"},
        F_keys={"a"},
        N_keys={"a"},
    )
    assert out["ok"] is False
    assert out["reason"] == "F_N_overlap"


def test_coverage_clean_bounds():
    out = coverage_strata(panel_keys={"a", "b", "c"}, F_keys={"a"}, N_keys={"b"})
    assert out["ok"] is True
    assert out["F"] == 1 and out["N"] == 1 and out["U"] == 1


def test_hos_default_true_forbidden_pattern():
    """Document fail-closed: missing hos must not become True via default."""
    missing = None
    forbidden = bool(True if missing is None else missing)  # old fail-open class
    correct = missing is True
    assert forbidden is True
    assert correct is False


def test_nan_is_nan():
    assert math.isnan(float("nan"))
