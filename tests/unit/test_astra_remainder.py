"""ASTRA remainder audits: manufacturer charge, departure identities, CLI case ids."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "astra_review"))

from morocco_etruck.energy.battery_bounds import declared_init_kwh_from_soc  # noqa: E402
from audit_charge_manufacturer import session  # noqa: E402
from reproduce_case import normalize  # noqa: E402


def test_volvo_50_departure_identities():
    assert abs(0.5 * 475.0 - 237.5) < 1e-12
    assert declared_init_kwh_from_soc(0.5, 475.0, quantum_kwh=2, policy="legacy_round") == 238
    assert declared_init_kwh_from_soc(0.5, 475.0, quantum_kwh=2, policy="conservative_floor_q") == 236


def test_manufacturer_sessions_use_declared_caps():
    volvo = session(
        vehicle="volvo_475",
        usable_kwh=475.0,
        vehicle_cap_kw=350.0,
        site_cap_kw=350.0,
        advertised_min=65.0,
        advertised_kw=350.0,
    )
    eactros = session(
        vehicle="eactros_600",
        usable_kwh=600.0,
        vehicle_cap_kw=400.0,
        site_cap_kw=350.0,
        advertised_min=60.0,
        advertised_kw=400.0,
    )
    assert volvo["resolved_nameplate_kw"] == 350.0
    assert eactros["resolved_nameplate_kw"] == 350.0
    assert volvo["modeled_minutes_fine"] > 0
    assert abs(eactros["delta_e_batt_kwh"] - 360.0) < 1e-9


def test_case_id_normalization():
    assert normalize("eactros_600|casa_agadir|0.8|I1") == "eactros_600|casa_agadir|0.8|I1"
    assert normalize("eactros_600,casa_agadir,0.8,I1") == "eactros_600|casa_agadir|0.8|I1"
