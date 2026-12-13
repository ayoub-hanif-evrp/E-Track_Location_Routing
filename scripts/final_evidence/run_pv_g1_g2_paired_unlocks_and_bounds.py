#!/usr/bin/env python3
"""Pair current negative certificates with B3 positive witnesses for unlocks.

Also refresh coverage bounds and status-transition ledger. No new solves.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
G1 = PV / "g1_identity_negative"
G2 = PV / "g2_design_mechanism"
B3 = FE / "experiments/referee_2026_12_07_closeout/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
PANEL = FE / "tables/results/R-T37_matched_corrected_224_panel.csv"


def _git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def main() -> int:
    unlocks = pd.read_csv(G2 / "INFRA_UNLOCKS_PAIRED.csv")
    neg = pd.read_csv(G1 / "NEGATIVE_CERTIFICATION.csv") if (G1 / "NEGATIVE_CERTIFICATION.csv").is_file() else pd.DataFrame()
    b3 = pd.read_csv(B3)
    panel = pd.read_csv(PANEL)

    neg_idx = {}
    if len(neg):
        for r in neg.itertuples(index=False):
            neg_idx[str(r.physical_key)] = r

    # B3 key
    def b3_key(r) -> str:
        return f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{getattr(r, 'payload_kg', 5300.0)}|{r.infra_tag}"

    # payload may be missing on B3 — assume 5300
    if "payload_kg" not in b3.columns:
        b3["payload_kg"] = 5300.0
    b3["_k"] = (
        b3["vehicle_key"].astype(str)
        + "|"
        + b3["od_id"].astype(str)
        + "|"
        + b3["soc_frac"].astype(str)
        + "|"
        + b3["payload_kg"].astype(str)
        + "|"
        + b3["infra_tag"].astype(str)
    )
    b3_set = set(b3["_k"])

    rows = []
    for r in unlocks.itertuples(index=False):
        if not r.is_unlock:
            continue
        pred_k = f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.payload_kg}|{r.pred_infra}"
        succ_k = f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.payload_kg}|{r.succ_infra}"
        pred = neg_idx.get(pred_k)
        pred_disp = getattr(pred, "disposition", None) if pred is not None else "not_evaluated"
        succ_b3 = succ_k in b3_set
        paired = pred_disp == "current_restricted_infeasible" and succ_b3
        rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": r.soc_frac,
                "payload_kg": r.payload_kg,
                "pred_infra": r.pred_infra,
                "succ_infra": r.succ_infra,
                "delta_sites": r.delta_sites,
                "pred_physical_key": pred_k,
                "succ_physical_key": succ_k,
                "pred_disposition": pred_disp,
                "succ_b3_verified_feasible_witness": succ_b3,
                "paired_necessary_charger_claim": paired,
                "claim_level": (
                    "verified_unlock_within_declared_model"
                    if paired
                    else "historical_or_incomplete_pair"
                ),
                "caveat": (
                    "Positive reuses B3 declared-infra witness; negative is new frozen-protocol "
                    "INFEASIBLE (not same-input historical recert). Terrain/weather digests still "
                    "absent on historical certificates."
                    if paired
                    else "Missing current negative and/or B3 positive"
                ),
            }
        )
    paired_df = pd.DataFrame(rows)
    paired_df.to_csv(G2 / "INFRA_UNLOCKS_CURRENT_PAIRED.csv", index=False, lineterminator="\n")
    paired_df.to_csv(PV / "tables" / "INFRA_UNLOCKS_CURRENT_PAIRED.csv", index=False, lineterminator="\n")

    # Status transition ledger: historical infeasible -> current disposition
    transitions = []
    if len(neg):
        for r in neg.itertuples(index=False):
            transitions.append(
                {
                    "physical_key": r.physical_key,
                    "historical_status": "restricted_discrete_infeasible",
                    "historical_r4": "preserve_qualified_incomplete_identity",
                    "current_status": r.status,
                    "current_disposition": r.disposition,
                    "changed_feasibility": str(r.disposition) == "verified_feasible_witness",
                    "protocol": getattr(r, "protocol_label", ""),
                }
            )
    pd.DataFrame(transitions).to_csv(G1 / "STATUS_TRANSITION_LEDGER.csv", index=False, lineterminator="\n")

    # Coverage bounds update
    n_keys = int(
        panel.assign(
            _k=panel["vehicle_key"].astype(str)
            + "|"
            + panel["od_id"].astype(str)
            + "|"
            + panel["soc_frac"].astype(str)
            + "|"
            + panel["payload_kg"].astype(str)
            + "|"
            + panel["infra_tag"].astype(str)
        )["_k"].nunique()
    )
    F = 97  # B3 witnesses
    N = int((neg["disposition"] == "current_restricted_infeasible").sum()) if len(neg) else 0
    # Remaining historical infeasible not yet recertified
    hist_infeas_keys = 39
    U = max(0, hist_infeas_keys - N)  # still qualified/unresolved among the 39
    # Note: F+N+U should describe the 136-key universe with care:
    # served 97 + infeas 39 = 136. Among 39, N current infeasible, U still historical-qualified.
    bounds = {
        "n_physical_keys": n_keys,
        "F_verified_feasible_witness": F,
        "N_current_restricted_infeasible": N,
        "U_historical_qualified_or_unevaluated_among_39": U,
        "identified_feasibility_bounds_on_136": [F / n_keys, (F + U) / n_keys],
        "note": (
            "Bounds within declared model. F=B3 witnesses. N=G1 current INFEASIBLE certificates. "
            "U=remaining of the 39 historical negatives not yet current-certified. "
            "Not confidence intervals or real-world probabilities."
        ),
        "n_verified_unlock_pairs": int(paired_df["paired_necessary_charger_claim"].sum())
        if len(paired_df)
        else 0,
        "n_unlock_pairs_total": int(len(paired_df)),
        "git_sha": _git_sha(),
    }
    (G1 / "COVERAGE_BOUNDS.json").write_text(json.dumps(bounds, indent=2) + "\n", encoding="utf-8")
    pd.DataFrame([bounds]).to_csv(G1 / "COVERAGE_BOUNDS.csv", index=False, lineterminator="\n")
    print(json.dumps(bounds, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
