"""Focused-closure fail-closed admission and pairing predicates.

Used by FC packaging scripts AND unit tests. Never default missing flags to True.
"""
from __future__ import annotations

import math
import re
from typing import Any, Mapping

_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_ALLOWED_NEG_TERMINATION = frozenset(
    {
        "infeasible_frontier_exhausted",
        # Documented wrapper-derived synonym used when solver stats omit a richer reason.
        "restricted_discrete_infeasible",
    }
)


def _truthy(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    if isinstance(v, float) and math.isnan(v):
        return False
    return str(v).strip().lower() in {"true", "1", "yes"}


def _present(v: Any) -> bool:
    if v is None:
        return False
    if isinstance(v, float) and math.isnan(v):
        return False
    s = str(v).strip()
    return s != "" and s.lower() not in {"nan", "none", "null"}


def _explicit_false(v: Any) -> bool:
    """True only when the field is explicitly False / 0 / 'false' (missing ≠ false)."""
    if v is None:
        return False
    if isinstance(v, float) and math.isnan(v):
        return False
    if isinstance(v, bool):
        return v is False
    return str(v).strip().lower() in {"false", "0", "no"}


def _positive_int_actions(v: Any) -> tuple[bool, str]:
    """Require a present, integral, strictly positive action count."""
    if v is None:
        return False, "missing_n_actions"
    if isinstance(v, bool):
        return False, "malformed_n_actions_bool"
    if isinstance(v, float) and math.isnan(v):
        return False, "missing_n_actions"
    try:
        # Reject bool-like already handled; reject non-integral floats
        if isinstance(v, float) and not v.is_integer():
            return False, "malformed_n_actions_nonintegral"
        n = int(v)
    except Exception:  # noqa: BLE001
        return False, "malformed_n_actions"
    if str(v).strip().lower() in {"true", "false"}:
        return False, "malformed_n_actions_bool"
    if n <= 0:
        return False, "missing_actions"
    return True, "ok"


def admit_positive_witness(row: Mapping[str, Any]) -> tuple[bool, str]:
    """Strict FC positive admission: conjunction of all required flags + actions."""
    required_bools = (
        ("authoritative_admission", row.get("authoritative_admission")),
        ("station_authorization_ok", row.get("station_authorization_ok")),
        ("continuous_replay_ok", row.get("continuous_replay_ok")),
        ("discrete_replay_ok_current", row.get("discrete_replay_ok_current")),
        ("hos_audit_ok_current", row.get("hos_audit_ok_current")),
        ("verified_feasible_witness", row.get("verified_feasible_witness")),
    )
    for name, val in required_bools:
        if val is None or (isinstance(val, float) and math.isnan(val)):
            return False, f"missing_flag:{name}"
        if not _truthy(val):
            return False, f"flag_false:{name}"

    # Action count is mandatory for positive admission (or validated derived count).
    n_actions = row.get("n_actions")
    if not _present(n_actions):
        # Allow explicit derivation from verified stored actions with provenance.
        derived = row.get("n_actions_derived_from_trace")
        if _present(derived) and _truthy(row.get("trace_actions_verified")):
            n_actions = derived
        else:
            return False, "missing_n_actions"
    ok_n, reason_n = _positive_int_actions(n_actions)
    if not ok_n:
        return False, reason_n

    # Optional: if a delta site is declared for unlock admission, require use.
    if _present(row.get("required_delta_sites")):
        if not delta_site_used(row.get("charged_at_nodes"), row.get("required_delta_sites")):
            return False, "delta_site_not_charged"

    return True, "ok"


def admit_negative_certificate(row: Mapping[str, Any]) -> tuple[bool, str]:
    """Strong negative: restricted INFEASIBLE, explicit no-limit, complete identity/termination.

    Note: residual campaign label ``infeasible_frontier_exhausted`` is often
    wrapper-derived from INFEASIBLE when solver stats omit a richer reason.
    That is documented instrumentation honesty, not an independent dual certificate.
    """
    if str(row.get("disposition") or "") != "current_restricted_infeasible":
        return False, "disposition_not_current_restricted_infeasible"
    st = str(row.get("status") or "").upper()
    if st != "INFEASIBLE":
        return False, f"status_not_infeasible:{st}"
    if "LIMIT" in st:
        return False, "limit_not_allowed"
    # Missing hit_limit must NOT default to False.
    hit = row.get("hit_limit") if "hit_limit" in row else None
    if _truthy(hit):
        return False, "limit_not_allowed"
    if not _explicit_false(hit) and not _truthy(row.get("no_limit_explicit")):
        return False, "missing_hit_limit"

    for req in (
        "resolved_physical_identity_sha256",
        "resolved_run_identity_sha256",
        "termination_reason",
        "n_expansions",
    ):
        if not _present(row.get(req)):
            return False, f"missing:{req}"

    for hname in ("resolved_physical_identity_sha256", "resolved_run_identity_sha256"):
        hv = str(row.get(hname) or "").strip()
        if not _SHA256_RE.match(hv):
            return False, f"malformed_hash:{hname}"

    try:
        n_exp = row.get("n_expansions")
        if isinstance(n_exp, bool):
            return False, "malformed_n_expansions"
        if isinstance(n_exp, float) and (math.isnan(n_exp) or not float(n_exp).is_integer()):
            return False, "malformed_n_expansions"
        n_exp_i = int(n_exp)
        if n_exp_i < 0:
            return False, "negative_expansions"
    except Exception:  # noqa: BLE001
        return False, "malformed_n_expansions"

    term = str(row.get("termination_reason") or "").strip()
    if term.lower() not in _ALLOWED_NEG_TERMINATION:
        # Reject arbitrary nonempty strings; allow documented wrapper-derived labels only.
        return False, f"invalid_termination:{term}"
    return True, "ok"


def norm_site(s: str) -> str:
    t = str(s).strip().strip("[]'\"")
    return t[2:] if t.startswith("y_") else t


def delta_site_used(charged_at_nodes: Any, delta_sites: Any) -> bool:
    delta_raw = str(delta_sites or "")
    delta_ids = {norm_site(x) for x in delta_raw.replace(";", ",").split(",") if x.strip()}
    if not delta_ids:
        return False
    charged_set: set[str] = set()
    if charged_at_nodes is None:
        return False
    raw_c = str(charged_at_nodes)
    if raw_c.strip() == "" or raw_c.lower() in {"nan", "none"}:
        return False
    for tok in raw_c.replace(";", ",").replace("|", ",").split(","):
        t = norm_site(tok)
        if t:
            charged_set.add(t)
    return bool(delta_ids & charged_set)


def classify_unlock_pair(
    *,
    pred: Mapping[str, Any] | None,
    succ: Mapping[str, Any] | None,
    delta_sites: str,
    non_infra_compatible: bool | None,
    phys_digest_equal: bool | None,
) -> tuple[str, str]:
    """Return (claim_level, reason). Strict requires full non-infra compatibility."""
    if pred is None or succ is None:
        return "UNRESOLVED_PAIR", "missing_pred_or_succ"
    neg_ok, neg_reason = admit_negative_certificate(pred)
    if not neg_ok:
        return "UNRESOLVED_PAIR", f"pred:{neg_reason}"
    succ_view = dict(succ)
    # Unlock positive requires delta site
    succ_view["required_delta_sites"] = delta_sites
    pos_ok, pos_reason = admit_positive_witness(succ_view)
    if not pos_ok:
        return "UNRESOLVED_PAIR", f"succ:{pos_reason}"
    if not delta_site_used(succ.get("charged_at_nodes"), delta_sites):
        return "UNRESOLVED_PAIR", "delta_site_not_charged"
    # Missing both digests is NOT compatibility.
    if non_infra_compatible is None:
        return "QUALIFIED_STRUCTURAL_PAIR", "compatibility_unresolved"
    if non_infra_compatible is True and phys_digest_equal is True:
        return "STRICT_INFRA_UNLOCK", "compatible_identity_and_certification"
    if non_infra_compatible is True and phys_digest_equal is False:
        # Fresh common-protocol without residual-era match is a separate class.
        return "STRICT_COMMON_PROTOCOL_UNLOCK", "fresh_compatible_residual_era_mismatch"
    if non_infra_compatible is True and phys_digest_equal is None:
        return "QUALIFIED_STRUCTURAL_PAIR", "physical_digest_comparison_unavailable"
    if non_infra_compatible is False:
        return "QUALIFIED_STRUCTURAL_PAIR", "structural_only_incompatible_or_unproven_identity"
    return "QUALIFIED_STRUCTURAL_PAIR", "compatibility_unresolved"


def coverage_strata(
    *,
    panel_keys: set[str],
    F_keys: set[str],
    N_keys: set[str],
) -> dict[str, Any]:
    overlap = F_keys & N_keys
    if overlap:
        return {
            "ok": False,
            "reason": "F_N_overlap",
            "n_overlap": len(overlap),
            "overlap_sample": sorted(overlap)[:5],
        }
    U = panel_keys - F_keys - N_keys
    n = len(panel_keys)
    return {
        "ok": True,
        "n_panel_keys": n,
        "F": len(F_keys),
        "N": len(N_keys),
        "U": len(U),
        "n_overlap_F_and_N": 0,
        "identified_feasibility_bounds": [
            (len(F_keys) / n) if n else None,
            ((len(F_keys) + len(U)) / n) if n else None,
        ],
        "note": (
            "Bounds only for an explicitly fixed compatible universe. "
            "If positive/negative evidence come from mixed prepare eras, report strata separately."
        ),
    }
