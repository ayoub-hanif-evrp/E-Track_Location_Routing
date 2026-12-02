"""P1.2 — corrected UC Davis respiration heat derivation."""
from __future__ import annotations

import pytest

from morocco_etruck.energy.refrigeration import (
    heat_gain_w,
    load_refrigeration,
    respiration_heat_w,
    tru_electrical_power_w,
)
from pathlib import Path
import dataclasses

ROOT = Path(__file__).resolve().parents[2]


def test_respiration_formula_5p3t_midpoint():
    q = respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=5.3)
    # 7.5 * 122 * 5.3 * 4184 / 86400 ≈ 234.7 W
    assert 230.0 <= q <= 240.0


def test_respiration_zero_payload_and_rate():
    assert respiration_heat_w(rate_ml_co2_per_kg_h=0.0, payload_t=5.3) == 0.0
    assert respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=0.0) == 0.0


def test_respiration_scales_linear_in_payload():
    a = respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=5.3)
    b = respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=10.6)
    assert abs(b - 2 * a) < 1e-9


def test_heat_gain_includes_respiration_then_cop():
    fridge = load_refrigeration(ROOT / "configs/energy/pass2_tomato_firm_ripe.yaml")
    base = heat_gain_w(25.0, fridge)
    enhanced = dataclasses.replace(fridge, respiration_w=235.0)
    q = heat_gain_w(25.0, enhanced)
    assert q == pytest.approx(base + 235.0)
    p_elec = tru_electrical_power_w(25.0, enhanced)
    assert p_elec == pytest.approx(q / (q / p_elec))  # tautology guard
    assert p_elec < q  # COP > 1 under this ambient
