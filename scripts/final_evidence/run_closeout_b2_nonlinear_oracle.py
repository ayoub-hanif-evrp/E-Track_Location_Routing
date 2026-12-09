#!/usr/bin/env python3
"""Phase B2 — run nonlinear independent oracle vs reference/MRLS matrix."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence"), str(ROOT / "tests")]

from morocco_etruck.optimization.independent_oracle_nonlinear import (  # noqa: E402
    solve_oracle_nonlinear,
)
from morocco_etruck.optimization.label_setting import SolverStatus, solve_mrls  # noqa: E402
from morocco_etruck.optimization.reference_solver import solve_reference  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402
from unit.fixtures.b2_nonlinear_adapter import instance_from_spec  # noqa: E402

FIX = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/b2_fixtures"
OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/oracle"


def _status(x) -> str:
    if hasattr(x, "name"):
        return str(x.name)
    return str(x)


def run_case(case_id: str, *, freeze_only: bool = False) -> dict:
    spec = json.loads((FIX / "cases" / f"{case_id}.json").read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    ora = solve_oracle_nonlinear(spec, wait_policy="restricted")
    row = {
        "case_id": case_id,
        "name": spec["name"],
        "apply_charge_taper": bool(spec.get("apply_charge_taper")),
        "has_drive_table": any(a.get("drive_table") for a in spec["arcs"]),
        "oracle_status": ora["status"],
        "oracle_objective": ora["objective"],
        "oracle_arrival_t": ora["arrival_t"],
        "oracle_states": ora["states"],
        "oracle_runtime_s": round(time.perf_counter() - t0, 4),
    }
    if freeze_only or ora["status"] == "UNRESOLVED_LIMIT":
        row["classification"] = "FROZEN" if freeze_only else "LIMIT_NOT_AGREEMENT"
        return row

    inst = instance_from_spec(spec)
    t1 = time.perf_counter()
    ref = solve_reference(inst, max_expansions=200_000, max_seconds=15.0)
    row.update(
        {
            "ref_status": _status(ref.status),
            "ref_objective": ref.objective,
            "ref_arrival_t": None if ref.final_label is None else ref.final_label.t,
            "ref_runtime_s": round(time.perf_counter() - t1, 4),
        }
    )
    t2 = time.perf_counter()
    off = solve_mrls(inst, use_dominance=False, max_expansions=200_000, max_seconds=15.0)
    row.update(
        {
            "mrls_off_status": _status(off.status),
            "mrls_off_objective": off.objective,
            "mrls_off_arrival_t": None if off.final_label is None else off.final_label.t,
            "mrls_off_runtime_s": round(time.perf_counter() - t2, 4),
        }
    )
    t3 = time.perf_counter()
    on = solve_mrls(inst, use_dominance=True, max_expansions=200_000, max_seconds=15.0)
    row.update(
        {
            "mrls_on_status": _status(on.status),
            "mrls_on_objective": on.objective,
            "mrls_on_arrival_t": None if on.final_label is None else on.final_label.t,
            "mrls_on_runtime_s": round(time.perf_counter() - t3, 4),
        }
    )

    # Unsafe diagnostic only for explicit headroom counterexample
    if case_id == "T12":
        unsafe = solve_mrls(
            inst,
            use_dominance=True,
            compare_energy=True,
            diagnostic_mode=True,
            max_expansions=50_000,
            max_seconds=10.0,
        )
        row["unsafe_diag_status"] = _status(unsafe.status)
        row["unsafe_diag_differs"] = _status(unsafe.status) != row["oracle_status"]
    else:
        row["unsafe_diag_status"] = None
        row["unsafe_diag_differs"] = None

    # Witness replay for oracle OPTIMAL
    if ora["status"] == "OPTIMAL" and on.status == SolverStatus.OPTIMAL and on.actions:
        rep = replay_solution(inst, on.actions)
        row["mrls_on_replay_ok"] = bool(rep.ok)
    else:
        row["mrls_on_replay_ok"] = None

    # LIMIT is never agreement. OPTIMAL agreement requires status, objective,
    # arrival-time, and successful MRLS witness replay.
    statuses = [
        row.get(k)
        for k in ("oracle_status", "ref_status", "mrls_off_status", "mrls_on_status")
    ]
    if any(str(s) in {"LIMIT_REACHED", "UNRESOLVED_LIMIT"} for s in statuses):
        row["classification"] = "LIMIT_NOT_AGREEMENT"
        return row
    status_eq = len({str(s) for s in statuses}) == 1
    opt = str(row["oracle_status"]) == "OPTIMAL"
    obj_eq = (not opt) or (
        row["oracle_objective"]
        == row["ref_objective"]
        == row["mrls_off_objective"]
        == row["mrls_on_objective"]
    )
    arr_eq = (not opt) or (
        row["oracle_arrival_t"]
        == row["ref_arrival_t"]
        == row["mrls_off_arrival_t"]
        == row["mrls_on_arrival_t"]
    )
    replay_eq = (not opt) or (row.get("mrls_on_replay_ok") is True)
    row["classification"] = (
        "AGREE" if (status_eq and obj_eq and arr_eq and replay_eq) else "MISMATCH"
    )
    if opt and row.get("mrls_on_replay_ok") is False:
        row["replay_discrepancy"] = True
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze-expected", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()
    inv = json.loads((FIX / "B2_FIXTURE_INVENTORY.json").read_text(encoding="utf-8"))
    cases = [c["case_id"] for c in inv["cases"]]
    if args.limit is not None:
        cases = cases[: int(args.limit)]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for cid in cases:
        print(f"[b2] {cid}", flush=True)
        row = run_case(cid, freeze_only=args.freeze_expected)
        print(f"  -> {row.get('classification')} ora={row['oracle_status']} obj={row['oracle_objective']}", flush=True)
        rows.append(row)
        if args.freeze_expected:
            for item in inv["cases"]:
                if item["case_id"] == cid:
                    item["expected"] = {
                        "status": row["oracle_status"],
                        "objective": row["oracle_objective"],
                        "arrival_t": row["oracle_arrival_t"],
                        "property": item.get("property"),
                    }
    if args.freeze_expected:
        (FIX / "B2_FIXTURE_INVENTORY.json").write_text(
            json.dumps(inv, indent=2) + "\n", encoding="utf-8"
        )
        print("FROZE expected outcomes from independent oracle", flush=True)
        return 0

    import pandas as pd

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "B2_BENCHMARK_RECORDS.csv", index=False, lineterminator="\n")
    n_agree = int((df["classification"] == "AGREE").sum())
    n_mis = int((df["classification"] == "MISMATCH").sum())
    n_lim = int((df["classification"] == "LIMIT_NOT_AGREEMENT").sum())
    t13_bind = None
    if (df["case_id"] == "T13").any() and (df["case_id"] == "T13b").any():
        a13 = float(df.loc[df["case_id"] == "T13", "oracle_arrival_t"].iloc[0])
        a13b = float(df.loc[df["case_id"] == "T13b", "oracle_arrival_t"].iloc[0])
        t13_bind = {
            "t13_arrival": a13,
            "t13b_arrival": a13b,
            "taper_slower_than_constant": bool(a13 > a13b),
            "both_optimal": bool(
                str(df.loc[df["case_id"] == "T13", "oracle_status"].iloc[0]) == "OPTIMAL"
                and str(df.loc[df["case_id"] == "T13b", "oracle_status"].iloc[0])
                == "OPTIMAL"
            ),
        }
    summary = {
        "n_cases": int(len(df)),
        "n_agree": n_agree,
        "n_mismatch": n_mis,
        "n_limit": n_lim,
        "mismatches": df.loc[df["classification"] == "MISMATCH", "case_id"].tolist(),
        "t12_unsafe_differs": (
            bool(df.loc[df["case_id"] == "T12", "unsafe_diag_differs"].iloc[0])
            if (df["case_id"] == "T12").any()
            else None
        ),
        "t13_binding_taper": t13_bind,
    }
    (OUT / "B2_BENCHMARK_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if n_mis == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
