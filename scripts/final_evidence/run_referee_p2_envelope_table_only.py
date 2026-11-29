#!/usr/bin/env python3
"""Write charging envelope family table without long solves."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts/final_evidence")]

from run_referee_p2_envelope_uncertainty import envelope_table  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    env = envelope_table()
    env.to_csv(OUT / "charging_envelope_families.csv", index=False, lineterminator="\n")
    env.to_csv(TAB / "R-T33_charging_envelope_families.csv", index=False, lineterminator="\n")
    print(env[env.vehicle != "factor_grid"][["vehicle", "family", "integrated_minutes", "advertised_minutes"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
