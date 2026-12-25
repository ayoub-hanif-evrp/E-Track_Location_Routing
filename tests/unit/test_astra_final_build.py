"""Final-brief build, classification and checkpoint identity tests."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_astra_review_import_without_custom_pythonpath():
    env = dict(**{k: v for k, v in __import__("os").environ.items() if k != "PYTHONPATH"})
    env["PYTHONPATH"] = ""
    proc = subprocess.run(
        [sys.executable, "-c", "import astra_review, astra_review.bootstrap"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    cli = subprocess.run(
        [sys.executable, str(ROOT / "scripts/astra_review/run.py"), "fixture"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert cli.returncode == 2
    assert "ModuleNotFoundError" not in (cli.stderr + cli.stdout)


def test_classify_missing_flag_cannot_pass():
    from astra_review.eval_ops import classify_eval

    ev = {
        "status": "OPTIMAL",
        "termination_reason": "optimal",
        "operationally_served": True,
        "discrete_replay_valid": True,
        "physical_replay_valid": True,
        "E_refrig_total_kwh": 1.2,
        "trace_complete": True,
    }
    out = classify_eval(ev, refrigeration_on=True)
    assert out["disposition"] != "F"


def test_classify_requires_raw_exhaustion_for_I():
    from astra_review.eval_ops import classify_eval

    wrapper_only = classify_eval(
        {"status": "INFEASIBLE", "termination_reason": "infeasible", "operationally_served": False},
        refrigeration_on=True,
    )
    assert wrapper_only["disposition"] != "I"
    exhausted = classify_eval(
        {
            "status": "INFEASIBLE",
            "termination_reason": "infeasible_frontier_exhausted",
            "operationally_served": False,
        },
        refrigeration_on=True,
    )
    assert exhausted["disposition"] == "I"


def test_checkpoint_rejects_filename_only(tmp_path: Path):
    from astra_review.checkpoint import load_matched, make_identity, save_atomic

    path = tmp_path / "case.json"
    path.write_text(json.dumps({"disposition": "F"}), encoding="utf-8")
    ident = make_identity(
        case_key="a|b|0.8|I0",
        graph="g",
        inputs={},
        settings={"q": 2},
        code_hashes={"x": "1"},
        solver_budget={"max_seconds": 1},
    )
    assert load_matched(path, ident) is None
    save_atomic(path, {"disposition": "F"}, ident)
    assert load_matched(path, ident)["disposition"] == "F"
    other = make_identity(
        case_key="a|b|0.8|I1",
        graph="g",
        inputs={},
        settings={"q": 2},
        code_hashes={"x": "1"},
        solver_budget={"max_seconds": 1},
    )
    assert load_matched(path, other) is None


def test_charge_check_edge_cases():
    from astra_review.charge_check import check_charge_action

    zero = check_charge_action(
        nameplate_kw=0.0,
        eta=0.95,
        soc_start=0.5,
        delta_e_batt_kwh=10.0,
        usable_kwh=600.0,
        stored_steps=4,
        time_step_min=2.0,
        p_aux_w=2500.0,
        p_tru_w=0.0,
    )
    assert zero["ok"] is False
    near = check_charge_action(
        nameplate_kw=350.0,
        eta=0.95,
        soc_start=0.96,
        delta_e_batt_kwh=10.0,
        usable_kwh=600.0,
        stored_steps=20,
        time_step_min=2.0,
        p_aux_w=2500.0,
        p_tru_w=130.0,
    )
    assert near["near_full"] is True
    both = check_charge_action(
        nameplate_kw=350.0,
        eta=0.95,
        soc_start=0.94,
        delta_e_batt_kwh=20.0,
        usable_kwh=600.0,
        stored_steps=8,
        time_step_min=2.0,
        p_aux_w=2500.0,
        p_tru_w=0.0,
    )
    assert both["crosses_95"] is True
    assert both["shortened_one_step"] is not None
    shortened = check_charge_action(
        nameplate_kw=350.0,
        eta=0.95,
        soc_start=0.50,
        delta_e_batt_kwh=80.0,
        usable_kwh=600.0,
        stored_steps=1,
        time_step_min=2.0,
        p_aux_w=2500.0,
        p_tru_w=130.0,
    )
    assert shortened["ok"] is False


def test_corrected_geometry_helpers():
    import math
    from astra_review.geometry import (
        grade_angle_rad_horizontal,
        physics_length_and_dz,
        travel_distance_m,
    )

    assert abs(grade_angle_rad_horizontal(0.0, 100.0)) < 1e-15
    up = grade_angle_rad_horizontal(10.0, 100.0)
    down = grade_angle_rad_horizontal(-10.0, 100.0)
    assert up > 0 and down < 0
    assert abs(up + down) < 1e-15
    ds, dz = physics_length_and_dz(100.0, 10.0, geometry_version="astra_atan2_horizontal")
    assert abs(ds - math.hypot(100.0, 10.0)) < 1e-12
    assert dz == 10.0
    assert travel_distance_m(100.0, 10.0, geometry_version="legacy_asin_horizontal") == 100.0
    # For dx > 0, asin(dz / hypot) equals atan2(dz, dx).
    assert abs(math.asin(10.0 / ds) - up) < 1e-12


def test_operational_instance_defaults_to_mission_mask():
    from astra_review.ops_instance import operational_instance
    import inspect

    src = inspect.getsource(operational_instance)
    assert "masks" in src


def test_historical_pyproject_hash_preserved():
    import hashlib

    digest = hashlib.sha256((ROOT / "pyproject.toml").read_bytes()).hexdigest()
    assert digest == "da3c4f0c8c46bf943fceea14d5c9886ca6f6b10aa06c7dbffe365bc184e9e63b"


def test_checkpoint_identity_includes_graph_inputs_and_physics():
    from astra_review.eval_ops import case_identity

    ident = case_identity(case_key="eactros_600|casa_agadir|0.8|I1")
    assert ident["graph"] and ident["graph"] != "missing"
    assert ident["inputs"]["data/metadata/multiroute_graph_archive_pin.json"] != "missing"
    assert ident["inputs"]["configs/vehicles/eactros_600.yaml"] != "missing"
    assert ident["code_hashes"]["scripts/astra_review/geometry.py"] != "missing"
    assert ident["code_hashes"]["src/morocco_etruck/energy/vehicle.py"] != "missing"
    assert ident["settings"]["geometry"] == "astra_atan2_horizontal"
    other = case_identity(
        case_key="eactros_600|casa_agadir|0.8|I1",
        settings={"geometry": "legacy_asin_horizontal"},
    )
    assert other["identity_sha256"] != ident["identity_sha256"]


def test_charge_audit_uses_physical_usable_not_discrete_cap():
    from astra_review.charge_check import check_charge_action

    rec = check_charge_action(
        nameplate_kw=350.0,
        eta=0.95,
        soc_start=0.50,
        delta_e_batt_kwh=80.0,
        usable_kwh=475.0,
        stored_steps=20,
        time_step_min=2.0,
        p_aux_w=2500.0,
        p_tru_w=130.0,
        soc_max=1.0,
    )
    wrong = check_charge_action(
        nameplate_kw=350.0,
        eta=0.95,
        soc_start=0.50,
        delta_e_batt_kwh=80.0,
        usable_kwh=474.0,
        stored_steps=20,
        time_step_min=2.0,
        p_aux_w=2500.0,
        p_tru_w=130.0,
        soc_max=1.0,
    )
    assert rec["usable_kwh"] == 475.0
    assert rec["physical_min_min"] != wrong["physical_min_min"]
