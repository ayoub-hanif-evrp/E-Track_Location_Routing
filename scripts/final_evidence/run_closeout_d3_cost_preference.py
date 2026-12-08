#!/usr/bin/env python3
"""Phase D3 — cost claim scope under conservative_floor_q.

Recalculates Volvo Settat vs Benguerir paired results for affected Volvo 50%
keys (reuses D1 where possible). Freezes material claims; WITHDRAWS
minimum-cost superiority; retains cost as feasible witness only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from historical_runner_policy import CLASS_AUTHORITATIVE_FINGERPRINT, declare_runner  # noqa: E402

declare_runner(__file__, classification=CLASS_AUTHORITATIVE_FINGERPRINT)

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3"
D1_CONS = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1"
    / "D1_CONSERVATIVE_SOLVES.csv"
)
D1_LEGACY = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1"
    / "D1_LEGACY_REFERENCE.csv"
)
CLAIM_LEDGER = ROOT / "results/final_evidence/FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv"

PAIR_TAGS = ("V_settat_larache", "V_benguerir_larache")
ODS_50 = ("casa_marrakech", "casa_agadir", "marrakech_agadir")


def _served(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"true", "1", "yes"}


def _paired_deltas(cons: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    rows = []
    unlock = []
    loss = []
    for od in ODS_50:
        s = cons[(cons["od_id"] == od) & (cons["infra_tag"] == "V_settat_larache")]
        b = cons[(cons["od_id"] == od) & (cons["infra_tag"] == "V_benguerir_larache")]
        if s.empty or b.empty:
            continue
        sr, br = s.iloc[0], b.iloc[0]
        s_ok = _served(sr.get("operationally_served"))
        b_ok = _served(br.get("operationally_served"))
        unlocked = (not b_ok) and s_ok
        lost = b_ok and (not s_ok)
        jointly = s_ok and b_ok
        rec: dict[str, Any] = {
            "od_id": od,
            "soc_frac": 0.5,
            "init_energy_policy": "conservative_floor_q",
            "E_init_settat": sr.get("E_truck_init_kwh"),
            "E_init_benguerir": br.get("E_truck_init_kwh"),
            "settat_served": s_ok,
            "benguerir_served": b_ok,
            "jointly_served": jointly,
            "unlocked_by_settat": unlocked,
            "lost_by_settat": lost,
            "settat_status": sr.get("status"),
            "benguerir_status": br.get("status"),
            "settat_cert": sr.get("certification_status"),
            "benguerir_cert": br.get("certification_status"),
            "settat_station_auth_ok": sr.get("station_authorization_ok"),
            "benguerir_station_auth_ok": br.get("station_authorization_ok"),
        }
        if jointly:
            for name in (
                "objective",
                "road_km",
                "drive_min_phys",
                "charge_min_phys",
                "wait_min_phys",
                "min_soc",
            ):
                sv = sr.get(name)
                bv = br.get(name)
                rec[f"settat_{name}"] = sv
                rec[f"benguerir_{name}"] = bv
                try:
                    rec[f"delta_settat_minus_benguerir_{name}"] = float(sv) - float(bv)
                except (TypeError, ValueError):
                    rec[f"delta_settat_minus_benguerir_{name}"] = None
            # Cost is witness-only — no optimality claim
            rec["cost_role"] = "feasible_witness_only"
            rec["minimum_cost_superiority_claimed"] = False
        else:
            rec["cost_role"] = "not_jointly_served_no_paired_cost_delta"
            rec["minimum_cost_superiority_claimed"] = False
        rows.append(rec)
        if unlocked:
            unlock.append(od)
        if lost:
            loss.append(od)
    summary = {
        "n_od_pairs": len(rows),
        "n_jointly_served": int(sum(1 for r in rows if r["jointly_served"])),
        "unlocked_by_settat": unlock,
        "lost_by_settat": loss,
        "paired_deltas_only_on_jointly_served": True,
    }
    return pd.DataFrame(rows), summary


def _cost_claim_scope(pair_summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": "closeout-d3-cost-claim-scope-v1",
        "init_energy_policy": "conservative_floor_q",
        "do_not_mix_with_legacy_238": True,
        "material_claims_frozen": [
            {
                "claim_id": "C05",
                "disposition": "conditional_feasibility_preference_only",
                "text": (
                    "Volvo Settat vs Benguerir under conservative_floor_q (E_init=236) "
                    "is reported as unlock/loss and jointly-served witness deltas only; "
                    "not minimum-cost superiority."
                ),
            },
            {
                "claim_id": "C19",
                "disposition": "withdrawn",
                "text": (
                    "Global best-at-cardinality / cost-effective investment selection "
                    "remain withdrawn; 512-subset campaign not launched."
                ),
            },
            {
                "claim_id": "C26",
                "disposition": "unsupported_out_of_scope",
                "text": (
                    "Queues, fleet coupling, depot scheduling, grid constraints and "
                    "global optimal placement are not modelled."
                ),
            },
        ],
        "withdrawn_claims": [
            "minimum_cost_superiority_settat_vs_benguerir",
            "optimum_duration_superiority_without_finite_model_proof",
            "CAPEX_ranking_from_per_trip_witness_cost",
            "economic_recommendation_from_witness_objective",
        ],
        "retained_cost_role": "feasible_witness_value_only",
        "optimality_reopts_launched": 0,
        "optimality_reopts_budget_available": 12,
        "optimality_reopts_rationale": (
            "No scientific need for cost-optimality proof within Phase D; "
            "prefer withdraw minimum-cost superiority over spending reopt budget."
        ),
        "eactros_settat_singleton_kept_separate": True,
        "pair_summary": pair_summary,
        "sources": {
            "d1_conservative": str(D1_CONS.relative_to(ROOT)).replace("\\", "/"),
            "d1_legacy_historical": str(D1_LEGACY.relative_to(ROOT)).replace("\\", "/")
            if D1_LEGACY.exists()
            else None,
        },
    }


def _update_claim_ledger() -> list[str]:
    """Update C05/C19/C26 finding text proportional to certificates."""
    if not CLAIM_LEDGER.exists():
        return ["ledger_missing"]
    df = pd.read_csv(CLAIM_LEDGER)
    notes = []
    updates = {
        "C05": {
            "finding": (
                "Under conservative_floor_q (Volvo 50% E_init=236), Settat vs Benguerir "
                "is scoped to unlock/loss and jointly-served witness deltas only; "
                "minimum-cost superiority withdrawn (D3). Historical legacy 238 counts "
                "kept separate and not mixed."
            ),
            "support_level": "conditional",
            "primary_evidence": (
                "results/final_evidence/experiments/referee_2026_12_07_closeout/"
                "phase_d/d3/D3_PAIRED_DELTAS.csv; D3_COST_CLAIM_SCOPE.json"
            ),
        },
        "C19": {
            "finding": (
                "Global best-at-cardinality placement and cost-effective investment "
                "selection remain withdrawn; D3 confirms no optimality reopts launched "
                "for cost superiority."
            ),
            "support_level": "withdrawn",
            "primary_evidence": (
                "results/final_evidence/experiments/referee_2026_12_07_closeout/"
                "phase_d/d3/D3_COST_CLAIM_SCOPE.json"
            ),
        },
        "C26": {
            "finding": (
                "Queues, fleet coupling, depot scheduling, grid constraints and global "
                "optimal placement remain out of scope; D3 retains cost as feasible "
                "witness only."
            ),
            "support_level": "unsupported",
            "primary_evidence": (
                "results/final_evidence/experiments/referee_2026_12_07_closeout/"
                "phase_d/d3/D3_COST_CLAIM_SCOPE.json"
            ),
        },
    }
    # Column names may vary slightly
    id_col = "claim_id" if "claim_id" in df.columns else df.columns[0]
    for cid, upd in updates.items():
        mask = df[id_col].astype(str) == cid
        if not mask.any():
            notes.append(f"{cid}_not_found")
            continue
        for col, val in (
            ("finding", upd["finding"]),
            ("claim_text", upd["finding"]),
            ("support_level", upd["support_level"]),
            ("status", upd["support_level"]),
            ("primary_evidence", upd["primary_evidence"]),
            ("evidence_paths", upd["primary_evidence"]),
        ):
            if col in df.columns:
                df.loc[mask, col] = val
        notes.append(f"{cid}_updated")
    df.to_csv(CLAIM_LEDGER, index=False, lineterminator="\n")
    return notes


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if not D1_CONS.exists():
        raise SystemExit(f"Missing D1 conservative solves: {D1_CONS}")
    cons = pd.read_csv(D1_CONS)
    # Restrict to paired V_* tags for Volvo 50% ODs
    if "init_energy_policy" in cons.columns:
        pol_ok = cons["init_energy_policy"].fillna("conservative_floor_q").eq(
            "conservative_floor_q"
        )
    else:
        pol_ok = pd.Series([True] * len(cons), index=cons.index)
    pair = cons[
        (cons["infra_tag"].isin(PAIR_TAGS)) & (cons["od_id"].isin(ODS_50)) & pol_ok
    ].copy()
    pair.to_csv(OUT / "D3_VOLVO50_PAIRED_REUSED_D1.csv", index=False, lineterminator="\n")

    deltas, pair_summary = _paired_deltas(cons)
    deltas.to_csv(OUT / "D3_PAIRED_DELTAS.csv", index=False, lineterminator="\n")

    scope = _cost_claim_scope(pair_summary)
    (OUT / "D3_COST_CLAIM_SCOPE.json").write_text(
        json.dumps(scope, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    ledger_notes = _update_claim_ledger()
    summary = {
        "n_d1_rows_reused": int(len(pair)),
        "pair_summary": pair_summary,
        "optimality_reopts_launched": 0,
        "ledger_updates": ledger_notes,
        "artifacts": [
            "D3_VOLVO50_PAIRED_REUSED_D1.csv",
            "D3_PAIRED_DELTAS.csv",
            "D3_COST_CLAIM_SCOPE.json",
        ],
    }
    (OUT / "D3_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
