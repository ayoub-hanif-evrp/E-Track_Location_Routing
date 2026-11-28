"""P0.1 positive/negative controls for direction-blind surrogate mapping."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "final_evidence"))

from direction_blind_access import SURROGATE_PAIR, installed_for_model  # noqa: E402


def test_agadir_casa_positive_control_ca_invest_maps_to_ac():
    """Northbound: CA investment is inaccessible; blind must activate AC."""
    tmpl = {"benguerir_ac", "settat_ac"}
    key_of = {
        "y_benguerir_ca": "benguerir_ca",
        "y_benguerir_ac": "benguerir_ac",
    }
    invest = {"y_benguerir_ca"}
    aware, s_aware, n_aware = installed_for_model(
        invest=invest, model="direction_aware", template_stations=tmpl, key_of=key_of
    )
    blind, s_blind, n_blind = installed_for_model(
        invest=invest, model="direction_blind", template_stations=tmpl, key_of=key_of
    )
    assert aware == set()
    assert s_aware == set()
    assert blind == {"y_benguerir_ac"}
    assert s_blind == {"y_benguerir_ac"}
    assert aware != blind


def test_casa_agadir_ca_on_template_aware_keeps_ca():
    tmpl = {"benguerir_ca", "settat_ca"}
    key_of = {
        "y_benguerir_ca": "benguerir_ca",
        "y_benguerir_ac": "benguerir_ac",
    }
    invest = {"y_benguerir_ca"}
    aware, _, _ = installed_for_model(
        invest=invest, model="direction_aware", template_stations=tmpl, key_of=key_of
    )
    blind, sur, _ = installed_for_model(
        invest=invest, model="direction_blind", template_stations=tmpl, key_of=key_of
    )
    assert aware == {"y_benguerir_ca"}
    assert "y_benguerir_ca" in blind
    # AC not on southbound template → no extra surrogate
    assert sur == set()
    assert blind == aware


def test_reverse_mapping_ac_invest_to_ca():
    tmpl = {"benguerir_ca"}
    key_of = {
        "y_benguerir_ca": "benguerir_ca",
        "y_benguerir_ac": "benguerir_ac",
    }
    blind, sur, _ = installed_for_model(
        invest={"y_benguerir_ac"},
        model="direction_blind",
        template_stations=tmpl,
        key_of=key_of,
    )
    assert blind == {"y_benguerir_ca"}
    assert sur == {"y_benguerir_ca"}


def test_missing_counterpart_no_invented_station():
    tmpl = {"larache_rt"}
    key_of = {"y_larache_rt": "larache_rt", "y_benguerir_ca": "benguerir_ca"}
    blind, sur, notes = installed_for_model(
        invest={"y_benguerir_ca"},
        model="direction_blind",
        template_stations=tmpl,
        key_of=key_of,
    )
    assert blind == set()
    assert sur == set()
    assert "pair_also_missing" in notes["y_benguerir_ca"]


def test_no_duplicate_when_both_already_present():
    tmpl = {"benguerir_ca", "benguerir_ac"}
    key_of = {
        "y_benguerir_ca": "benguerir_ca",
        "y_benguerir_ac": "benguerir_ac",
    }
    blind, sur, _ = installed_for_model(
        invest={"y_benguerir_ca"},
        model="direction_blind",
        template_stations=tmpl,
        key_of=key_of,
    )
    assert blind == {"y_benguerir_ca", "y_benguerir_ac"}
    assert sur == {"y_benguerir_ac"}
    assert SURROGATE_PAIR["y_benguerir_ca"] == "y_benguerir_ac"
