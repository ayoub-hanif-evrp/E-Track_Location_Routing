"""PV campaign validators: derive counts from records; fail on silent LIMIT→infeasible."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
PV = ROOT / "results/final_evidence/experiments/publication_validation_2026_12_13"


def test_coverage_recount_two_estimands():
    cov = pd.read_csv(PV / "g2_design_mechanism/COVERAGE_RECOUNT.csv")
    assert list(cov["n_policy_rows_served"]) == [36, 40, 44, 46]
    assert list(cov["n_distinct_keys_served"]) == [20, 24, 26, 27]


def test_seven_unlocks_zero_regressions():
    u = pd.read_csv(PV / "g2_design_mechanism/INFRA_UNLOCKS_PAIRED.csv")
    assert int(u["is_unlock"].sum()) == 7
    assert int(u["is_regression"].sum()) == 0


def test_g1_all_current_infeasible_not_limit():
    n = pd.read_csv(PV / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv")
    assert len(n) == 39
    assert (n["disposition"] == "current_restricted_infeasible").all()
    assert not n["status"].astype(str).str.contains("LIMIT", case=False).any()
    assert (n["hit_limit"].fillna(False).astype(bool) == False).all()  # noqa: E712


def test_paired_unlocks_require_negative_and_b3():
    p = pd.read_csv(PV / "g2_design_mechanism/INFRA_UNLOCKS_CURRENT_PAIRED.csv")
    assert len(p) == 7
    assert bool(p["paired_necessary_charger_claim"].all())
    assert (p["pred_disposition"] == "current_restricted_infeasible").all()
    assert p["succ_b3_verified_feasible_witness"].astype(bool).all()


def test_coverage_bounds_f_n_u():
    import json

    b = json.loads((PV / "g1_identity_negative/COVERAGE_BOUNDS.json").read_text(encoding="utf-8"))
    assert int(b["F_verified_feasible_witness"]) == 97
    assert int(b["N_current_restricted_infeasible"]) == 39
    assert int(b["U_historical_qualified_or_unevaluated_among_39"]) == 0


def test_duplicate_scenario_keys_not_independent_population():
    s = pd.read_csv(PV / "g2_design_mechanism/SCENARIO_TO_KEY.csv")
    assert len(s) == 224
    assert s["physical_key"].nunique() == 136
