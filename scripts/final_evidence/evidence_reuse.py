#!/usr/bin/env python3
"""Safe evidence reuse / resume contract (Phase A4, closeout 2026-12-07).

A case_id alone is never sufficient. Reuse only when the full effective run
identity, schema/version, source artifacts, trace hashes and required
certificate types match. LIMIT_REACHED is an attempt result, not a certificate.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

REUSE_SCHEMA_VERSION = "closeout-a4-v1"

# Statuses that may never be reused as negative certificates of infeasibility
# from a lower-budget or differently identified attempt.
NON_CERTIFICATE_STATUSES = frozenset(
    {
        "LIMIT_REACHED",
        "LIMIT",
        "TIMEOUT",
        "BUDGET_EXCEEDED",
        "ERROR",
        "SKIPPED",
        "NOT_EVALUATED",
        "UNRESOLVED",
    }
)


class ReuseDecision:
    def __init__(self, ok: bool, reason: str, *, details: dict[str, Any] | None = None):
        self.ok = bool(ok)
        self.reason = str(reason)
        self.details = details or {}

    def as_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "reason": self.reason, "details": self.details}


def _get(record: Mapping[str, Any], *keys: str) -> Any:
    for k in keys:
        if k in record and record[k] not in (None, ""):
            return record[k]
    return None


def can_reuse_record(
    record: Mapping[str, Any],
    *,
    required_run_identity_sha256: str,
    required_schema_version: str = REUSE_SCHEMA_VERSION,
    required_certificate_types: Sequence[str] = (),
    allow_feasible_witness_from_higher_budget: bool = True,
    current_attempt_budget: Mapping[str, Any] | None = None,
) -> ReuseDecision:
    """Return whether ``record`` may be reused for the requested identity.

    Rules:
    - schema/version and full run identity must match exactly
    - LIMIT / TIMEOUT / ERROR never certify infeasibility
    - a verified feasible witness from an identical physical+infra model may be
      reused across a higher budget only when ``allow_feasible_witness_from_higher_budget``
    - required certificate flags must be true when requested
    """
    schema = _get(record, "reuse_schema_version", "identity_schema_version")
    if schema is None:
        return ReuseDecision(False, "missing_reuse_schema_version")
    if str(schema) != str(required_schema_version) and str(schema) != "closeout-a3-v1":
        # Accept A3 identity schema inside A4 records when explicitly versioned.
        if str(schema) not in {required_schema_version, "closeout-a3-v1"}:
            return ReuseDecision(False, "schema_mismatch", details={"got": schema})

    got_id = _get(record, "run_identity_sha256", "full_run_identity_sha256")
    if got_id is None:
        return ReuseDecision(False, "missing_run_identity_sha256")
    if str(got_id) != str(required_run_identity_sha256):
        return ReuseDecision(
            False,
            "run_identity_mismatch",
            details={"got": got_id, "required": required_run_identity_sha256},
        )

    status = str(_get(record, "solver_status", "status", "outcome") or "").upper()
    if status in NON_CERTIFICATE_STATUSES:
        # May still reuse a previously verified feasible witness payload if present
        # and the caller only needs a feasible upper bound, not an exclusion.
        witness_ok = bool(_get(record, "verified_feasible_witness", "continuous_replay_ok"))
        if not (witness_ok and allow_feasible_witness_from_higher_budget):
            return ReuseDecision(
                False,
                "non_certificate_status",
                details={"status": status},
            )

    for cert in required_certificate_types:
        val = record.get(cert)
        if val is True:
            continue
        if val is False or val is None:
            return ReuseDecision(False, f"missing_certificate:{cert}", details={"value": val})

    if current_attempt_budget is not None and status in NON_CERTIFICATE_STATUSES:
        # Never promote an unresolved lower-budget attempt to infeasible under a
        # higher budget.
        return ReuseDecision(
            False,
            "unresolved_status_not_reusable_as_exclusion",
            details={"status": status, "budget": dict(current_attempt_budget)},
        )

    return ReuseDecision(True, "reuse_allowed")


def index_by_case_id(rows: Sequence[Mapping[str, Any]], key_fields: Sequence[str]) -> dict[tuple, dict]:
    """Build a resume index keyed by the declared case fields (not used alone for reuse)."""
    out: dict[tuple, dict] = {}
    for r in rows:
        key = tuple(str(r.get(k)) for k in key_fields)
        out[key] = dict(r)
    return out


def select_reusable(
    previous_rows: Sequence[Mapping[str, Any]],
    *,
    key_fields: Sequence[str],
    required_run_identity_sha256_by_key: Mapping[tuple, str],
    required_certificate_types: Sequence[str] = (),
) -> dict[tuple, dict]:
    """Filter previous rows to those that pass the reuse contract for their key."""
    kept: dict[tuple, dict] = {}
    for r in previous_rows:
        key = tuple(str(r.get(k)) for k in key_fields)
        req = required_run_identity_sha256_by_key.get(key)
        if req is None:
            continue
        decision = can_reuse_record(
            r,
            required_run_identity_sha256=req,
            required_certificate_types=required_certificate_types,
        )
        if decision.ok:
            kept[key] = dict(r)
            kept[key]["_reuse_decision"] = decision.as_dict()
    return kept


def attach_reuse_metadata(record: dict[str, Any], *, run_identity: Mapping[str, Any]) -> dict[str, Any]:
    """Stamp a result row with the fields required for future safe reuse."""
    out = dict(record)
    out["reuse_schema_version"] = REUSE_SCHEMA_VERSION
    out["identity_schema_version"] = run_identity.get(
        "identity_schema_version", REUSE_SCHEMA_VERSION
    )
    out["run_identity_sha256"] = run_identity.get("run_identity_sha256")
    out["physical_preparation_sha256"] = (run_identity.get("physical_preparation") or {}).get(
        "identity_sha256"
    )
    out["infrastructure_identity_sha256"] = (
        run_identity.get("infrastructure_optimization") or {}
    ).get("identity_sha256")
    return out


def atomic_write_json(path: Path, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False, default=str) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_resume_index(
    rows: Sequence[Mapping[str, Any]],
    *,
    key_fields: Sequence[str],
) -> dict[tuple, dict]:
    """Index prior rows by key fields; identity checks happen at resume time."""
    return index_by_case_id(rows, key_fields)


def decide_resume(
    previous: Mapping[str, Any] | None,
    *,
    required_run_identity_sha256: str | None,
    required_certificate_types: Sequence[str] = (),
) -> str:
    """``reuse`` | ``rerun`` | ``quarantine_incomplete_provenance``."""
    from historical_runner_policy import resume_action

    return resume_action(
        previous,
        required_run_identity_sha256=required_run_identity_sha256,
        required_certificate_types=tuple(required_certificate_types),
    )
