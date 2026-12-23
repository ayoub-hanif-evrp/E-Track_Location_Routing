"""ASTRA historical recount and representation checks."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_recount_script_matches_snapshot():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/astra_review/recount.py")],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    out = proc.stdout
    assert "224 136 50" in out
    assert "I0 20 34" in out
    assert "I3 27 34" in out
    assert "hashes verified 97" in out
    assert "U2" in out and "CHARGE" in out


def test_production_taper_at_70_percent():
    sys.path.insert(0, str(ROOT / "src"))
    from morocco_etruck.energy.vehicle import conservative_ccs_taper_factor

    assert abs(conservative_ccs_taper_factor(0.70) - 0.85) < 1e-12
    assert abs(conservative_ccs_taper_factor(0.60) - 1.00) < 1e-12
    assert abs(conservative_ccs_taper_factor(0.80) - 0.70) < 1e-12
    assert abs(conservative_ccs_taper_factor(0.95) - 0.35) < 1e-12
    assert abs(conservative_ccs_taper_factor(0.9500001) - 0.20) < 1e-12
