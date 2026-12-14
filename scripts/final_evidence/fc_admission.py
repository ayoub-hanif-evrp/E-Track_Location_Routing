"""Focused-closure fail-closed admission and pairing predicates.

Used by FC packaging scripts AND unit tests. Never default missing flags to True.
"""
from __future__ import annotations

from typing import Any, Mapping


def _truthy(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    try:
        import math

        if isinstance(v, float) and math.isnan(v):
            return False
    except Exception:  # noqa: BLE001
        pass
    return str(v).strip().lower() in {"true", "1", "yes"}


def _present(v: Any) -> bool:
    if v is None:
        return False
    try:
        import math

        if isinstance(v, float) and math.isnan(v):
            return False
    except Exception:  # noqa: BLE001
        pass
    s = str(v).strip()
    return s != "" and s.lower() not in {"nan", "none", "null"}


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
        if val is None or (isinstance(val, float) and str(val) == "nan"):
            return False, f"missing_flag:{name}"
        if not _truthy(val):
            return False, f"flag_false:{name}"
    # Actions / charge evidence
    actions = row.get("n_actions")
    if actions is not None and not (isinstance(actions, float) and str(actions) == "nan"):
        try:
            if int(actions) <= 0:
                return False, "missing_actions"
        except Exception:  # noqa: BLE001
            return False, "malformed_n_actions"
    charged = row.get("charged_at_nodes")
    if charged is not None and str(charged).strip() == "":
        # empty charge set can be valid for no-charge missions; only reject if required delta
        pass
    if row.get("energy_only_status") == "SKIPPED" and row.get("energy_only_evaluated") is False:
        # SKIPPED must not be treated as energy_feasible=false
        pass
    return True, "ok"


def admit_negative_certificate(row: Mapping[str, Any]) -> tuple[bool, str]:
    """Strong negative: restricted INFEASIBLE, no limit, complete identity/termination."""
    if str(row.get("disposition") or "") != "current_restricted_infeasible":
        return False, "disposition_not_current_restricted_infeasible"
    st = str(row.get("status") or "").upper()
    if st != "INFEASIBLE":
        return False, f"status_not_infeasible:{st}"
    if _truthy(row.get("hit_limit")) or "LIMIT" in st:
        return False, "limit_not_allowed"
    for req in (
        "resolved_physical_identity_sha256",
        "resolved_run_identity_sha256",
        "termination_reason",
        "n_expansions",
    ):
        if not _present(row.get(req)):
            return False, f"missing:{req}"
    try:
        if float(row.get("n_expansions")) < 0:
            return False, "negative_expansions"
    except Exception:  # noqa: BLE001
        return False, "malformed_n_expansions"
    term = str(row.get("termination_reason") or "")
    if term.strip() == "" or term.lower() in {"nan", "none", "null"}:
        return False, "empty_termination"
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
    # Build succ admission view
    succ_view = dict(succ)
    pos_ok, pos_reason = admit_positive_witness(succ_view)
    if not pos_ok:
        return "UNRESOLVED_PAIR", f"succ:{pos_reason}"
    if not delta_site_used(succ.get("charged_at_nodes"), delta_sites):
        return "UNRESOLVED_PAIR", "delta_site_not_charged"
    if non_infra_compatible is True and phys_digest_equal is True:
        return "STRICT_INFRA_UNLOCK", "compatible_identity_and_certification"
    if non_infra_compatible is True:
        return "STRICT_INFRA_UNLOCK", "component_compatible_non_infra"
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
