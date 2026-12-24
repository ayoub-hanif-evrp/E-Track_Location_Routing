#!/usr/bin/env python3
"""Build the 224-row / 136-key ASTRA panel index from frozen evidence."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
from collections import defaultdict
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import ART, FE, ROOT  # noqa: E402

B3 = FE / "experiments/referee_2026_12_07_closeout/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
NEG = FE / "experiments/publication_validation_2026_12_13/residual_2026_12_13/g1_identity_negative/NEGATIVE_CERTIFICATION.csv"
PAIRS = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
PANEL = FE / "tables/results/R-T37_matched_corrected_224_panel.csv"


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def key_of(r: dict[str, str]) -> str:
    return f"{r['vehicle_key']}|{r['od_id']}|{float(r['soc_frac'])}|{r['infra_tag']}"


def main() -> int:
    out = ART / "phase2"
    out.mkdir(parents=True, exist_ok=True)
    panel = rows(PANEL)
    b3 = {r["case_id"]: r for r in rows(B3)}
    neg = {}
    for r in rows(NEG):
        k = r.get("physical_key") or f"{r['vehicle_key']}|{r['od_id']}|{float(r['soc_frac'])}|{r['infra_tag']}"
        # residual keys include payload
        short = f"{r['vehicle_key']}|{r['od_id']}|{float(r['soc_frac'])}|{r['infra_tag']}"
        neg[short] = r
        neg[k] = r
    pairs = rows(PAIRS)
    pair_by_succ = {
        f"{r['vehicle_key']}|{r['od_id']}|{float(r['soc_frac'])}|{r['succ_infra']}": r for r in pairs
    }

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in panel:
        grouped[key_of(r)].append(r)

    index_rows = []
    policy_rows = []
    missing = []
    for k, grp in grouped.items():
        first = grp[0]
        served_vals = {g["operationally_served"] for g in grp}
        if len(served_vals) != 1:
            raise AssertionError(f"inconsistent served flag for {k}")
        payloads = {float(g["payload_kg"]) for g in grp}
        if payloads != {5300.0}:
            raise AssertionError(f"payload not 5300 for {k}: {payloads}")
        for g in grp:
            policy_rows.append(
                {
                    "policy_mission_id": g["mission_id"],
                    "physical_key": k,
                    "vehicle_key": g["vehicle_key"],
                    "od_id": g["od_id"],
                    "soc_frac": g["soc_frac"],
                    "payload_kg": g["payload_kg"],
                    "infra_tag": g["infra_tag"],
                    "installed": g["installed"],
                    "soc_scenario": g.get("soc_scenario"),
                    "operationally_served": g["operationally_served"],
                    "trace_path": g.get("trace_path"),
                }
            )
        served = first["operationally_served"] == "True"
        b3r = b3.get(k)
        negr = neg.get(k)
        evid = None
        evid_path = first.get("trace_path")
        if served:
            if b3r is None:
                missing.append({"key": k, "missing": "B3"})
            else:
                evid = "B3"
                evid_path = b3r["trace_path"]
        else:
            if negr is None:
                missing.append({"key": k, "missing": "NEGATIVE"})
            else:
                evid = "NEGATIVE"
                evid_path = negr.get("trace_path") or evid_path
        unlock = pair_by_succ.get(k)
        index_rows.append(
            {
                "physical_key": k,
                "vehicle_key": first["vehicle_key"],
                "od_id": first["od_id"],
                "soc_frac": float(first["soc_frac"]),
                "payload_kg": float(first["payload_kg"]),
                "infra_tag": first["infra_tag"],
                "n_policy_rows": len(grp),
                "historical_served": served,
                "historical_status": first["status"],
                "historical_objective": first["objective"],
                "historical_min_soc": first["min_soc"],
                "q": first["q"],
                "time_step_min": first["time_step_min"],
                "speed_patch": first["speed_patch"],
                "weather_id": first["weather_id"],
                "soc_min": first["soc_min"],
                "refrigeration_on": first["refrigeration_on"],
                "installed": first["installed"],
                "evidence_family": evid,
                "evidence_path": evid_path,
                "b3_verified_feasible_witness": None if not b3r else b3r.get("verified_feasible_witness"),
                "b3_verified_discrete_feasible": None if not b3r else b3r.get("verified_discrete_feasible"),
                "negative_disposition": None if not negr else negr.get("disposition"),
                "negative_termination": None if not negr else negr.get("termination_reason"),
                "unlock_pair_id": None if not unlock else unlock.get("pair_id"),
            }
        )

    # unlock class reconciliation
    strict_total = sum(1 for r in pairs if r["claim_level"] == "STRICT_INFRA_UNLOCK")
    residual_match = sum(
        1
        for r in pairs
        if r["claim_level"] == "STRICT_INFRA_UNLOCK"
        and r.get("residual_physical_matches_fresh_pred") == "True"
        and r.get("fresh_non_infra_compatible") == "True"
    )
    fresh_only = sum(
        1
        for r in pairs
        if r["claim_level"] == "STRICT_COMMON_PROTOCOL_UNLOCK"
    )
    unresolved = sum(1 for r in pairs if r["claim_level"] == "UNRESOLVED_PAIR")

    def wcsv(path: Path, data: list[dict]) -> None:
        if not data:
            path.write_text("", encoding="utf-8")
            return
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)

    wcsv(out / "panel_index.csv", index_rows)
    wcsv(out / "policy_map.csv", policy_rows)
    summary = {
        "n_policy_rows": len(panel),
        "n_physical_keys": len(index_rows),
        "n_served_historical": sum(1 for r in index_rows if r["historical_served"]),
        "n_negative_historical": sum(1 for r in index_rows if not r["historical_served"]),
        "missing_joins": missing,
        "strict_total": strict_total,
        "strict_residual_identity_match": residual_match,
        "strict_fresh_only": fresh_only,
        "unresolved": unresolved,
        "fc1_n_strict_common_protocol_historical": 0,
        "note": "n_strict_common_protocol=0 is the disjoint residual-mismatch subclass, not seven failed checks.",
    }
    (out / "panel_index_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if missing or len(index_rows) != 136 or len(panel) != 224:
        return 1
    if strict_total != 7 or residual_match + fresh_only + unresolved != 7:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
