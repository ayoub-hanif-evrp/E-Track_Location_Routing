#!/usr/bin/env python3
"""Documentary per-case ledger. Does not recompute aggregates as verified F/I."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
from collections import Counter

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import FE, LEGACY_ART, RUN  # noqa: E402

KEYS = ["vehicle_key", "od_id", "soc_frac", "infra_tag"]


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, data: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        w.writeheader()
        w.writerows(data)


def key_of(r: dict) -> str:
    soc = r.get("soc_frac")
    try:
        soc = f"{float(soc):g}"
    except (TypeError, ValueError):
        soc = str(soc)
    return f"{r['vehicle_key']}|{r['od_id']}|{soc}|{r['infra_tag']}"


def main() -> int:
    RUN.mkdir(parents=True, exist_ok=True)
    fresh_panel = RUN / "phase2" / "panel_results.csv"
    panel = rows(LEGACY_ART / "phase2" / "panel_results.csv")
    fresh_by_key = {r["physical_key"]: r for r in rows(fresh_panel)} if fresh_panel.is_file() else {}
    index = {r["physical_key"]: r for r in rows(LEGACY_ART / "phase2" / "panel_index.csv")}
    neg_path = (
        FE
        / "experiments/publication_validation_2026_12_13/residual_2026_12_13"
        / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv"
    )
    negatives = {key_of(r): r for r in rows(neg_path)} if neg_path.is_file() else {}
    hos_path = LEGACY_ART / "phase2" / "hos_audit" / "primary_hos_audit.csv"
    hos = {r["physical_key"]: r for r in rows(hos_path)} if hos_path.is_file() else {}
    identity_path = RUN / "negative_identity_compare.json"
    identity = {}
    if identity_path.is_file():
        for rec in json.loads(identity_path.read_text(encoding="utf-8")):
            identity[rec["physical_key"]] = rec

    ledger = []
    seen = set()
    for rec in panel:
        key = rec["physical_key"]
        if key in seen:
            raise SystemExit(f"duplicate panel key {key}")
        seen.add(key)
        prev = rec["disposition"]
        idx = index.get(key, {})
        hist_neg = negatives.get(key)
        hos_row = hos.get(key, {})
        ident = identity.get(key, {})
        if prev == "F":
            flags_ok = (
                rec.get("discrete_ok") in {"True", "true", "1"}
                and rec.get("continuous_ok") in {"True", "true", "1"}
                and rec.get("trace_complete") in {"True", "true", "1"}
            )
            hos_ok = str(hos_row.get("hos_ok") or hos_row.get("original_ok") or "").lower() in {"true", "1"}
            status = "pending_fresh_replay"
            reason = "previous_F_requires_explicit_flags_charge_and_HOS"
            if not flags_ok:
                reason = "previous_F_missing_replay_flags"
            elif hos_row and not hos_ok:
                reason = "previous_F_hos_audit_not_explicit_pass"
        elif prev == "I":
            status = "pending_negative_audit"
            reason = "four_scenario_flags_cannot_prove_equivalent_search"
            if hist_neg:
                term_ok = hist_neg.get("termination_reason") == "infeasible_frontier_exhausted"
                status_ok = hist_neg.get("status") == "INFEASIBLE"
                if not (term_ok and status_ok):
                    reason = "historical_negative_missing_raw_exhaustion"
                elif ident and not (ident.get("physical_match") and ident.get("terrain_match")):
                    reason = "fresh_prepare_identity_mismatch"
                    status = "needs_fresh_solve_or_U"
                elif ident and ident.get("physical_match") and ident.get("terrain_match"):
                    reason = "physical_identity_matched_effective_search_still_unproven"
        else:
            status = "unresolved"
            reason = rec.get("reason") or "previous_U"
        ledger.append(
            {
                "physical_key": key,
                "vehicle_key": rec["vehicle_key"],
                "od_id": rec["od_id"],
                "soc_frac": rec["soc_frac"],
                "infra_tag": rec["infra_tag"],
                "historical_served": rec.get("historical_served"),
                "previous_disposition": prev,
                "previous_reason": rec.get("reason"),
                "previous_evidence_level": rec.get("evidence_level"),
                "previous_min_soc": rec.get("min_soc"),
                "previous_discrete_ok": rec.get("discrete_ok"),
                "previous_continuous_ok": rec.get("continuous_ok"),
                "previous_trace_complete": rec.get("trace_complete"),
                "previous_tru_kwh": rec.get("E_refrig_total_kwh"),
                "hos_audit_present": bool(hos_row),
                "historical_negative_present": bool(hist_neg),
                "historical_termination": None if not hist_neg else hist_neg.get("termination_reason"),
                "identity_physical_match": ident.get("physical_match"),
                "identity_terrain_match": ident.get("terrain_match"),
                "audit_status": status,
                "audit_reason": reason,
                "corrected_disposition": "U",
                "corrected_evidence_level": "unresolved",
                "corrected_reason": reason,
                "index_evidence_path": idx.get("evidence_path"),
            }
        )
        fresh = fresh_by_key.get(key)
        if fresh:
            ledger[-1]["corrected_disposition"] = fresh.get("disposition") or "U"
            ledger[-1]["corrected_evidence_level"] = fresh.get("evidence_level") or "unresolved"
            ledger[-1]["corrected_reason"] = fresh.get("reason")
            ledger[-1]["corrected_min_soc"] = fresh.get("min_soc")
            ledger[-1]["corrected_hos_ok"] = fresh.get("hos_ok")
            ledger[-1]["corrected_charge_ok"] = fresh.get("charge_ok")
            if fresh.get("disposition") == "F":
                ledger[-1]["audit_status"] = "fresh_replay"
            elif fresh.get("disposition") == "I":
                ledger[-1]["audit_status"] = "fresh_solve"
            else:
                ledger[-1]["audit_status"] = "unresolved"
            ledger[-1]["audit_reason"] = fresh.get("reason")

    expected = 136
    if len(ledger) != expected:
        raise SystemExit(f"expected {expected} ledger rows, found {len(ledger)}")
    write_csv(RUN / "case_ledger.csv", ledger)
    summary = {
        "n": len(ledger),
        "previous": dict(Counter(r["previous_disposition"] for r in ledger)),
        "audit_status": dict(Counter(r["audit_status"] for r in ledger)),
        "corrected": dict(Counter(r["corrected_disposition"] for r in ledger)),
        "note": "Corrected dispositions stay U until fresh replay, proven reuse, or a declared-budget solve.",
        "identity_compare_present": identity_path.is_file(),
        "fresh_panel_present": fresh_panel.is_file(),
    }
    (RUN / "case_ledger_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    n_u = sum(1 for r in ledger if r["corrected_disposition"] == "U")
    return 0 if n_u == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
