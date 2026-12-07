#!/usr/bin/env python3
"""Classify experiment runners and block unsafe historical authoritative writes.

Phase A4 (closeout 2026-12-07): case-ID-only resume is never sufficient for
authoritative numerical evidence. Historical runners retained for audit must be
explicitly classified and cannot silently write under authoritative table paths.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[2]

# Paths under which only fingerprint-aware authoritative runners may write.
AUTHORITATIVE_PREFIXES = (
    "results/final_evidence/tables/",
    "results/final_evidence/figures/",
)

# Classification vocabulary for the A4 inventory.
CLASS_AUTHORITATIVE_FINGERPRINT = "AUTHORITATIVE_FINGERPRINT_RESUME"
CLASS_HISTORICAL_CASE_ID = "HISTORICAL_CASE_ID_RESUME_NON_AUTHORITATIVE"
CLASS_ANALYSIS_ONLY = "ANALYSIS_OR_REPORT_NO_RESUME"
CLASS_UTILITY = "UTILITY_NO_RESUME"

# Scripts intentionally retained with case-id/key-only resume. They must not
# produce authoritative numerical tables through that unsafe reuse path.
HISTORICAL_CASE_ID_RESUME_SCRIPTS = frozenset(
    {
        "run_referee_p0_direction_blind.py",
        "run_referee_p0_limit_witness.py",
        "run_referee_p0_refrigeration.py",
        "run_referee_p2_refrigeration_family.py",
        "run_referee_p3_matched_subset.py",
        "run_referee_2026_11_29_mandatory.py",
        "run_referee_2026_11_29_p1_families.py",
        "run_referee_2026_11_29_p14_combined.py",
        "run_referee_2026_11_29_p3_authoritative_registry.py",
        "run_referee_2026_11_29_p3_corrected_224.py",
        "run_closure_2026_11_28_campaign.py",
        "run_scientific_closure_campaign.py",
        "run_p2_od_worker.py",
        "run_p2_p4_journal_campaign.py",
        "run_remaining_p2_p3.py",
        "run_paper_scientific_results_campaign.py",
    }
)

AUTHORITATIVE_ACTIVE_SCRIPTS = frozenset(
    {
        "stepwise_step6_matched_terrain_and_reserve.py",
        "stepwise_step7_physical_geo.py",
        "stepwise_step8_reconcile_evidence.py",
        "protocol_prepare.py",
        "evidence_reuse.py",
    }
)

_declared_script: str | None = None
_declared_class: str | None = None


def _rel(path: Path | str) -> str:
    p = Path(path)
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except Exception:
        return Path(path).as_posix().replace("\\", "/")


def declare_runner(script_path: str | Path, *, classification: str | None = None) -> str:
    """Register the calling runner's classification for write guards."""
    global _declared_script, _declared_class
    name = Path(script_path).name
    if classification is None:
        if name in AUTHORITATIVE_ACTIVE_SCRIPTS:
            classification = CLASS_AUTHORITATIVE_FINGERPRINT
        elif name in HISTORICAL_CASE_ID_RESUME_SCRIPTS:
            classification = CLASS_HISTORICAL_CASE_ID
        else:
            classification = CLASS_ANALYSIS_ONLY
    _declared_script = name
    _declared_class = classification
    return classification


def current_classification() -> tuple[str | None, str | None]:
    return _declared_script, _declared_class


def is_authoritative_path(path: Path | str) -> bool:
    rel = _rel(path)
    return any(rel.startswith(prefix) for prefix in AUTHORITATIVE_PREFIXES)


def guard_authoritative_write(path: Path | str, *, allow_env: str = "ALLOW_HISTORICAL_AUTHORITATIVE_WRITE") -> None:
    """Raise if a historical case-id-resume runner targets an authoritative path."""
    import os

    if os.environ.get(allow_env) == "1":
        return
    script, cls = current_classification()
    if cls != CLASS_HISTORICAL_CASE_ID:
        return
    if is_authoritative_path(path):
        raise RuntimeError(
            "HISTORICAL_RUNNER_BLOCKED: "
            f"{script or '<undeclared>'} is classified as {CLASS_HISTORICAL_CASE_ID} "
            f"and cannot write authoritative evidence to {_rel(path)} via unsafe "
            "case-id-only resume. Use an AUTHORITATIVE_FINGERPRINT_RESUME runner "
            "or set ALLOW_HISTORICAL_AUTHORITATIVE_WRITE=1 only for explicit migration."
        )


def resume_action(
    previous: Mapping[str, Any] | None,
    *,
    required_run_identity_sha256: str | None,
    required_certificate_types: tuple[str, ...] = (),
) -> str:
    """Return ``reuse``, ``rerun``, or ``quarantine_incomplete_provenance``.

    A case_id match alone never yields ``reuse``.
    """
    from evidence_reuse import can_reuse_record

    if previous is None:
        return "rerun"
    schema = previous.get("reuse_schema_version") or previous.get("identity_schema_version")
    got_id = previous.get("run_identity_sha256") or previous.get("full_run_identity_sha256")
    if not schema or not got_id:
        return "quarantine_incomplete_provenance"
    if not required_run_identity_sha256:
        # Caller cannot prove identity match → quarantine rather than silent reuse.
        return "quarantine_incomplete_provenance"
    decision = can_reuse_record(
        previous,
        required_run_identity_sha256=required_run_identity_sha256,
        required_certificate_types=required_certificate_types,
    )
    return "reuse" if decision.ok else "rerun"


def stamp_quarantine(row: dict[str, Any], *, reason: str) -> dict[str, Any]:
    out = dict(row)
    out["provenance_status"] = "incomplete_quarantined"
    out["reuse_blocked_reason"] = reason
    out["authoritative_admission"] = False
    return out


def admit_authoritative_row(row: Mapping[str, Any]) -> bool:
    """Whether a result row may enter authoritative numerical tables."""
    if row.get("authoritative_admission") is False:
        return False
    if str(row.get("provenance_status", "")).startswith("incomplete"):
        return False
    schema = row.get("reuse_schema_version") or row.get("identity_schema_version")
    rid = row.get("run_identity_sha256") or row.get("full_run_identity_sha256")
    return bool(schema and rid)
