#!/usr/bin/env python3
"""Phase E1 — authoritative table successor map, dynamic coverage recount, semantic reconciliation.

Inspects actual closeout/stepwise filenames (no invented aliases). Recomputes coverage
from R-T37 rows; does not assert hard-coded 97/166/224 outcome constants.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLOSEOUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout"
OUT = CLOSEOUT / "phase_e" / "e1"
FE = ROOT / "results/final_evidence"
TAB = FE / "tables" / "results"
REG_PATH = FE / "FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json"
INDEX_PATH = FE / "FINAL_RESEARCH_EVIDENCE_INDEX.md"

PANEL = TAB / "R-T37_matched_corrected_224_panel.csv"
CLAIM = FE / "FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv"

CANONICAL_ROLES = {
    "panel_R_T37": [
        "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv",
        "results/final_evidence/tables/results/R-T37b_corrected_224_coverage.csv",
        "results/final_evidence/experiments/referee_2026_12_03_stepwise/step4/R-T37_energy_semantics_migrated.csv",
    ],
    "B3_declared_infra_certification": [
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/certification/B3_CERTIFICATION_SUMMARY.json",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/certification/B4_CERTIFICATE_DECISION.json",
    ],
    "Step8_served_certification_historical": [
        "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8/STEP8_SERVED_KEY_CERTIFICATION.csv",
        "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8/STEP8_CERTIFY_SUMMARY.json",
    ],
    "C4_matched_terrain": [
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4/C4_MA30_VS_MA90_MATCHED.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4/C4_STORED_MA30_MA90_MATCHED.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4/C4_MATCHED_BOUNDS_SUMMARY.json",
    ],
    "D1_conservative_init": [
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_CONSERVATIVE_SOLVES.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_LEGACY_VS_CONSERVATIVE.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_LEGACY_REFERENCE.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_SUMMARY.json",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_PREDECLARED_KEYS.json",
    ],
    "D2_equal_dispatchable": [
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d2/D2_EQUAL_DISPATCHABLE_SOLVES.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d2/D2_EQUAL_DISPATCHABLE_DESIGN.json",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d2/D2_SUMMARY.json",
    ],
    "D3_cost_claim_scope": [
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3/D3_COST_CLAIM_SCOPE.json",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3/D3_PAIRED_DELTAS.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3/D3_SUMMARY.json",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3/D3_VOLVO50_PAIRED_REUSED_D1.csv",
    ],
    "D4_physical_audit": [
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d4/D4_SOURCE_LEDGER.csv",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d4/D4_CONDITIONAL_LIMITATIONS.json",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d4/D4_PROVENANCE_AUDIT.md",
        "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d4/D4_SUMMARY.json",
    ],
    "claim_ledger": [
        "results/final_evidence/FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv",
    ],
    "operating_margins_R_T44": [
        "results/final_evidence/tables/results/R-T44_operating_margins.csv",
    ],
    "volvo_matched_R_T02b_step8": [
        "results/final_evidence/tables/results/R-T02b_volvo_settat_vs_benguerir_matched_step8.csv",
        "results/final_evidence/tables/results/R-T02b_volvo_settat_vs_benguerir_paired_deltas_step8.csv",
    ],
}


def _sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _truthy(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series.fillna(False)
    return series.astype(str).str.strip().str.lower().isin({"true", "1", "yes"})


def build_successor_map() -> dict[str, Any]:
    roles: dict[str, Any] = {}
    for role, candidates in CANONICAL_ROLES.items():
        entries = []
        for rel in candidates:
            p = ROOT / rel
            entries.append(
                {
                    "path": rel,
                    "exists": p.is_file(),
                    "bytes": p.stat().st_size if p.is_file() else None,
                    "sha256": _sha256(p) if p.is_file() else None,
                }
            )
        roles[role] = {
            "current_paths": [e for e in entries if e["exists"]],
            "missing_candidates": [e["path"] for e in entries if not e["exists"]],
        }
    return {
        "schema": "closeout-e1-table-successor-map-v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "Paths inspected on disk; aliases not invented. R-T37 frozen panel remains historical stored baseline.",
        "roles": roles,
    }


def physical_key(df: pd.DataFrame) -> pd.Series:
    return (
        df["vehicle_key"].astype(str)
        + "|"
        + df["od_id"].astype(str)
        + "|"
        + df["soc_frac"].astype(str)
        + "|"
        + df["payload_kg"].astype(str)
        + "|"
        + df["infra_config_id"].astype(str)
    )


def recompute_coverage(panel: pd.DataFrame) -> dict[str, Any]:
    """Dynamic recount from panel rows — no hard-coded expected outcome constants."""
    df = panel.copy()
    df["_served"] = _truthy(df["operationally_served"])
    df["_pkey"] = physical_key(df)

    n_rows = int(len(df))
    n_keys = int(df["_pkey"].nunique())
    served_rows = df[df["_served"]]
    infeas_rows = df[~df["_served"]]
    n_served_rows = int(len(served_rows))
    n_served_keys = int(served_rows["_pkey"].nunique())
    n_infeas_rows = int(len(infeas_rows))
    n_infeas_keys = int(infeas_rows["_pkey"].nunique())

    # Nesting: for each vehicle×soc_scenario×od, served at lower infra should nest into higher.
    infra_rank = {"I0": 0, "I1": 1, "I2": 2, "I3": 3}
    nesting_regressions: list[dict[str, Any]] = []
    group_cols = ["vehicle_key", "soc_scenario", "od_id"]
    for keys, g in df.groupby(group_cols, dropna=False):
        by_infra = {
            str(infra): bool(served)
            for infra, served in zip(g["infra_tag"].astype(str), g["_served"])
            if str(infra) in infra_rank
        }
        ordered = sorted(by_infra.items(), key=lambda kv: infra_rank[kv[0]])
        prev_served = False
        for infra, served in ordered:
            if prev_served and not served:
                nesting_regressions.append(
                    {
                        "vehicle_key": keys[0],
                        "soc_scenario": keys[1],
                        "od_id": keys[2],
                        "infra_tag": infra,
                        "defect": "served_at_lower_infra_but_not_here",
                    }
                )
            prev_served = prev_served or served

    # Per-OD transitions (I0→I3 served counts)
    per_od: dict[str, Any] = {}
    for od, g in df.groupby("od_id"):
        per_od[str(od)] = {
            "n_rows": int(len(g)),
            "n_served_rows": int(g["_served"].sum()),
            "n_keys": int(g["_pkey"].nunique()),
            "n_served_keys": int(g.loc[g["_served"], "_pkey"].nunique()),
            "by_infra_served_rows": {
                str(infra): int(sub["_served"].sum()) for infra, sub in g.groupby("infra_tag")
            },
        }

    # 14-OD coverage ladder by vehicle × soc_scenario × infra
    coverage_of_14: dict[str, Any] = {}
    od_denom = int(df["od_id"].nunique())
    for (veh, soc, infra), g in df.groupby(["vehicle_key", "soc_scenario", "infra_tag"]):
        key = f"{veh}|{soc}|{infra}"
        coverage_of_14[key] = {
            "n_served_ods": int(g.groupby("od_id")["_served"].any().sum()),
            "n_od_denominator": od_denom,
            "n_rows": int(len(g)),
        }

    # Reserve margin bins from panel min_soc / soc_min when present; prefer R-T44 if available
    reserve_bins: dict[str, Any] = {"source": None, "bins": {}, "notes": []}
    margins_path = TAB / "R-T44_operating_margins.csv"
    if margins_path.is_file():
        m = pd.read_csv(margins_path)
        reserve_bins["source"] = _rel(margins_path)
        if "near_boundary_bin" in m.columns:
            reserve_bins["bins"] = {str(k): int(v) for k, v in m["near_boundary_bin"].value_counts(dropna=False).items()}
        if "reserve_margin_pp" in m.columns:
            served_m = m[_truthy(m["operationally_served"])] if "operationally_served" in m.columns else m
            pp = pd.to_numeric(served_m["reserve_margin_pp"], errors="coerce").dropna()
            reserve_bins["served_reserve_margin_pp"] = {
                "n": int(len(pp)),
                "min": float(pp.min()) if len(pp) else None,
                "median": float(pp.median()) if len(pp) else None,
                "max": float(pp.max()) if len(pp) else None,
            }
            reserve_bins["notes"].append(
                "pp = 100 × (min_soc − soc_min); kWh = margin_fraction × usable capacity; physical vs discrete distinguished in R-T44."
            )
    elif {"min_soc", "soc_min", "usable_kwh"}.issubset(df.columns):
        reserve_bins["source"] = _rel(PANEL)
        served = df[df["_served"]].copy()
        frac = pd.to_numeric(served["min_soc"], errors="coerce") - pd.to_numeric(served["soc_min"], errors="coerce")
        pp = 100.0 * frac
        kwh = frac * pd.to_numeric(served["usable_kwh"], errors="coerce")
        reserve_bins["served_reserve_margin_pp"] = {
            "n": int(pp.notna().sum()),
            "min": float(pp.min()) if pp.notna().any() else None,
            "median": float(pp.median()) if pp.notna().any() else None,
            "max": float(pp.max()) if pp.notna().any() else None,
        }
        reserve_bins["served_reserve_margin_kwh"] = {
            "n": int(kwh.notna().sum()),
            "min": float(kwh.min()) if kwh.notna().any() else None,
            "median": float(kwh.median()) if kwh.notna().any() else None,
            "max": float(kwh.max()) if kwh.notna().any() else None,
        }
        reserve_bins["notes"].append("Computed from panel min_soc/soc_min/usable_kwh; R-T44 preferred when present.")
    else:
        reserve_bins["notes"].append("Reserve margin columns unavailable on panel; R-T44 missing.")

    status_counts = {str(k): int(v) for k, v in df["status"].value_counts(dropna=False).items()}
    cert_counts = (
        {str(k): int(v) for k, v in df["certification_status"].value_counts(dropna=False).items()}
        if "certification_status" in df.columns
        else {}
    )
    energy_counts = (
        {str(k): int(v) for k, v in df["energy_status"].value_counts(dropna=False).items()}
        if "energy_status" in df.columns
        else {}
    )

    return {
        "schema": "closeout-e1-coverage-recounts-v1",
        "panel_path": _rel(PANEL),
        "panel_sha256": _sha256(PANEL),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": "dynamic_row_recount; outcome counts are computed, not hard-coded expectations",
        "n_rows": n_rows,
        "n_distinct_physical_keys": n_keys,
        "n_served_rows": n_served_rows,
        "n_distinct_served_keys": n_served_keys,
        "n_restricted_infeasible_rows": n_infeas_rows,
        "n_distinct_infeasible_keys": n_infeas_keys,
        "n_distinct_ods": od_denom,
        "status_counts": status_counts,
        "certification_status_counts": cert_counts,
        "energy_status_counts": energy_counts,
        "nesting_regressions": nesting_regressions,
        "n_nesting_regressions": len(nesting_regressions),
        "per_od": per_od,
        "coverage_served_of_od_denominator": coverage_of_14,
        "reserve_margin": reserve_bins,
        "inventory_integrity_note": (
            "Experimental inventory integrity (expected design cell count) is checked separately "
            "from these dynamic outcome recounts; do not treat computed served/infeasible counts "
            "as hard-coded acceptance constants."
        ),
        "init_policy_note": (
            "R-T37 frozen panel uses historical production init (legacy_round). "
            "Volvo 50% conservative_floor_q (E_init=236) lives in Phase D1 and must not be mixed "
            "into this stored baseline denominator."
        ),
    }


def write_semantic_reconciliation(recount: dict[str, Any]) -> Path:
    d1_sum = CLOSEOUT / "phase_d/d1/D1_SUMMARY.json"
    d3_scope = CLOSEOUT / "phase_d/d3/D3_COST_CLAIM_SCOPE.json"
    c4_sum = CLOSEOUT / "phase_c/c4/C4_MATCHED_BOUNDS_SUMMARY.json"
    b3_sum = CLOSEOUT / "phase_b/certification/B3_CERTIFICATION_SUMMARY.json"

    d1 = json.loads(d1_sum.read_text(encoding="utf-8")) if d1_sum.is_file() else {}
    d3 = json.loads(d3_scope.read_text(encoding="utf-8")) if d3_scope.is_file() else {}
    c4 = json.loads(c4_sum.read_text(encoding="utf-8")) if c4_sum.is_file() else {}
    b3 = json.loads(b3_sum.read_text(encoding="utf-8")) if b3_sum.is_file() else {}

    lines = [
        "# E1 semantic reconciliation (Phases B–D → authoritative tables)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "",
        "## Dynamic R-T37 recount (computed, not hard-coded)",
        "",
        f"- Panel rows: **{recount['n_rows']}**",
        f"- Distinct physical keys: **{recount['n_distinct_physical_keys']}**",
        f"- Served rows / keys: **{recount['n_served_rows']}** / **{recount['n_distinct_served_keys']}**",
        f"- Infeasible rows / keys: **{recount['n_restricted_infeasible_rows']}** / **{recount['n_distinct_infeasible_keys']}**",
        f"- Nesting regressions: **{recount['n_nesting_regressions']}**",
        f"- Distinct ODs (coverage denominator): **{recount['n_distinct_ods']}**",
        "",
        "Frozen R-T37 remains the stored/pilot baseline under **legacy_round** init. "
        "Do not replace its denominator with conservative_floor_q outcomes.",
        "",
        "## D1 — Conservative init (legacy 238 vs floor 236)",
        "",
        f"- Production default remains `{d1.get('production_default_remains', 'legacy_round')}`.",
        f"- Conservative solves: {d1.get('n_conservative_solved')} / {d1.get('n_predeclared')} "
        f"with E_init unique `{d1.get('conservative_E_init_unique')}`; "
        f"served under floor: {d1.get('n_conservative_served')}.",
        "- Historical Step8 Volvo 50% references used E_init=238 (legacy_round); "
        "conservative_floor_q yields E_init=236. Policies are documented separately "
        "(`D1_LEGACY_REFERENCE.csv` vs `D1_CONSERVATIVE_SOLVES.csv`) and must not be mixed.",
        "",
        "## D3 — Cost claim withdrawal",
        "",
        f"- Init policy for paired Volvo 50% scope: `{d3.get('init_energy_policy')}`.",
        f"- Retained cost role: `{d3.get('retained_cost_role')}`.",
        f"- Optimality reopts launched: {d3.get('optimality_reopts_launched')}.",
        f"- Withdrawn: {', '.join(d3.get('withdrawn_claims') or []) or '(see D3_COST_CLAIM_SCOPE.json)'}.",
        f"- Unlock under floor (Settat): {', '.join((d3.get('pair_summary') or {}).get('unlocked_by_settat') or []) or 'none'}.",
        "- Claim ledger C05/C19/C26 dispositions follow D3 (feasibility preference / withdrawn / out of scope).",
        "",
        "## C08 — Matched terrain (C4)",
        "",
        f"- MA30 vs MA90 denominator (physical keys): "
        f"{(c4.get('product_a_ma30_vs_ma90') or {}).get('denominator_physical_keys')}",
        f"- both_served / ma90_only / neither: "
        f"{(c4.get('product_a_ma30_vs_ma90') or {}).get('counts')}",
        f"- Three-profile intersection verified: "
        f"{(c4.get('product_b_stored_ma30_ma90') or {}).get('n_robust_intersection_verified_three_profile')}",
        "- C08 uses C4 matched tables as current witness; prior Step6 mismatched denominator is superseded.",
        "",
        "## B3 — Declared-infrastructure certification (current witness auth)",
        "",
        f"- Keys: {b3.get('n_keys')}; station_authorization_ok: {b3.get('n_station_authorization_ok')}; "
        f"verified_feasible_witness: {b3.get('n_verified_feasible_witness')}.",
        "- **B3 replaces circular Step8 station authorization** for current witness authority: "
        "verifier uses independently declared infrastructure, not stations read back from the trace.",
        "- Step8 certification retained as **historical/superseded for station-auth**; "
        "panel row status and traces remain the frozen baseline evidence under legacy_round.",
        "",
        "## Families kept separate",
        "",
        "- Stored/pilot baseline (R-T37) ≠ terrain/weather/thermal sensitivity families ≠ D1–D3 policy variants.",
        "- No national coverage, deployment readiness, or outdated optimality claims.",
        "- Energy-only SKIPPED is not False (see panel `energy_status`).",
        "",
    ]
    dest = OUT / "E1_SEMANTIC_RECONCILIATION.md"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return dest


def _path_meta(rel: str) -> dict[str, Any]:
    p = ROOT / rel
    return {
        "path": rel,
        "bytes": p.stat().st_size if p.is_file() else 0,
        "sha256_or_tree": _sha256(p) if p.is_file() else None,
    }


def update_registry() -> None:
    reg = json.loads(REG_PATH.read_text(encoding="utf-8"))
    old_version = reg.get("registry_version")
    reg["registry_version"] = "2026-12-09+phase_e"
    reg["supersedes"] = old_version
    reg["release_status"] = (
        "conditional: Phase E closeout tables/figures in progress; "
        "remote CI and Phase F freeze still required"
    )

    entries: list[dict[str, Any]] = reg.get("entries") or []
    by_id = {e["id"]: e for e in entries}

    # Mark Step8 cert historical/superseded for station-auth; B3 is current.
    if "served_certification_step8" in by_id:
        e = by_id["served_certification_step8"]
        e["status"] = "historical"
        e["role"] = "historical_station_auth"
        e["replaced_by"] = "served_certification_b3_declared_infra"
        e["reason"] = (
            "Superseded for station-authorization witness authority by B3 declared-infra certification. "
            "Retained as historical Step8 artifact; circular trace-derived station auth not current."
        )
        prior = e.get("prior_status")
        e["prior_status"] = f"{prior} -> historical/superseded_station_auth" if prior else "active -> historical"

    # Annotate primary panel with init-policy note (keep active as frozen baseline).
    if "primary_panel_224" in by_id:
        e = by_id["primary_panel_224"]
        e["status"] = "active"
        note = (
            "Frozen historical stored baseline (legacy_round init). "
            "Volvo 50% conservative_floor_q (E_init=236) is Phase D1 sensitivity — not mixed into this denominator."
        )
        if note not in (e.get("reason") or ""):
            e["reason"] = ((e.get("reason") or "") + " | " + note).strip(" |")

    def upsert(entry: dict[str, Any]) -> None:
        eid = entry["id"]
        if eid in by_id:
            by_id[eid].update(entry)
        else:
            entries.append(entry)
            by_id[eid] = entry

    upsert(
        {
            "id": "served_certification_b3_declared_infra",
            "role": "primary",
            "status": "active",
            "paths": [
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/certification/B3_CERTIFICATION_SUMMARY.json"
                ),
            ],
            "protocol": "closeout Phase B3; declared infrastructure authorization; continuous+discrete replay",
            "source_attempt_ids": ["CLOSEOUT-B3"],
            "replaces": "served_certification_step8",
            "replaced_by": None,
            "claim_scope": "Current witness authority for served-key station authorization (declared infra)",
            "reason": "B3 verifier uses declared infrastructure set, not stations parsed from the witness trace.",
            "prior_status": None,
        }
    )
    upsert(
        {
            "id": "closeout_phase_b",
            "role": "closeout",
            "status": "active",
            "paths": [
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/B1_DOMINANCE_SCOPE.md"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/oracle/B2_BENCHMARK_SUMMARY.json"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/certification/B4_CERTIFICATE_DECISION.json"
                ),
            ],
            "protocol": "referee closeout 2026-12-07 Phase B",
            "source_attempt_ids": ["CLOSEOUT-B"],
            "replaces": None,
            "replaced_by": None,
            "claim_scope": "Dominance scope, nonlinear oracle, certificate semantics",
            "reason": "Phase B closeout artifacts",
            "prior_status": None,
        }
    )
    upsert(
        {
            "id": "closeout_phase_c_matched_terrain",
            "role": "closeout",
            "status": "active",
            "paths": [
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4/C4_MA30_VS_MA90_MATCHED.csv"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4/C4_STORED_MA30_MA90_MATCHED.csv"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4/C4_MATCHED_BOUNDS_SUMMARY.json"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c1/C1_GRADE_SUMMARY.json"
                ),
            ],
            "protocol": "closeout Phase C matched terrain / first-failure",
            "source_attempt_ids": ["CLOSEOUT-C"],
            "replaces": "matched_terrain_reopt_step6",
            "replaced_by": None,
            "claim_scope": "C08 matched MA30/MA90 and Agadir first-failure mechanism",
            "reason": "Corrected matched denominators; C1 segment diagnosis for R6",
            "prior_status": None,
        }
    )
    upsert(
        {
            "id": "closeout_phase_d_init_cost_audit",
            "role": "closeout",
            "status": "active",
            "paths": [
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_SUMMARY.json"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d2/D2_SUMMARY.json"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3/D3_COST_CLAIM_SCOPE.json"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d4/D4_PROVENANCE_AUDIT.md"
                ),
            ],
            "protocol": "closeout Phase D; conservative_floor_q optional; legacy_round production default",
            "source_attempt_ids": ["CLOSEOUT-D"],
            "replaces": None,
            "replaced_by": None,
            "claim_scope": "Init policy, equal-dispatchable control, cost withdrawal, provenance limitations",
            "reason": "D1–D4 closeout artifacts; do not mix floor-236 with legacy-238 panel claims",
            "prior_status": None,
        }
    )
    upsert(
        {
            "id": "closeout_phase_e_tables",
            "role": "closeout",
            "status": "active",
            "paths": [
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_e/e1/E1_TABLE_SUCCESSOR_MAP.json"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_e/e1/E1_COVERAGE_RECOUNTS.json"
                ),
                _path_meta(
                    "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_e/e1/E1_SEMANTIC_RECONCILIATION.md"
                ),
            ],
            "protocol": "closeout Phase E1 table reconciliation",
            "source_attempt_ids": ["CLOSEOUT-E1"],
            "replaces": None,
            "replaced_by": None,
            "claim_scope": "Successor map, dynamic coverage recount, B–D semantic reconciliation",
            "reason": "Phase E1 outputs",
            "prior_status": None,
        }
    )

    # Thin pointer successors
    ptr_rt02b = TAB / "R-T02b_volvo_conservative_floor_pointer.csv"
    ptr_rt44 = OUT / "R-T44_margins_reuse_note.csv"
    if ptr_rt02b.is_file():
        upsert(
            {
                "id": "volvo_matched_conservative_floor_pointer",
                "role": "comparison",
                "status": "conditional",
                "paths": [_path_meta(_rel(ptr_rt02b))],
                "protocol": "pointer to D1/D3 under conservative_floor_q; production default remains legacy_round",
                "source_attempt_ids": ["CLOSEOUT-E1", "CLOSEOUT-D1", "CLOSEOUT-D3"],
                "replaces": None,
                "replaced_by": None,
                "claim_scope": "Volvo 50% under floor-236; not a replacement for Step8 legacy-238 R-T02b",
                "reason": "Thin successor pointer; material paired evidence lives in Phase D",
                "prior_status": None,
            }
        )
    if ptr_rt44.is_file():
        upsert(
            {
                "id": "operating_margins_step9_reuse_e1",
                "role": "primary",
                "status": "active",
                "paths": [
                    _path_meta("results/final_evidence/tables/results/R-T44_operating_margins.csv"),
                    _path_meta(_rel(ptr_rt44)),
                ],
                "protocol": "Step9 R-T44 margins reused in Phase E with explicit note",
                "source_attempt_ids": ["EXP-S9", "CLOSEOUT-E1"],
                "replaces": None,
                "replaced_by": None,
                "claim_scope": "Operating margins for frozen R-T37 panel (legacy_round)",
                "reason": "No material margin recomputation required; reuse with init-policy note",
                "prior_status": None,
            }
        )

    reg["entries"] = entries
    REG_PATH.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8", newline="\n")


def update_evidence_index() -> None:
    text = INDEX_PATH.read_text(encoding="utf-8")
    block = (
        "\n## 6. Referee closeout 2026-12-07 (Phases A–E)\n\n"
        "Closeout root: `results/final_evidence/experiments/referee_2026_12_07_closeout/`.\n\n"
        "- Phase A–D checkpoints: `checkpoints/phase_a_checkpoint.md` … `phase_d_checkpoint.md`.\n"
        "- Phase E1 table reconciliation: `phase_e/e1/` "
        "(`E1_TABLE_SUCCESSOR_MAP.json`, `E1_COVERAGE_RECOUNTS.json`, `E1_SEMANTIC_RECONCILIATION.md`).\n"
        "- Phase E2 figures: `phase_e/e2/` (R6 Agadir terrain, R7 matched terrain, R8 math verification).\n"
        "- Phase E3 visual inspection: `phase_e/e3/`.\n"
        "- Current witness station-auth: Phase B3 declared-infra certification "
        "(Step8 cert historical for circular station-auth).\n"
        "- R-T37 remains the frozen stored baseline under `legacy_round`; "
        "conservative_floor_q Volvo 50% evidence is Phase D1/D3.\n"
    )
    if "## 6. Referee closeout 2026-12-07" in text:
        text = re.sub(
            r"\n## 6\. Referee closeout 2026-12-07.*?(?=\n## |\Z)",
            block,
            text,
            flags=re.S,
        )
    else:
        text = text.rstrip() + "\n" + block
    INDEX_PATH.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="\n")


def write_successor_tables() -> list[Path]:
    written: list[Path] = []
    # R-T02b under floor: thin pointer CSV
    ptr = TAB / "R-T02b_volvo_conservative_floor_pointer.csv"
    rows = [
        {
            "role": "volvo_50pct_conservative_floor_q",
            "init_energy_policy": "conservative_floor_q",
            "E_truck_init_kwh": 236,
            "production_default": "legacy_round",
            "primary_evidence": "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_CONSERVATIVE_SOLVES.csv",
            "cost_scope": "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3/D3_COST_CLAIM_SCOPE.json",
            "paired_deltas": "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d3/D3_PAIRED_DELTAS.csv",
            "legacy_238_historical": "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1/D1_LEGACY_REFERENCE.csv",
            "step8_rt02b_legacy_not_replaced": "results/final_evidence/tables/results/R-T02b_volvo_settat_vs_benguerir_matched_step8.csv",
            "note": "Thin pointer only; do not mix floor-236 with legacy-238 Step8 matched table.",
        }
    ]
    pd.DataFrame(rows).to_csv(ptr, index=False, lineterminator="\n")
    written.append(ptr)

    # Also copy pointer under phase_e for packaging locality
    ptr_e = OUT / "R-T02b_volvo_conservative_floor_pointer.csv"
    ptr_e.write_bytes(ptr.read_bytes())
    written.append(ptr_e)

    # R-T44 reuse note
    note = OUT / "R-T44_margins_reuse_note.csv"
    pd.DataFrame(
        [
            {
                "table": "R-T44_operating_margins.csv",
                "path": "results/final_evidence/tables/results/R-T44_operating_margins.csv",
                "status": "reused_valid",
                "panel": "R-T37_matched_corrected_224_panel.csv",
                "init_energy_policy": "legacy_round (panel historical)",
                "note": "Step9 margins still valid for frozen R-T37; no material recomputation in Phase E.",
            }
        ]
    ).to_csv(note, index=False, lineterminator="\n")
    written.append(note)
    return written


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if not PANEL.is_file():
        print(f"REFUSE: missing panel {PANEL}", file=sys.stderr)
        return 2
    if not CLAIM.is_file():
        print(f"REFUSE: missing claim ledger {CLAIM}", file=sys.stderr)
        return 2

    successor = build_successor_map()
    (OUT / "E1_TABLE_SUCCESSOR_MAP.json").write_text(
        json.dumps(successor, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    panel = pd.read_csv(PANEL)
    recount = recompute_coverage(panel)
    (OUT / "E1_COVERAGE_RECOUNTS.json").write_text(
        json.dumps(recount, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    write_semantic_reconciliation(recount)
    write_successor_tables()
    update_registry()
    update_evidence_index()

    # Re-hash E1 artifacts into registry closeout_phase_e_tables after write
    update_registry()

    print(
        "E1 OK "
        f"rows={recount['n_rows']} keys={recount['n_distinct_physical_keys']} "
        f"served_rows={recount['n_served_rows']} served_keys={recount['n_distinct_served_keys']} "
        f"nesting={recount['n_nesting_regressions']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
