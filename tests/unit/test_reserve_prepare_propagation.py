"""P0.2 — reserve (soc_min) must be applied before physics tables."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import prepare_mission  # noqa: E402
from tests.unit._multiroute_graph import requires_graph, skip_without_multiroute_graph

pytestmark = [requires_graph, skip_without_multiroute_graph]


@pytest.mark.slow
def test_reserve_15_changes_emin_and_fingerprint():
    base = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_rabat",
        payload=5300.0,
        soc=0.8,
        soc_min=0.10,
        weather_id="cool",
        refrigeration_on=False,
    )
    raised = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_rabat",
        payload=5300.0,
        soc=0.8,
        soc_min=0.15,
        weather_id="cool",
        refrigeration_on=False,
    )
    q = 2
    usable = float(base["vehicle"].usable_kwh)
    assert base["meta"]["E_truck_min_kwh"] == int(math.ceil(0.10 * usable / q) * q)
    assert raised["meta"]["E_truck_min_kwh"] == int(math.ceil(0.15 * usable / q) * q)
    assert raised["meta"]["E_truck_min_kwh"] > base["meta"]["E_truck_min_kwh"]
    assert (
        raised["meta"]["preparation_fingerprint_sha256"]
        != base["meta"]["preparation_fingerprint_sha256"]
    )
    # Order independence: 10 then 15 then 10 restores original floor.
    again = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_rabat",
        payload=5300.0,
        soc=0.8,
        soc_min=0.10,
        weather_id="cool",
        refrigeration_on=False,
    )
    assert again["meta"]["E_truck_min_kwh"] == base["meta"]["E_truck_min_kwh"]


def test_warm_weather_rejected_before_prepare():
    with pytest.raises(ValueError, match="warm"):
        prepare_mission(
            vehicle_key="eactros_600",
            od_id="casa_rabat",
            payload=5300.0,
            soc=0.8,
            weather_id="warm",
        )
