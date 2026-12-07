"""Phase B2 — nonlinear independent oracle targeted checks."""
from __future__ import annotations

import json
from pathlib import Path

from morocco_etruck.optimization.independent_oracle_nonlinear import (
    charge_minutes,
    solve_oracle_nonlinear,
    taper_factor,
)
from morocco_etruck.optimization.label_setting import SolverStatus, solve_mrls
from morocco_etruck.optimization.reference_solver import solve_reference

import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests")]
from unit.fixtures.b2_nonlinear_adapter import instance_from_spec  # noqa: E402

FIX = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b/b2_fixtures"


def _load(cid: str) -> dict:
    return json.loads((FIX / "cases" / f"{cid}.json").read_text(encoding="utf-8"))


def test_taper_factor_piecewise_documented():
    assert taper_factor(0.5) == 1.0
    assert abs(taper_factor(0.7) - 0.85) < 1e-9
    assert taper_factor(0.96) == 0.20


def test_taper_slows_high_soc_charge_vs_constant():
    kw = dict(power_kw=300.0, eta=1.0, soc_start=0.85, delta_e_kwh=10.0, usable_kwh=100.0)
    assert charge_minutes(**kw, apply_taper=True) > charge_minutes(**kw, apply_taper=False)


def test_drive_table_soc_successors_differ():
    hi = _load("T02")
    lo = _load("T01")
    assert solve_oracle_nonlinear(hi)["status"] == "INFEASIBLE"
    assert solve_oracle_nonlinear(lo)["status"] == "OPTIMAL"


def test_targeted_agree_with_production_solvers():
    for cid in ("T01", "T03", "T10", "T12"):
        spec = _load(cid)
        ora = solve_oracle_nonlinear(spec)
        inst = instance_from_spec(spec)
        ref = solve_reference(inst, max_expansions=100_000, max_seconds=10.0)
        on = solve_mrls(inst, use_dominance=True, max_expansions=100_000, max_seconds=10.0)
        assert ora["status"] == "OPTIMAL"
        assert ref.status == SolverStatus.OPTIMAL
        assert on.status == SolverStatus.OPTIMAL
        assert ora["objective"] == ref.objective == on.objective


def test_headroom_unsafe_diagnostic_differs():
    spec = _load("T12")
    inst = instance_from_spec(spec)
    unsafe = solve_mrls(
        inst,
        use_dominance=True,
        compare_energy=True,
        diagnostic_mode=True,
        max_expansions=50_000,
    )
    safe = solve_mrls(inst, use_dominance=True, max_expansions=50_000)
    assert unsafe.status == SolverStatus.INFEASIBLE
    assert safe.status == SolverStatus.OPTIMAL
