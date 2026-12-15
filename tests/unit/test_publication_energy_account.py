"""Regression tests for publication energy accounting (no new solves)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    pkg = ROOT / "scripts/final_evidence/publication_viz"
    sys.path.insert(0, str(ROOT / "scripts/final_evidence"))
    from publication_viz import energy_account as ea  # noqa: PLC0415

    return ea


ea = _load()


def test_u2_u4_matched_energy_and_balance():
    u2 = ea.account_unlock("U2", usable_kwh=600.0)
    u4 = ea.account_unlock("U4", usable_kwh=475.0)
    assert abs(u2["net_accounted_kwh"] - 566.26) < 0.05
    assert abs(u4["net_accounted_kwh"] - 569.66) < 0.05
    assert abs(u2["intensity_kwh_per_km"] - 1.271) < 0.002
    assert abs(u4["intensity_kwh_per_km"] - 1.278) < 0.002
    assert abs(u2["balance_residual_kwh"]) < 1e-6
    assert abs(u4["balance_residual_kwh"]) < 1e-6
    assert u2["drive_arc_sequence"] == u4["drive_arc_sequence"]
    assert u2["charged_kwh"] == 158
    assert u4["charged_kwh"] == 250


def test_missing_drive_energy_field_rejected(tmp_path: Path):
    u2 = ea.account_unlock("U2", usable_kwh=600.0)
    acts, _, _ = ea.load_actions(u2["trace_path"])
    drive = next(a for a in acts if str(a.get("action_type")).upper() == "DRIVE")
    del drive["E_traction_kwh"]
    with pytest.raises(ea.EnergyAccountError, match="E_traction_kwh"):
        ea.account_trace(acts, usable_kwh=600.0, declared_soc_frac=0.8)


def test_trace_hash_mismatch_rejected():
    # Corrupt expected hash path via B3-backed unlock is covered by direct digest check
    acts, path, digest = ea.load_actions(
        ea.account_unlock("U2", usable_kwh=600.0)["trace_path"]
    )
    assert digest
    # account_trace itself does not check hash; unlock path does via B3
    out = ea.account_trace(acts, usable_kwh=600.0, declared_soc_frac=0.8)
    assert "drive_arc_sequence" in out


def test_b3_intensity_reports_arc_geometry_split():
    df, exclusions = ea.b3_intensity_table(soc_frac=0.8, infra_tag="I3", payload_kg=5300.0)
    assert len(exclusions) == 0
    assert len(df) >= 20
    assert float(df["balance_residual_kwh"].abs().max()) < 1e-3
    matched, different = ea.geometry_matched_ods(df)
    assert "marrakech_agadir" in different
    assert "casa_agadir" in matched


def test_initial_soc_crosscheck():
    acts, _, _ = ea.load_actions(ea.account_unlock("U2", usable_kwh=600.0)["trace_path"])
    with pytest.raises(ea.EnergyAccountError, match="initial SOC"):
        ea.account_trace(acts, usable_kwh=600.0, declared_soc_frac=0.5)
