#!/usr/bin/env python3
"""ASTRA review CLI."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

_SCRIPTS = str(Path(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

# 0 = complete, 2 = legitimate unresolved rows, anything else is a failed stage.
UNRESOLVED_RC = 2


RESUME_SCRIPTS = {"fixture_stage.py"}


def extra_for(script: str, extra: list[str] | None = None) -> list[str]:
    flags = list(extra or [])
    if "--resume" in flags and script not in RESUME_SCRIPTS:
        flags = [flag for flag in flags if flag != "--resume"]
    return flags


def run_py(script: str, extra: list[str] | None = None) -> int:
    cmd = [sys.executable, str(HERE / script), *extra_for(script, extra)]
    print("+", " ".join(cmd), flush=True)
    rc = subprocess.call(cmd, cwd=ROOT)
    if rc == UNRESOLVED_RC:
        print(f"stage_unresolved {script} rc={rc}", flush=True)
    elif rc != 0:
        print(f"stage_failed {script} rc={rc}", flush=True)
    return rc


def run_chain(steps: list[tuple[str, list[str] | None]]) -> int:
    unresolved = False
    for script, extra in steps:
        rc = run_py(script, extra)
        if rc == UNRESOLVED_RC:
            unresolved = True
            continue
        if rc != 0:
            return rc
    return UNRESOLVED_RC if unresolved else 0


EXPERIMENT_MAP = {
    "reserve": "experiment_reserve.py",
    "reserve_delay": "experiment_reserve_delay.py",
    "departure": "experiment_departure.py",
    "terrain": "experiment_terrain.py",
    "thermal": "experiment_thermal.py",
    "portfolio": "experiment_portfolio.py",
    "numerical": "experiment_numerical.py",
    "ablation": "experiment_ablation.py",
    "hos_audit": "audit_primary_hos.py",
    "derate": "experiment_charge_derate.py",
    "micros": "extract_unlock_micros.py",
    "weather": "audit_weather_thermal.py",
    "prior": "audit_prior_studies.py",
    "charge_mfr": "audit_charge_manufacturer.py",
    "exact_departure": "audit_exact_departure.py",
    "speed_modes": "audit_speed_modes.py",
    "portfolio_ranks": "experiment_portfolio_ranks.py",
    "portfolio_escalate": "experiment_portfolio_escalate.py",
    "portfolio_terrain": "experiment_portfolio_terrain.py",
    "ablation_remainder": "experiment_ablation_remainder.py",
    "thermal_panel": "experiment_thermal_panel.py",
    "prior_remainder": "audit_prior_remainder.py",
    "departure_balanced": "experiment_departure_balanced.py",
    "numerical_panel": "experiment_numerical_panel.py",
    "synthetic_thermal": "experiment_synthetic_thermal.py",
    "reserve_15": "experiment_reserve_15.py",
    "agadir": "extract_agadir_power.py",
}

ALL_FAMILIES = [
    "reserve",
    "reserve_15",
    "reserve_delay",
    "departure",
    "departure_balanced",
    "terrain",
    "thermal",
    "thermal_panel",
    "numerical",
    "numerical_panel",
    "ablation",
    "ablation_remainder",
    "portfolio",
    "portfolio_ranks",
    "portfolio_terrain",
    "micros",
    "agadir",
    "hos_audit",
    "derate",
    "speed_modes",
    "synthetic_thermal",
]

FIGURE_SCRIPTS = (
    "build_figures.py",
    "build_a01.py",
    "build_a04.py",
    "build_a05.py",
    "build_a06.py",
    "build_a07.py",
    "build_s01.py",
    "build_s02.py",
    "build_s03.py",
    "build_s04.py",
    "build_s05.py",
    "build_s06.py",
    "build_s07.py",
    "build_s08.py",
    "make_gray_previews.py",
    "write_figure_qa.py",
)


def _child(command: list[str]) -> int:
    print("+", " ".join(command), flush=True)
    rc = subprocess.call(command, cwd=ROOT)
    if rc == UNRESOLVED_RC:
        print(f"stage_unresolved {command[-1] if command else ''} rc={rc}", flush=True)
    elif rc != 0:
        print(f"stage_failed rc={rc}", flush=True)
    return rc


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="ASTRA review runner")
    p.add_argument(
        "command",
        choices=["audit", "pilot", "primary", "experiment", "figures", "verify", "all", "case", "fixture"],
    )
    p.add_argument("--family", default="")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--solve", action="store_true")
    p.add_argument("case_id", nargs="?", default="")
    args = p.parse_args(argv)
    resume_flag = ["--resume"] if args.resume else []

    if args.command == "fixture":
        return run_chain(
            [
                ("fixture_stage.py", ["ok", *resume_flag]),
                ("fixture_stage.py", ["unresolved", *resume_flag]),
                ("fixture_stage.py", ["ok", *resume_flag]),
            ]
        )
    if args.command == "audit":
        return run_chain(
            [
                ("recount.py", None),
                ("inventory.py", None),
                ("historical_preview.py", None),
                ("audit_grade.py", None),
                ("audit_grade_profiles.py", None),
                ("compare_geometry_segment.py", None),
                ("charge_check.py", None),
                ("panel_index.py", None),
                ("audit_negatives.py", None),
                ("audit_ledger.py", None),
            ]
        )
    if args.command == "pilot":
        return run_py("audit_speed.py")
    if args.command == "primary":
        rc = run_py("panel_index.py")
        if rc not in (0, UNRESOLVED_RC):
            return rc
        rc2 = run_py("replay_panel.py", resume_flag)
        if rc2 not in (0, UNRESOLVED_RC):
            return rc2
        rc3 = run_py("solve_unresolved_primary.py", resume_flag)
        if rc3 not in (0, UNRESOLVED_RC):
            return rc3
        return UNRESOLVED_RC if UNRESOLVED_RC in (rc, rc2, rc3) else 0
    if args.command == "figures":
        return run_chain([(script, None) for script in FIGURE_SCRIPTS])
    if args.command == "verify":
        return run_py("verify_release.py")
    if args.command == "case":
        extra = [args.case_id] if args.case_id else []
        if args.solve:
            extra.append("--solve")
        return run_py("reproduce_case.py", extra)
    if args.command == "experiment":
        script = EXPERIMENT_MAP.get(args.family)
        if not script:
            print("unknown family", args.family)
            return 1
        return run_py(script, resume_flag)
    if args.command == "all":
        unresolved = False
        for cmd in ("audit", "pilot", "primary"):
            rc = _child([sys.executable, str(HERE / "run.py"), cmd, *resume_flag])
            if rc == UNRESOLVED_RC:
                unresolved = True
            elif rc != 0:
                return rc
        for fam in ALL_FAMILIES:
            rc = run_py(EXPERIMENT_MAP[fam], resume_flag)
            if rc == UNRESOLVED_RC:
                unresolved = True
            elif rc != 0:
                return rc
        rc = _child([sys.executable, str(HERE / "run.py"), "figures"])
        if rc not in (0, UNRESOLVED_RC):
            return rc
        if rc == UNRESOLVED_RC:
            unresolved = True
        rc = run_py("build_release.py")
        if rc not in (0, UNRESOLVED_RC):
            return rc
        if rc == UNRESOLVED_RC:
            unresolved = True
        rc = _child([sys.executable, str(HERE / "run.py"), "verify"])
        if rc not in (0, UNRESOLVED_RC):
            return rc
        if rc == UNRESOLVED_RC:
            unresolved = True
        return UNRESOLVED_RC if unresolved else 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
