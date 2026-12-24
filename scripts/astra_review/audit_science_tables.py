#!/usr/bin/env python3
"""Read-only scientific reconciliation of existing tables. No solver calls."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import LEGACY_ART, RUN, primary_panel_csv, reserve_flexibility_csv  # noqa: E402


def main() -> int:
    RUN.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(primary_panel_csv())
    balanced_path = RUN / "phase3" / "departure_balanced" / "balanced_panel.csv"
    balanced_current = balanced_path.is_file()
    if not balanced_current:
        balanced_path = LEGACY_ART / "phase3" / "departure_balanced" / "balanced_panel.csv"
    balanced = pd.read_csv(balanced_path)
    keys = ["vehicle_key", "od_id", "soc_frac", "infra_tag"]
    overlap = panel.merge(balanced, on=keys, suffixes=("_p", "_b"))
    disagree = overlap[overlap.disposition_p != overlap.disposition_b]
    port_dir = RUN / "phase3" / "portfolio" if (RUN / "phase3" / "portfolio" / "three_site_comparison.csv").is_file() else LEGACY_ART / "phase3" / "portfolio"
    triples = pd.read_csv(port_dir / "three_site_comparison.csv")
    scores = pd.read_csv(port_dir / "portfolio_scores.csv")
    reserve15_path = RUN / "phase3" / "reserve15" / "reserve15_panel_audited.csv"
    if not reserve15_path.is_file():
        reserve15_path = RUN / "phase3" / "reserve15" / "reserve15_panel.csv"
    reserve15 = pd.read_csv(reserve15_path)
    num_path = RUN / "phase3" / "numerical_panel" / "numerical_panel.csv"
    numerical_current = num_path.is_file()
    if not numerical_current:
        num_path = LEGACY_ART / "phase3" / "numerical_panel" / "numerical_panel.csv"
    numerical = pd.read_csv(num_path)
    therm_path = RUN / "phase3" / "thermal" / "thermal_pairs.csv"
    thermal_current = therm_path.is_file()
    if not thermal_current:
        therm_path = LEGACY_ART / "phase3" / "thermal" / "thermal_pairs.csv"
    thermal_pairs = pd.read_csv(therm_path)
    cool_path = RUN / "phase3" / "thermal_panel" / "cooling_off_pairs.csv"
    if not cool_path.is_file():
        cool_path = LEGACY_ART / "phase3" / "thermal_panel" / "cooling_off_pairs.csv"
    cool = pd.read_csv(cool_path)
    flex_path = reserve_flexibility_csv()
    reserve = pd.read_csv(flex_path) if flex_path is not None else pd.DataFrame()
    delay_path = RUN / "phase3" / "reserve" / "reserve_delay_flexibility.csv"
    bounds_path = RUN / "portfolio_bounds.json"
    bounds = json.loads(bounds_path.read_text(encoding="utf-8")) if bounds_path.is_file() else {}
    r15_counts = reserve15.disposition.value_counts().to_dict() if "disposition" in reserve15.columns else {}
    report = {
        "primary_keys": int(panel.physical_key.nunique()),
        "primary_corrected": panel.disposition.value_counts().to_dict(),
        "primary_geometry": sorted(panel.geometry.dropna().unique().tolist()) if "geometry" in panel.columns else [],
        "balanced_keys": int(balanced.drop_duplicates(keys).shape[0]),
        "balanced_scope": "corrected_geometry" if balanced_current else "previous_geometry_unverified_under_final_brief",
        "common_key_disagreements": int(len(disagree)),
        "disagreement_rows": disagree[keys + ["disposition_p", "disposition_b"]].to_dict("records")
        if len(disagree)
        else [],
        "triples": int(len(triples)),
        "unresolved_triples": int((triples.unresolved_of_34 > 0).sum()),
        "unresolved_triple_upper_bounds": sorted(
            {int(round(float(v) * 34)) for v in triples.loc[triples.unresolved_of_34 > 0, "coverage_hi"]}
        ),
        "unresolved_portfolios": int((scores.unresolved_of_34 > 0).sum()),
        "portfolio_bounds": {
            "unresolved_triples": bounds.get("unresolved_triples"),
            "unresolved_portfolios": bounds.get("unresolved_portfolios"),
            "verified_best_triple": bounds.get("verified_best_triple"),
            "n_tied_at_verified_best": bounds.get("n_tied_at_verified_best"),
            "triple_upper_bounds": bounds.get("triple_upper_bounds"),
        },
        "reserve15_counts": r15_counts,
        "reserve15_reasons": reserve15.reason.value_counts().to_dict() if "reason" in reserve15.columns else {},
        "reserve15_U": reserve15.loc[reserve15.disposition == "U", "physical_key"].tolist()
        if "disposition" in reserve15.columns
        else [],
        "reserve_zero_delay": {
            "n": int(len(reserve)),
            "reach_15pct": int(reserve.reaches_15pct.astype(str).str.lower().isin(["true", "1"]).sum())
            if len(reserve)
            else 0,
            "same_arrival_1s": int((reserve.physical_elapsed_diff_s.astype(float).abs() <= 1.0).sum())
            if len(reserve)
            else 0,
        },
        "reserve_delay_present": delay_path.is_file(),
        "numerical_scope": "corrected_geometry" if numerical_current else "previous_geometry_unverified_under_final_brief",
        "numerical_sensitive": json.loads((RUN / "phase3" / "numerical" / "numerical_sensitive_report.json").read_text(encoding="utf-8"))
        if (RUN / "phase3" / "numerical" / "numerical_sensitive_report.json").is_file()
        else None,
        "numerical_U": numerical.loc[numerical.disposition == "U", "physical_key"].tolist()
        if "disposition" in numerical.columns
        else [],
        "thermal_scope": "corrected_geometry" if thermal_current else "previous_geometry_unverified_under_final_brief",
        "thermal_cohort_categories": thermal_pairs.category.value_counts().to_dict(),
        "cooling_off_panel_categories": cool.category.value_counts().to_dict()
        if "category" in cool.columns
        else {},
        "notes": [
            "Primary panel is the verified corrected-geometry ledger.",
            "15% reserve coverage must be quoted with U bounds after the charge audit.",
            "Balanced, thermal, numerical, terrain and portfolio tables are current only when the versioned corrected table exists.",
            "Targeted corrected-geometry checks: U5 I3 witness is legal under I2 at q=1/t=1; Volvo Rabat-Tangier 80% I0/I1 are F at (1,1) and the same actions fail the (2,2) tractor floor.",
            "Unresolved triples are distinct portfolios, not a count of unresolved local cases.",
        ],
    }
    (RUN / "science_table_audit.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
