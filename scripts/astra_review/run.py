#!/usr/bin/env python3
"""ASTRA review CLI."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def run_py(script: str, extra: list[str] | None = None) -> int:
    cmd = [sys.executable, str(HERE / script), *(extra or [])]
    print("+", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=ROOT)


def main() -> int:
    p = argparse.ArgumentParser(description="ASTRA review runner")
    p.add_argument(
        "command",
        choices=["audit", "pilot", "primary", "experiment", "figures", "verify", "all", "case"],
    )
    p.add_argument("--family", default="")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--solve", action="store_true")
    p.add_argument("case_id", nargs="?", default="")
    args = p.parse_args()

    if args.command == "audit":
        rc = 0
        for s in (
            "recount.py",
            "inventory.py",
            "historical_preview.py",
            "audit_grade.py",
            "audit_grade_profiles.py",
            "charge_check.py",
            "panel_index.py",
        ):
            rc = run_py(s) or rc
        return rc
    if args.command == "pilot":
        return run_py("audit_speed.py")
    if args.command == "primary":
        rc = run_py("panel_index.py")
        return run_py("replay_panel.py") or rc
    if args.command == "figures":
        rc = 0
        for script in (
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
        ):
            rc = run_py(script) or rc
        return rc
    if args.command == "verify":
        return run_py("verify_release.py")
    if args.command == "case":
        extra = [args.case_id] if args.case_id else []
        if args.solve:
            extra.append("--solve")
        return run_py("reproduce_case.py", extra)
    if args.command == "experiment":
        mapping = {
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
        }
        script = mapping.get(args.family)
        if not script:
            print("unknown family", args.family)
            return 2
        return run_py(script)
    if args.command == "all":
        for cmd in ("audit", "pilot", "primary"):
            rc = subprocess.call([sys.executable, str(HERE / "run.py"), cmd], cwd=ROOT)
            if rc not in (0, 2) and cmd != "primary":
                return rc
        for fam in ("reserve", "departure", "terrain", "thermal", "portfolio"):
            subprocess.call(
                [sys.executable, str(HERE / "run.py"), "experiment", "--family", fam],
                cwd=ROOT,
            )
        subprocess.call([sys.executable, str(HERE / "run.py"), "figures"], cwd=ROOT)
        return subprocess.call([sys.executable, str(HERE / "run.py"), "verify"], cwd=ROOT)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
