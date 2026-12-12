"""Adversarial tests: the final validators must FAIL on tampered copies.

Every test copies the required evidence into a temporary root, applies one
tampering, and asserts the expected check fails. The real evidence tree is
never modified.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location("validate_final_evidence", ROOT / "scripts/final_evidence/validate_final_evidence.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["validate_final_evidence"] = mod
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


V = _load()


def _copy(rel: str, dst_root: Path) -> None:
    src = ROOT / rel
    dst = dst_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


@pytest.fixture()
def pristine(tmp_path: Path) -> Path:
    root = tmp_path / "evidence_copy"
    for rel in [
        V.PANEL,
        V.MARGINS,
        V.CATALOG,
        V.CERT,
        V.CERT_SUM,
        V.EXCL,
        V.NEST,
        V.BASE,
        V.B2_SUM,
        V.B2_REC,
        V.C4_SUM,
        V.C4_TAB,
        V.D1_SUM,
        V.R4_SUM,
        V.R4_AUD,
        V.P1_SUM,
        V.P1_TAB,
    ]:
        _copy(rel, root)
    cert = pd.read_csv(ROOT / V.CERT)
    for tp in cert["trace_path"].astype(str):
        _copy(tp, root)
    cat = pd.read_csv(ROOT / V.CATALOG)
    for rel in cat["path"].astype(str):
        _copy(f"{V.CATALOG_BASE}/{rel}", root)
    return root


def _failed(root: Path) -> set[str]:
    return {r["id"] for r in V.run_checks(root) if not r["passed"]}


def test_pristine_copy_passes(pristine):
    assert _failed(pristine) == set()


def test_dropped_served_row_fails_recount(pristine):
    p = pristine / V.PANEL
    df = pd.read_csv(p)
    idx = df.index[df["operationally_served"].astype(str).str.lower() == "true"][0]
    df.drop(index=idx).to_csv(p, index=False, lineterminator="\n")
    assert "V01_panel_recount_vs_baseline" in _failed(pristine)


def test_wrong_payload_in_certification_fails(pristine):
    """Tamper a B3 identity key field (infra_tag), not payload alone.

    V04 matches served keys on vehicle/od/soc/infra_tag for B3 certificates.
    """
    p = pristine / V.CERT
    df = pd.read_csv(p)
    if "infra_tag" in df.columns:
        df.loc[df.index[0], "infra_tag"] = "I_TAMPERED"
    elif "od_id" in df.columns:
        df.loc[df.index[0], "od_id"] = "tampered_od"
    else:
        df.loc[df.index[0], "payload_kg"] = float(df.loc[df.index[0], "payload_kg"]) + 1.0
    df.to_csv(p, index=False, lineterminator="\n")
    assert "V04_served_keys_equal_certified_keys" in _failed(pristine)


def test_pp_mislabelled_as_fraction_fails(pristine):
    p = pristine / V.MARGINS
    df = pd.read_csv(p)
    srv = df.index[df["operationally_served"].astype(str).str.lower() == "true"][0]
    df.loc[srv, "reserve_margin_pp"] = float(df.loc[srv, "reserve_margin_pp"]) * 100.0
    df.to_csv(p, index=False, lineterminator="\n")
    assert "V08_margin_pp_equals_100x_fraction" in _failed(pristine)


def test_skipped_energy_read_as_infeasible_fails(pristine):
    p = pristine / V.EXCL
    data = json.loads(p.read_text(encoding="utf-8"))
    data[0]["mechanism"] = "energy_only_infeasible"
    p.write_text(json.dumps(data, indent=2), encoding="utf-8", newline="\n")
    assert "V11_skipped_energy_not_infeasible" in _failed(pristine)


def test_stale_figure_fails_catalog_hash(pristine):
    cat = pd.read_csv(pristine / V.CATALOG)
    fig = next(str(r) for r in cat["path"] if str(r).lower().endswith(".png"))
    with (pristine / V.CATALOG_BASE / fig).open("ab") as f:
        f.write(b"\x00stale")
    assert "V14_catalog_figures_present_and_hash_fresh" in _failed(pristine)


def test_tampered_trace_fails_digest(pristine):
    cert = pd.read_csv(pristine / V.CERT)
    tp = pristine / str(cert.loc[cert.index[0], "trace_path"])
    data = json.loads(tp.read_text(encoding="utf-8"))
    data["min_soc"] = float(data["min_soc"]) + 0.01
    tp.write_text(json.dumps(data), encoding="utf-8", newline="\n")
    assert "V06_trace_digest_and_min_soc" in _failed(pristine)


def test_omitted_hos_state_fails(pristine):
    p = pristine / V.PANEL
    df = pd.read_csv(p).drop(columns=["hos_ok"])
    df.to_csv(p, index=False, lineterminator="\n")
    assert "V03_hos_state_present" in _failed(pristine)


def test_unserved_margin_zero_placeholder_fails(pristine):
    p = pristine / V.MARGINS
    df = pd.read_csv(p)
    uns = df.index[df["operationally_served"].astype(str).str.lower() != "true"][0]
    df.loc[uns, "reserve_margin_pp"] = 0.0
    df.to_csv(p, index=False, lineterminator="\n")
    assert "V10_unserved_margin_not_zero_placeholder" in _failed(pristine)


def test_served_min_soc_below_reserve_fails(pristine):
    p = pristine / V.MARGINS
    df = pd.read_csv(p)
    srv = df.index[df["operationally_served"].astype(str).str.lower() == "true"][0]
    df.loc[srv, "min_soc"] = 0.02
    df.to_csv(p, index=False, lineterminator="\n")
    assert "V07_served_min_soc_at_or_above_reserve" in _failed(pristine)


def test_nesting_regression_row_fails(pristine):
    (pristine / V.NEST).write_text("case_id,reason\nX,nesting\n", encoding="utf-8", newline="\n")
    assert "V12_nesting_regressions_zero" in _failed(pristine)


def test_baseline_mismatch_fails(pristine):
    p = pristine / V.BASE
    data = json.loads(p.read_text(encoding="utf-8"))
    data["n_served_rows"] = data["n_served_rows"] + 1
    p.write_text(json.dumps(data), encoding="utf-8", newline="\n")
    assert "V01_panel_recount_vs_baseline" in _failed(pristine)


def test_mixed_protocol_row_fails(pristine):
    p = pristine / V.PANEL
    df = pd.read_csv(p)
    df.loc[df.index[5], "time_step_min"] = 5.0  # one row solved under a different time step
    df.to_csv(p, index=False, lineterminator="\n")
    assert "V15_single_protocol_across_panel" in _failed(pristine)


def test_no_op_treatment_row_fails(pristine):
    p = pristine / V.PANEL
    df = pd.read_csv(p)
    df.loc[df.index[7], "refrigeration_on"] = False  # a row silently run with refrigeration off
    df.to_csv(p, index=False, lineterminator="\n")
    assert "V15_single_protocol_across_panel" in _failed(pristine)


def test_missing_required_input_is_reported(pristine):
    (pristine / V.CERT).unlink()
    results = V.run_checks(pristine)
    assert any(r["id"] == "V00_required_inputs" and not r["passed"] for r in results)
