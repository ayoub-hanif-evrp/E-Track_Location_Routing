"""P0.2 — refrigeration must reach prepared physics before evaluation."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]


@pytest.mark.integration
def test_refrigeration_on_off_changes_protocol_fingerprint_and_flag():
    from protocol_prepare import prepare_mission

    off = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_marrakech",
        payload=5300.0,
        soc=0.5,
        refrigeration_on=False,
    )
    on = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_marrakech",
        payload=5300.0,
        soc=0.5,
        refrigeration_on=True,
    )
    mid_off = off["meta"]["mission_id"]
    mid_on = on["meta"]["mission_id"]
    assert off["context"]["prepared"][mid_off].template.refrigeration_on is False
    assert on["context"]["prepared"][mid_on].template.refrigeration_on is True
    assert off["meta"]["protocol_fp"] != on["meta"]["protocol_fp"]
    assert off["meta"]["refrigeration_on"] is False
    assert on["meta"]["refrigeration_on"] is True
