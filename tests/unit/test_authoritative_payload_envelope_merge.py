"""Authoritative payload-envelope merge: LIMIT replacement + incompatible refusal."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "final_evidence")]

from build_authoritative_payload_envelope import merge_authoritative  # noqa: E402


def _base_row(**kwargs):
    row = {
        "vehicle_key": "eactros_600",
        "od_id": "casa_agadir",
        "soc_frac": 0.8,
        "payload_kg": 10000.0,
        "infra_tag": "I1",
        "status": "LIMIT_REACHED",
        "operationally_served": False,
        "q": 2,
        "time_step_min": 2,
        "apply_taper": True,
        "speed_patch": True,
        "refrigeration_on": True,
        "weather_id": "cool",
    }
    row.update(kwargs)
    return row


def test_resolved_limit_replaced_by_compatible_optimal():
    base = pd.DataFrame(
        [
            _base_row(),
            _base_row(od_id="casa_tangier", infra_tag="I2"),
            _base_row(payload_kg=15000.0, infra_tag="I1"),  # unresolved LIMIT
        ]
    )
    succ = pd.DataFrame(
        [
            {
                "vehicle_key": "eactros_600",
                "od_id": "casa_agadir",
                "soc_frac": 0.8,
                "payload_kg": 10000.0,
                "status": "OPTIMAL",
                "operationally_served": True,
                "q": 2,
                "time_step_min": 2,
                "apply_taper": True,
                "speed_patch": True,
                "refrigeration_on": True,
                "weather_id": "cool",
                "successor_source": "STEP8_MERGED_LIMIT_PAYLOAD_SOC",
            },
            {
                "vehicle_key": "eactros_600",
                "od_id": "casa_tangier",
                "soc_frac": 0.8,
                "payload_kg": 10000.0,
                "status": "OPTIMAL",
                "operationally_served": True,
                "q": 2,
                "time_step_min": 2,
                "apply_taper": True,
                "speed_patch": True,
                "refrigeration_on": True,
                "weather_id": "cool",
                "successor_source": "STEP8_MERGED_LIMIT_PAYLOAD_SOC",
            },
        ]
    )
    merged, summary = merge_authoritative(base, succ)
    assert summary["n_limit_replaced"] == 2
    assert summary["n_limit_preserved_unresolved"] == 1
    m10 = merged[(merged.payload_kg == 10000) & (merged.od_id == "casa_agadir")].iloc[0]
    assert m10["status"] == "OPTIMAL"
    assert bool(m10["operationally_served"]) is True
    assert m10["merge_action"] == "replaced_limit_with_successor"
    m15 = merged[merged.payload_kg == 15000].iloc[0]
    assert m15["status"] == "LIMIT_REACHED"
    assert m15["merge_action"] == "preserve_unresolved_limit"


def test_incompatible_protocol_cannot_merge():
    base = pd.DataFrame([_base_row()])
    succ = pd.DataFrame(
        [
            {
                "vehicle_key": "eactros_600",
                "od_id": "casa_agadir",
                "soc_frac": 0.8,
                "payload_kg": 10000.0,
                "status": "OPTIMAL",
                "operationally_served": True,
                "q": 2,
                "time_step_min": 5,  # incompatible
                "apply_taper": True,
                "speed_patch": True,
                "refrigeration_on": True,
                "weather_id": "cool",
                "successor_source": "bad",
            }
        ]
    )
    merged, summary = merge_authoritative(base, succ)
    assert summary["n_limit_replaced"] == 0
    assert summary["n_incompatible_refused"] == 1
    assert merged.iloc[0]["status"] == "LIMIT_REACHED"
    assert merged.iloc[0]["merge_action"] == "incompatible_refused"


def test_non_optimal_successor_does_not_replace():
    base = pd.DataFrame([_base_row()])
    succ = pd.DataFrame(
        [
            {
                "vehicle_key": "eactros_600",
                "od_id": "casa_agadir",
                "soc_frac": 0.8,
                "payload_kg": 10000.0,
                "status": "INFEASIBLE",
                "operationally_served": False,
                "q": 2,
                "time_step_min": 2,
                "successor_source": "bad",
            }
        ]
    )
    merged, summary = merge_authoritative(base, succ)
    assert summary["n_limit_replaced"] == 0
    assert merged.iloc[0]["status"] == "LIMIT_REACHED"
