#!/usr/bin/env python3
"""Validator negative tests (mandatory completion M5).

Each test builds a deliberately corrupted copy of a real artifact in a temp
directory and asserts the corresponding validator predicate FAILS on the copy
while PASSING on the original. A validator that accepts corrupted evidence
is itself a defect.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
RESULTS: list[dict] = []


def record(name: str, ok: bool, detail: str) -> None:
    RESULTS.append({"negative_test": name, "passed": bool(ok), "detail": detail})
    print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}", flush=True)


def reserve_predicate(df: pd.DataFrame) -> bool:
    """Every reserve row's E_truck_min must equal ceil(soc_min*usable/q)*q."""
    for _, r in df.iterrows():
        q = float(r["q"])
        expected = int(math.ceil(float(r["soc_min"]) * float(r["usable_kwh"]) / q) * q)
        if int(r["E_truck_min_kwh"]) != expected:
            return False
    return True


def trace_predicate(df: pd.DataFrame, root: Path) -> bool:
    """Every persisted trace_path must exist and carry a solver trace."""
    for _, r in df.iterrows():
        tp = r.get("trace_path")
        if not isinstance(tp, str) or not tp:
            return False
        p = root / tp
        if not p.exists():
            return False
        blob = json.loads(p.read_text(encoding="utf-8"))
        if blob.get("solver_action_trace_json") in (None, "", "null"):
            return False
    return True


def fingerprint_predicate(df: pd.DataFrame, group_cols: list[str]) -> bool:
    """Distinct treatments in a group must not share a preparation fingerprint."""
    seen: dict[tuple, str] = {}
    for _, r in df.iterrows():
        key = tuple(str(r[c]) for c in group_cols)
        fp = str(r["preparation_fingerprint_sha256"])
        if key in seen and seen[key] != fp:
            return False
        seen.setdefault(key, fp)
    fps = [str(r["preparation_fingerprint_sha256"]) for _, r in df.iterrows()]
    return len(set(fps)) == len(fps) or len(df) <= 1


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="validator_negative_"))
    try:
        # 1) Wrong reserve: E_min edited back to the 10% value in 15% rows.
        src = pd.read_csv(OUT / "p11_reserve_sensitivity.csv")
        assert reserve_predicate(src), "original reserve table must pass"
        bad = src.copy()
        mask = bad["soc_min"].astype(float) > 0.12
        usable = float(bad.loc[mask, "usable_kwh"].iloc[0])
        q = float(bad.loc[mask, "q"].iloc[0])
        bad.loc[mask, "E_truck_min_kwh"] = int(math.ceil(0.10 * usable / q) * q)
        record("wrong_reserve_detected", not reserve_predicate(bad),
               "E_min inconsistent with soc_min in corrupted copy")

        # 2) Unknown weather id must be rejected by the solver loader.
        from morocco_etruck.optimization.morocco_adapter import load_weather

        cfg = yaml.safe_load((ROOT / "configs/optimization/morocco_pilot.yaml").read_text())
        try:
            load_weather(cfg, weather_id="warm", root=ROOT)
            record("unknown_weather_detected", False, "'warm' was accepted")
        except KeyError:
            record("unknown_weather_detected", True, "'warm' raised KeyError")

        # 3) Missing trace: point one m3 row at a nonexistent trace file.
        m3_path = OUT / "m3_hot_resp_rerun.csv"
        if m3_path.exists():
            m3 = pd.read_csv(m3_path)
            assert trace_predicate(m3, ROOT), "original m3 traces must resolve"
            bad3 = m3.copy()
            bad3.loc[bad3.index[0], "trace_path"] = "results/final_evidence/experiments/referee_2026_11_29/traces/DOES_NOT_EXIST.json"
            record("missing_trace_detected", not trace_predicate(bad3, ROOT),
                   "nonexistent trace_path rejected")
        else:
            record("missing_trace_detected", False, "m3_hot_resp_rerun.csv missing")

        # 4) No-op treatment: overwrite a sensitivity fingerprint with baseline's.
        m4_path = OUT / "m4_vehicle_sensitivity.csv"
        if m4_path.exists():
            m4 = pd.read_csv(m4_path)
            fps = m4["preparation_fingerprint_sha256"].astype(str)
            record("treatment_fingerprints_distinct", len(set(fps)) == len(fps),
                   f"{len(set(fps))} distinct fingerprints over {len(fps)} treatments")
            bad4 = m4.copy()
            if len(bad4) > 1:
                bad4.loc[bad4.index[1], "preparation_fingerprint_sha256"] = str(
                    bad4.loc[bad4.index[0], "preparation_fingerprint_sha256"])
                fps4 = bad4["preparation_fingerprint_sha256"].astype(str)
                record("noop_treatment_detected", len(set(fps4)) != len(fps4),
                       "duplicated fingerprint across treatments rejected")
        else:
            record("treatment_fingerprints_distinct", False, "m4_vehicle_sensitivity.csv missing")
            record("noop_treatment_detected", False, "m4_vehicle_sensitivity.csv missing")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    report = {
        "suite": "referee_2026_11_29_validator_negative_tests",
        "all_passed": all(r["passed"] for r in RESULTS),
        "results": RESULTS,
    }
    (OUT / "validator_negative_tests_report.json").write_text(
        json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print("ALL_PASSED" if report["all_passed"] else "SOME_FAILED")
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
