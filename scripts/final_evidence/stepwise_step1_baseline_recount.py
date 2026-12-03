#!/usr/bin/env python3
"""Step 1 (referee 2026-12-03 stepwise): independent baseline recount.

Recomputes every pinned baseline observation from R-T37 source rows (never
from published aggregates), records protocol facts from data + code, hashes
pinned inputs, and checks trace availability. Read-only w.r.t. evidence:
writes only into the stepwise campaign directory.
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
CAMP = FE / "experiments/referee_2026_12_03_stepwise"
TAB = FE / "tables/results"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main() -> int:
    CAMP.mkdir(parents=True, exist_ok=True)
    (CAMP / "checkpoints").mkdir(exist_ok=True)
    d = pd.read_csv(TAB / "R-T37_matched_corrected_224_panel.csv")
    out: dict = {}

    # --- core counts ---
    out["n_rows"] = len(d)
    phys_cols = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]
    d["_physkey"] = d[phys_cols].astype(str).agg("|".join, axis=1)
    out["n_distinct_physical_keys"] = int(d["_physkey"].nunique())
    served = d[d["operationally_served"] == True]  # noqa: E712
    out["n_served_rows"] = len(served)
    out["n_distinct_served_keys"] = int(served["_physkey"].nunique())
    infeas = d[d["certification_status"] == "restricted_discrete_infeasible"]
    out["n_restricted_infeasible_rows"] = len(infeas)
    out["n_distinct_infeasible_keys"] = int(infeas["_physkey"].nunique())
    out["certification_status_counts"] = d["certification_status"].value_counts().to_dict()
    out["solver_status_counts"] = d["solver_status"].value_counts().to_dict()
    out["n_limit_rows"] = int((d["solver_status"] == "LIMIT_REACHED").sum())
    out["n_replay_failed_rows"] = int((d["certification_status"] == "replay_failed").sum())
    out["n_input_failed_rows"] = int((d["certification_status"] == "input_failed").sum())
    out["error_nonempty"] = int(d["error"].notna().sum()) if "error" in d else None

    # --- successful-row audit flags ---
    flags = ["discrete_replay_valid", "physical_replay_valid", "audit_ok",
             "schedule_valid", "daily_driving_ok", "speed_policy_ok"]
    out["served_flag_failures"] = {f: int((served[f] != True).sum()) for f in flags}  # noqa: E712

    # --- distinct served min SOC distribution ---
    sk = served.drop_duplicates("_physkey")
    ms = sk["min_soc"].astype(float)
    out["distinct_served_min_soc_below_12pct"] = int((ms < 0.12).sum())
    out["distinct_served_min_soc_below_15pct"] = int((ms < 0.15).sum())
    out["distinct_served_min_soc_lowest"] = float(ms.min())
    out["distinct_served_min_soc_lowest_key"] = str(
        sk.loc[ms.idxmin(), "_physkey"])

    # --- nesting: served under Ik implies served under Ik+1 ---
    ladder = ["I0_none", "I1_benguerir_ca", "I2_benguerir_larache",
              "I3_benguerir_ca_larache_benguerir_ac"]
    rank = {k: i for i, k in enumerate(ladder)}
    regressions = []
    for key, sub in d.groupby(["vehicle_key", "od_id", "soc_frac"]):
        s = {r.infra_config_id: bool(r.operationally_served) for r in sub.itertuples()}
        seq = [s.get(k, False) for k in ladder]
        for a, b in zip(seq[:-1], seq[1:]):
            if a and not b:
                regressions.append({"key": str(key), "served_seq_I0_I3": seq})
    out["nesting_regressions"] = regressions

    # --- traces for distinct served keys ---
    missing_trace = []
    for r in sk.itertuples():
        tp = getattr(r, "trace_path", None)
        if not isinstance(tp, str) or not (ROOT / tp).exists():
            missing_trace.append({"key": r._physkey, "trace_path": str(tp)})
    out["distinct_served_trace_paths_ok"] = int(len(sk) - len(missing_trace))
    out["missing_traces"] = missing_trace

    # --- coverage table (rows served / 14) ---
    cov = {}
    for (vk, reg), sub in d.groupby(["vehicle_key", "soc_scenario"]):
        cov[f"{vk}|{reg}"] = {}
        for infra in ladder:
            s = sub[sub["infra_config_id"] == infra]
            cov[f"{vk}|{reg}"][infra] = {
                "served": int(s["operationally_served"].sum()), "denominator": len(s)}
    out["coverage_served_of_14"] = cov
    t37b = pd.read_csv(TAB / "R-T37b_corrected_224_coverage.csv")
    out["r_t37b_rows"] = t37b.to_dict(orient="records")

    # --- shared-SOC registries ---
    piv = (d.drop_duplicates(["vehicle_key", "od_id", "soc_scenario"])
           .pivot_table(index="od_id", columns="soc_scenario", values="soc_frac", aggfunc="first"))
    shared = piv[piv["stressed_mixed"] == piv["common_soc_80"]]
    out["ods_with_identical_soc_across_registries"] = sorted(shared.index.tolist())
    out["stressed_soc_by_od"] = (d[d["soc_scenario"] == "stressed_mixed"]
                                  .drop_duplicates("od_id").set_index("od_id")["soc_frac"].to_dict())

    # --- protocol facts from data ---
    proto = {}
    for c in ["payload_kg", "q", "time_step_min", "weather_id", "soc_min",
              "eval_max_seconds", "hos_rounding", "deadline_wall_h"]:
        proto[c] = sorted(str(x) for x in d[c].dropna().unique())
    for c in ["refrigeration_on", "speed_patch", "apply_taper", "weather_assumed", "include_energy_only"]:
        proto[c] = sorted(str(x) for x in d[c].dropna().unique())
    out["protocol_values_in_panel"] = proto
    out["energy_status_values"] = d["energy_status"].value_counts().to_dict()
    out["energy_feasible_true_rows"] = int((d["energy_feasible"] == True).sum())  # noqa: E712

    # --- R-T34 margin-unit observation (Step 4 item, recorded not fixed) ---
    r34 = pd.read_csv(TAB / "R-T34_reserve_sensitivity.csv")
    obs = []
    if "reserve_margin_pp" in r34.columns:
        for r in r34.itertuples():
            if pd.notna(getattr(r, "min_soc", None)) and pd.notna(r.reserve_margin_pp):
                frac = float(r.min_soc) - float(r.soc_min)
                obs.append({
                    "vehicle_key": r.vehicle_key, "od_id": r.od_id, "soc_min": float(r.soc_min),
                    "min_soc": float(r.min_soc), "recorded_reserve_margin_pp": float(r.reserve_margin_pp),
                    "correct_pp": 100.0 * frac, "correct_fraction": frac,
                    "correct_kwh_at_usable": frac * float(r.usable_kwh),
                    "recorded_equals_fraction_not_pp": bool(math.isclose(float(r.reserve_margin_pp), frac, rel_tol=1e-3)),
                })
    out["r34_margin_unit_observations"] = obs

    # --- pinned source hashes ---
    pinned = [
        "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv",
        "results/final_evidence/tables/results/R-T37b_corrected_224_coverage.csv",
        "results/final_evidence/experiments/referee_2026_11_29/FINAL_TECHNICAL_REPORT.md",
        "results/final_evidence/experiments/referee_2026_11_29/AUTHORITATIVE_SOURCE_REGISTRY.json",
        "results/final_evidence/experiments/referee_2026_11_29/REFEREE_ISSUE_RESOLUTION_MATRIX.md",
        "results/final_evidence/manifests/release_manifest_sha256.json",
        "data/processed/multiroute/decision_graph.json",
        "configs/energy/pilot_scenarios.yaml",
        "configs/energy/pilot_scenarios_expanded.yaml",
    ]
    out["pinned_file_sha256"] = {p: sha256(ROOT / p) for p in pinned if (ROOT / p).exists()}

    # --- environment / repo state ---
    out["git_head"] = git("rev-parse", "HEAD")
    out["git_status_porcelain"] = git("status", "--porcelain")
    out["python"] = sys.version.split()[0]
    out["platform"] = platform.platform()
    out["hardware"] = {"cpu": "13th Gen Intel(R) Core(TM) i7-13700",
                       "logical_cpus": 24, "ram_gb": 15.7, "workers": 1}
    import importlib.metadata as md
    out["package_versions"] = {p: md.version(p) for p in
                               ["numpy", "pandas", "shapely", "networkx", "pyyaml", "rasterio", "matplotlib", "pytest"]}

    (CAMP / "BASELINE_RECOUNT.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in (
        "n_rows", "n_distinct_physical_keys", "n_served_rows", "n_distinct_served_keys",
        "n_restricted_infeasible_rows", "n_distinct_infeasible_keys", "n_limit_rows",
        "distinct_served_min_soc_below_12pct", "distinct_served_min_soc_below_15pct",
        "distinct_served_min_soc_lowest", "distinct_served_trace_paths_ok")}, indent=1))
    print("coverage:", json.dumps(cov))
    print("nesting regressions:", regressions)
    print("shared-SOC ODs:", out["ods_with_identical_soc_across_registries"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
