#!/usr/bin/env python3
"""Independent scientific validators for the final evidence package (Step 10, S10-03).

Recomputes counts, units, certification links, trace digests and figure hashes from
the canonical files. Expected baseline counts come from the Step-1 frozen recount
(BASELINE_RECOUNT.json), not from constants in this file. No desired coverage is hard-coded.

Usage:
  python scripts/final_evidence/validate_final_evidence.py [--root DIR] [--json OUT]

Exit 0: all checks pass. Exit 1: at least one check fails. Exit 2: required input missing.
Read-only: never writes into the evidence tree (only to --json if given).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CAMP = "results/final_evidence/experiments/referee_2026_12_03_stepwise"
CLOSEOUT = "results/final_evidence/experiments/referee_2026_12_07_closeout"
PANEL = "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
MARGINS = "results/final_evidence/tables/results/R-T44_operating_margins.csv"
CATALOG = "results/final_evidence/tables/results/R-T00_figure_table_catalog_step9.csv"
CATALOG_BASE = "results/final_evidence"
# Authoritative certificates: Phase B3 declared-infra (not superseded Step8).
CERT = f"{CLOSEOUT}/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
CERT_SUM = f"{CLOSEOUT}/phase_b/certification/B3_CERTIFICATION_SUMMARY.json"
EXCL = f"{CAMP}/step8/STEP8_VOLVO_I3_EXCLUSION_MECHANISMS.json"
NEST = f"{CAMP}/step8/STEP8_NESTING_REGRESSIONS.csv"
BASE = f"{CAMP}/BASELINE_RECOUNT.json"
B2_SUM = f"{CLOSEOUT}/phase_b/oracle/B2_BENCHMARK_SUMMARY.json"
B2_REC = f"{CLOSEOUT}/phase_b/oracle/B2_BENCHMARK_RECORDS.csv"
C4_SUM = f"{CLOSEOUT}/phase_c/c4/C4_MATCHED_BOUNDS_SUMMARY.json"
D1_SUM = f"{CLOSEOUT}/phase_d/d1/D1_SUMMARY.json"
KEY = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]
KEY_B3 = ["vehicle_key", "od_id", "soc_frac", "infra_tag"]
HOS_COLS = ["duty_scope", "daily_driving_min", "daily_driving_ok", "hos_ok"]
SERVED_TRUE = ["discrete_replay_valid", "physical_replay_valid", "audit_ok", "schedule_valid", "daily_driving_ok", "hos_ok"]


def _bool(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.lower().isin({"true", "1"})


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Ctx:
    def __init__(self, root: Path):
        self.root = root
        self.results: list[dict] = []

    def p(self, rel: str) -> Path:
        return self.root / rel

    def record(self, cid: str, passed: bool, detail: str) -> None:
        self.results.append({"id": cid, "passed": bool(passed), "detail": detail})


def run_checks(root: Path) -> list[dict]:
    ctx = Ctx(root)
    required = [PANEL, MARGINS, CATALOG, CERT, CERT_SUM, EXCL, NEST, BASE]
    missing = [r for r in required if not ctx.p(r).exists()]
    if missing:
        ctx.record("V00_required_inputs", False, f"missing: {missing}")
        return ctx.results

    panel = pd.read_csv(ctx.p(PANEL))
    marg = pd.read_csv(ctx.p(MARGINS))
    cert = pd.read_csv(ctx.p(CERT))
    base = json.loads(ctx.p(BASE).read_text(encoding="utf-8"))
    served = panel[_bool(panel["operationally_served"])]
    unserved = panel[~_bool(panel["operationally_served"])]

    # V01 counts vs frozen baseline (derived, not hard-coded)
    got = {
        "n_rows": len(panel),
        "n_distinct_physical_keys": len(panel[KEY].drop_duplicates()),
        "n_served_rows": len(served),
        "n_distinct_served_keys": len(served[KEY].drop_duplicates()),
        "n_restricted_infeasible_rows": len(unserved),
        "n_distinct_infeasible_keys": len(unserved[KEY].drop_duplicates()),
    }
    diffs = {k: (got[k], base[k]) for k in got if got[k] != base[k]}
    ctx.record("V01_panel_recount_vs_baseline", not diffs, f"got={got}; mismatches={diffs}")

    # V02 served flags all true
    bad_flags = {c: int((~_bool(served[c])).sum()) for c in SERVED_TRUE if c in served.columns}
    absent = [c for c in SERVED_TRUE if c not in served.columns]
    ctx.record(
        "V02_served_audit_flags_true",
        not absent and not any(bad_flags.values()),
        f"failures={bad_flags}; absent_columns={absent}",
    )

    # V03 HOS state columns present (omitted HOS state -> fail)
    absent_hos = [c for c in HOS_COLS if c not in panel.columns]
    ctx.record("V03_hos_state_present", not absent_hos, f"absent={absent_hos}")

    # V04 served keys <-> B3 verified witnesses (infra_tag identity)
    b3_key = KEY_B3 if all(c in cert.columns for c in KEY_B3) else KEY
    panel_key = KEY_B3 if all(c in served.columns for c in KEY_B3) else KEY
    served_keys = set(map(tuple, served[panel_key].astype(str).values))
    if "verified_feasible_witness" in cert.columns:
        cert_pass = cert[_bool(cert["verified_feasible_witness"])]
    else:
        cert_pass = cert[_bool(cert["cert_pass"])] if "cert_pass" in cert.columns else cert
    cert_keys = set(map(tuple, cert_pass[b3_key].astype(str).values))
    ok04 = served_keys == cert_keys and len(cert_pass) == len(cert_keys)
    ctx.record(
        "V04_served_keys_equal_certified_keys",
        ok04,
        f"source=B3 served={len(served_keys)} certified={len(cert_keys)} "
        f"only_served={len(served_keys - cert_keys)} only_cert={len(cert_keys - served_keys)}",
    )

    # V05 B3 certification summary consistent
    summ = json.loads(ctx.p(CERT_SUM).read_text(encoding="utf-8"))
    n_sum = summ.get("n_verified_feasible_witness", summ.get("n_cert_pass"))
    ctx.record(
        "V05_certify_summary_consistent",
        n_sum == len(cert_keys) == len(served_keys),
        f"summary.n_verified={n_sum} distinct_served={len(served_keys)}",
    )

    # V06 trace digests and min SOC against B3 certification
    trace_fail: list[str] = []
    for _, r in cert_pass.iterrows():
        tp = ctx.p(str(r["trace_path"]))
        if not tp.exists():
            trace_fail.append(f"missing:{r['trace_path']}")
            continue
        if "trace_sha256" in r and pd.notna(r.get("trace_sha256")):
            if _sha256(tp) != str(r["trace_sha256"]):
                trace_fail.append(f"digest:{r['trace_path']}")
                continue
        try:
            t = json.loads(tp.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            trace_fail.append(f"unparseable:{r['trace_path']}")
            continue
        panel_min = r.get("panel_min_soc", r.get("replay_min_soc"))
        if panel_min is not None and str(panel_min) not in {"", "nan"}:
            if abs(float(t.get("min_soc", np.nan)) - float(panel_min)) > 1e-9:
                trace_fail.append(f"min_soc:{r['trace_path']}")
    ctx.record(
        "V06_trace_digest_and_min_soc",
        not trace_fail,
        f"checked={len(cert_pass)} failures={trace_fail[:5]}{' ...' if len(trace_fail) > 5 else ''}",
    )

    # V07 served min SOC >= reserve; margin units (pp = 100 x fraction); kWh = fraction x usable
    m_served = marg[_bool(marg["operationally_served"])]
    m_unserved = marg[~_bool(marg["operationally_served"])]
    below = m_served[m_served["min_soc"].astype(float) < m_served["soc_min_reserve_frac"].astype(float) - 1e-9]
    ctx.record("V07_served_min_soc_at_or_above_reserve", below.empty, f"violations={len(below)}")

    pp_err = (m_served["reserve_margin_pp"].astype(float) - 100.0 * m_served["reserve_margin_fraction"].astype(float)).abs()
    ctx.record(
        "V08_margin_pp_equals_100x_fraction",
        bool((pp_err <= 1e-6).all()) and len(m_served) > 0,
        f"served_rows={len(m_served)} max_abs_err={float(pp_err.max()) if len(pp_err) else 'na'}",
    )
    kwh_err = (m_served["reserve_margin_kwh"].astype(float) - m_served["reserve_margin_fraction"].astype(float) * m_served["usable_kwh"].astype(float)).abs()
    ctx.record(
        "V09_margin_kwh_equals_fraction_x_usable",
        bool((kwh_err <= 1e-6).all()),
        f"max_abs_err={float(kwh_err.max()) if len(kwh_err) else 'na'}",
    )
    unserved_margin = m_unserved["reserve_margin_pp"]
    ctx.record(
        "V10_unserved_margin_not_zero_placeholder",
        bool(unserved_margin.isna().all()),
        f"unserved_rows={len(m_unserved)} non_nan={int(unserved_margin.notna().sum())}",
    )

    # V11 SKIPPED energy is never read as infeasible
    skipped_cert_energy = panel[(panel.get("energy_status", pd.Series(dtype=str)).astype(str) == "SKIPPED")
                                & panel.get("certification_status", pd.Series(dtype=str)).astype(str).str.contains("energy", case=False)]
    excl = json.loads(ctx.p(EXCL).read_text(encoding="utf-8"))
    excl_bad = [e for e in excl if e.get("energy_status") == "SKIPPED" and "energy" in str(e.get("mechanism", "")).lower()]
    legacy_false = int(((panel.get("energy_status", pd.Series(dtype=str)).astype(str) == "SKIPPED")
                        & (~_bool(panel.get("energy_feasible", pd.Series(dtype=str))))).sum())
    ctx.record(
        "V11_skipped_energy_not_infeasible",
        skipped_cert_energy.empty and not excl_bad,
        f"skipped_rows_with_energy_cert={len(skipped_cert_energy)} exclusion_energy_mechanisms={len(excl_bad)} "
        f"[info: legacy energy_feasible=False on SKIPPED rows in R-T37 = {legacy_false}, not used for claims]",
    )

    # V12 no nesting regressions
    try:
        nest = pd.read_csv(ctx.p(NEST))
    except pd.errors.EmptyDataError:  # file holds only a newline: zero rows, no header
        nest = pd.DataFrame()
    ctx.record("V12_nesting_regressions_zero", len(nest) == 0, f"rows={len(nest)}")

    # V13 every served row has its trace on disk
    absent_tr = [t for t in m_served["trace_path"].astype(str) if not ctx.p(t).exists()]
    ctx.record("V13_served_trace_paths_exist", not absent_tr, f"absent={len(absent_tr)}")

    # V15 one protocol across the primary panel (mixed protocol / no-op treatment -> fail)
    proto_cols = ["q", "time_step_min", "speed_patch", "apply_taper", "refrigeration_on", "weather_id", "soc_min"]
    mixed = {c: panel[c].astype(str).nunique() for c in proto_cols if c in panel.columns and panel[c].astype(str).nunique() != 1}
    absent_p = [c for c in proto_cols if c not in panel.columns]
    ctx.record(
        "V15_single_protocol_across_panel",
        not mixed and not absent_p,
        f"mixed_columns={mixed} absent={absent_p}",
    )

    # V14 figure/table catalog: present and hash-fresh (stale figure -> fail)
    cat = pd.read_csv(ctx.p(CATALOG))
    stale, missing_f = [], []
    for _, r in cat.iterrows():
        fp = ctx.root / CATALOG_BASE / str(r["path"])
        if not fp.exists():
            missing_f.append(str(r["path"]))
        elif _sha256(fp) != str(r["sha256"]):
            stale.append(str(r["path"]))
    ctx.record(
        "V14_catalog_figures_present_and_hash_fresh",
        not stale and not missing_f,
        f"entries={len(cat)} missing={missing_f} stale={stale}",
    )

    # V16: incomplete-provenance rows must not be marked authoritative.
    # Primary scan: current B3; Step8 retained as historical auxiliary only.
    quarantine_violations: list[str] = []
    for name, rel in (
        ("B3_SERVED_KEY_CERTIFICATION", CERT),
        (
            "STEP8_SERVED_KEY_CERTIFICATION_HISTORICAL",
            f"{CAMP}/step8/STEP8_SERVED_KEY_CERTIFICATION.csv",
        ),
        (
            "STEP6_RESERVE_FIRST_FAILURE",
            f"{CAMP}/step6/STEP6_RESERVE_FIRST_FAILURE.csv",
        ),
    ):
        fp = ctx.root / rel
        if not fp.exists():
            continue
        df = pd.read_csv(fp)
        if "authoritative_admission" not in df.columns and "provenance_status" not in df.columns:
            continue
        for _, row in df.iterrows():
            admitted = row.get("authoritative_admission")
            status = str(row.get("provenance_status") or "")
            is_admitted = admitted is True or str(admitted).lower() == "true"
            if is_admitted and status.startswith("incomplete"):
                quarantine_violations.append(f"{name}:{row.get('case_id')}")
            rid = row.get("run_identity_sha256")
            missing_id = rid is None or (isinstance(rid, float) and rid != rid) or str(rid) in {
                "",
                "nan",
            }
            if is_admitted and missing_id:
                quarantine_violations.append(f"{name}:missing_identity:{row.get('case_id')}")
    ctx.record(
        "V16_incomplete_provenance_not_authoritatively_admitted",
        not quarantine_violations,
        f"violations={quarantine_violations[:20]}",
    )

    # V17: B2 oracle agreement requires replay; LIMIT never AGREE
    if ctx.p(B2_SUM).exists() and ctx.p(B2_REC).exists():
        b2s = json.loads(ctx.p(B2_SUM).read_text(encoding="utf-8"))
        b2 = pd.read_csv(ctx.p(B2_REC))
        n_mis = int((b2["classification"] == "MISMATCH").sum()) if "classification" in b2.columns else -1
        bad_lim = int(
            (
                (b2["classification"] == "AGREE")
                & b2.filter(regex="status").astype(str).apply(
                    lambda s: s.str.contains("LIMIT", na=False).any(), axis=1
                )
            ).sum()
        ) if "classification" in b2.columns else -1
        bad_rep = 0
        if "mrls_on_replay_ok" in b2.columns and "classification" in b2.columns:
            opt = b2["oracle_status"].astype(str) == "OPTIMAL"
            bad_rep = int(
                ((b2["classification"] == "AGREE") & opt & (b2["mrls_on_replay_ok"] == False)).sum()  # noqa: E712
            )
        ok17 = n_mis == 0 and bad_lim == 0 and bad_rep == 0 and int(b2s.get("n_mismatch", 0)) == 0
        ctx.record(
            "V17_b2_oracle_agree_requires_replay",
            ok17,
            f"n={len(b2)} mismatch={n_mis} limit_as_agree={bad_lim} agree_without_replay={bad_rep}",
        )
    else:
        ctx.record("V17_b2_oracle_agree_requires_replay", False, "missing B2 summary/records")

    # V18: C4 three-profile matching present and fail-closed summary fields
    if ctx.p(C4_SUM).exists():
        c4 = json.loads(ctx.p(C4_SUM).read_text(encoding="utf-8"))
        pb = c4.get("product_b_stored_ma30_ma90") or {}
        ok18 = (
            "n_fully_matched_three_profile" in pb
            and "n_robust_intersection_verified_three_profile" in pb
            and "matching_identity" in c4
        )
        ctx.record(
            "V18_c4_matched_identity_present",
            ok18,
            f"fully_matched={pb.get('n_fully_matched_three_profile')} "
            f"intersection={pb.get('n_robust_intersection_verified_three_profile')}",
        )
    else:
        ctx.record("V18_c4_matched_identity_present", False, "missing C4 summary")

    # V19: D1 conservative init evidence present
    if ctx.p(D1_SUM).exists():
        d1 = json.loads(ctx.p(D1_SUM).read_text(encoding="utf-8"))
        ok19 = bool(d1) and (
            "n_conservative_solves" in d1
            or "n_conservative_solved" in d1
            or "n_cells" in d1
            or "e_init_unique" in d1
            or "conservative_E_init_unique" in d1
            or "n_ok" in d1
        )
        ctx.record("V19_d1_conservative_init_present", ok19, f"keys={sorted(d1.keys())[:12]}")
    else:
        ctx.record("V19_d1_conservative_init_present", False, "missing D1 summary")

    # V20: B3 independent HOS clocks persisted (no getattr-default certificate)
    hos_clock_cols = [
        "hos_audit_ok_current",
        "hos_continuous_drive_max_min",
        "hos_daily_driving_min",
        "hos_daily_driving_ok",
    ]
    absent_clock = [c for c in hos_clock_cols if c not in cert.columns]
    if absent_clock:
        ctx.record("V20_b3_hos_clocks_persisted", False, f"absent={absent_clock}")
    else:
        verified = cert[_bool(cert["verified_feasible_witness"])] if "verified_feasible_witness" in cert.columns else cert
        miss_clock = int(
            verified["hos_continuous_drive_max_min"].isna().sum()
            + verified["hos_daily_driving_min"].isna().sum()
        )
        bad_hos = int((~_bool(verified["hos_audit_ok_current"])).sum()) if len(verified) else 0
        ok20 = miss_clock == 0 and bad_hos == 0 and len(verified) > 0
        ctx.record(
            "V20_b3_hos_clocks_persisted",
            ok20,
            f"verified={len(verified)} missing_clock_cells={miss_clock} hos_fail={bad_hos}",
        )

    # V21: T13 binding taper vs constant twin
    if ctx.p(B2_SUM).exists():
        b2s = json.loads(ctx.p(B2_SUM).read_text(encoding="utf-8"))
        bind = b2s.get("t13_binding_taper") or {}
        ok21 = bool(bind.get("both_optimal")) and bool(bind.get("taper_slower_than_constant"))
        ctx.record("V21_t13_binding_taper", ok21, f"bind={bind}")
    else:
        ctx.record("V21_t13_binding_taper", False, "missing B2 summary")

    return ctx.results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()
    try:
        results = run_checks(args.root)
    except Exception as exc:  # noqa: BLE001
        print(f"validator error: {type(exc).__name__}: {exc}")
        return 2
    n_fail = sum(1 for r in results if not r["passed"])
    report = {"root": str(args.root), "n_checks": len(results), "n_failed": n_fail, "checks": results}
    print(json.dumps(report, indent=2))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    if any(r["id"] == "V00_required_inputs" for r in results):
        return 2
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
