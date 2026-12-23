"""ASTRA ablation pairing and independent HOS-audit semantics."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "astra_review"))

from experiment_ablation import pair_category  # noqa: E402


def test_unresolved_ablation_is_not_a_loss():
    assert pair_category("F", "U") == "unresolved"
    assert pair_category("F", "I") == "full_only"
    assert pair_category("F", "F") == "both"
    assert pair_category("I", "I") == "neither"
    assert pair_category("U", "F") == "unresolved"


def test_hos_off_limit_is_stale_until_relaxation():
    from experiment_ablation import stale_hos_ckpt

    assert stale_hos_ckpt({"contrast": "hos_off", "disposition": "U", "reason": "max_seconds", "escalated": True})
    assert not stale_hos_ckpt(
        {
            "contrast": "hos_off",
            "disposition": "F",
            "reason": "hos_off_verified_by_relaxation_after_search_limit",
        }
    )
