"""P0.1 — historical weather load: reject unknown keys; load cool/hot fixtures."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from morocco_etruck.optimization.morocco_adapter import load_weather
from morocco_etruck.optimization.multiroute_physics import load_weather_for_multiroute

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "configs/optimization/morocco_pilot.yaml"


@pytest.fixture(scope="module")
def pilot_cfg():
    return yaml.safe_load(PILOT.read_text(encoding="utf-8"))


def test_valid_cool_and_hot_load(pilot_cfg):
    for wid in ("cool", "hot"):
        w = load_weather(pilot_cfg, weather_id=wid, root=ROOT)
        assert w.day_id == wid
        assert len(w.points) >= 3
        assert w.date in {"2025-01-15", "2025-07-15"}
        weather, assumed = load_weather_for_multiroute(
            root=ROOT, morocco_pilot_yaml=PILOT, weather_id=wid, allow_synthetic=False
        )
        assert assumed is False
        assert weather.date == w.date


def test_invalid_warm_rejected(pilot_cfg):
    with pytest.raises(KeyError, match="warm"):
        load_weather(pilot_cfg, weather_id="warm", root=ROOT)
    with pytest.raises(ValueError, match="INPUT_FAILED"):
        load_weather_for_multiroute(
            root=ROOT, morocco_pilot_yaml=PILOT, weather_id="warm", allow_synthetic=False
        )


def test_cool_hot_effective_temps_differ(pilot_cfg):
    cool = load_weather(pilot_cfg, weather_id="cool", root=ROOT)
    hot = load_weather(pilot_cfg, weather_id="hot", root=ROOT)
    cool_T = {k: p.T_mean_c for k, p in cool.points.items()}
    hot_T = {k: p.T_mean_c for k, p in hot.points.items()}
    assert cool_T != hot_T
    assert hot.date == "2025-07-15"
    assert cool.date == "2025-01-15"


def test_synthetic_only_when_allowed():
    w, assumed = load_weather_for_multiroute(
        root=ROOT,
        morocco_pilot_yaml=PILOT,
        weather_id="synthetic",
        allow_synthetic=True,
    )
    assert assumed is True
    assert w.date == "synthetic"
    with pytest.raises(ValueError, match="synthetic"):
        load_weather_for_multiroute(
            root=ROOT,
            morocco_pilot_yaml=PILOT,
            weather_id="synthetic",
            allow_synthetic=False,
        )
