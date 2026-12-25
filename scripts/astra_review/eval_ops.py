"""Shared prepare / solve / classify helpers for ASTRA experiments."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
from pathlib import Path
from typing import Any

from astra_review.bootstrap import ensure_paths

ensure_paths()

from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
from morocco_etruck.optimization.hos_adjustment import propose_chronological_hos_plan  # noqa: E402
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute  # noqa: E402
from morocco_etruck.optimization.operational_schedule import (  # noqa: E402
    validate_schedule_from_replay_trace,
)
from astra_review.checkpoint import load_matched, make_identity, save_atomic  # noqa: E402
from astra_review.replay_guard import replay_solution_checked as replay_solution  # noqa: E402
from astra_review.ops_instance import operational_instance  # noqa: E402
from astra_review.session import prepared_parts  # noqa: E402

MAX_SECONDS = 300.0
MAX_EXPANSIONS = 1_000_000
ESC_SECONDS = 600.0
ESC_EXPANSIONS = 5_000_000

EXHAUSTED = {
    "infeasible_frontier_exhausted",
    "frontier_exhausted",
    "empty_queue",
}


def write_csv(path: Path, data: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    if not data:
        tmp.write_text("", encoding="utf-8")
        tmp.replace(path)
        return
    fields: list[str] = []
    for row in data:
        for k in row:
            if k not in fields:
                fields.append(k)
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    tmp.replace(path)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


PHYSICS_DEPENDENCIES = (
    "scripts/astra_review/eval_ops.py",
    "scripts/astra_review/replay_guard.py",
    "scripts/astra_review/ops_instance.py",
    "scripts/astra_review/geometry.py",
    "scripts/astra_review/geometry_patch.py",
    "scripts/astra_review/charge_check.py",
    "scripts/astra_review/clone_instance.py",
    "scripts/final_evidence/protocol_prepare.py",
    "src/morocco_etruck/energy/traction.py",
    "src/morocco_etruck/energy/vehicle.py",
    "src/morocco_etruck/energy/battery_bounds.py",
    "src/morocco_etruck/energy/refrigeration.py",
    "src/morocco_etruck/optimization/replay.py",
    "src/morocco_etruck/optimization/multiroute_adapter.py",
    "src/morocco_etruck/optimization/multiroute_replay.py",
)

INPUT_DEPENDENCIES = (
    "data/metadata/multiroute_graph_archive_pin.json",
    "configs/vehicles/eactros_600.yaml",
    "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml",
    "configs/energy/refrigeration_approx.yaml",
)


def _file_sha(rel: str) -> str:
    from astra_review.paths import ROOT

    path = ROOT / rel
    return __import__("hashlib").sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"


def graph_fingerprint() -> str:
    return _file_sha("data/metadata/multiroute_graph_archive_pin.json")


def default_settings() -> dict[str, Any]:
    from astra_review.paths import PRIMARY_GEOMETRY

    return {
        "payload": 5300.0,
        "q": 2,
        "time_step_min": 2,
        "soc_min": 0.10,
        "weather_id": "cool",
        "refrigeration_on": True,
        "geometry": PRIMARY_GEOMETRY,
        "speed_patch": True,
        "terrain_profile_version": "stored",
        "init_energy_policy": "legacy_round",
    }


def case_identity(
    *,
    case_key: str,
    settings: dict[str, Any] | None = None,
    solver_budget: dict[str, Any] | None = None,
    graph: str | None = None,
) -> dict[str, Any]:
    merged = default_settings()
    if settings:
        merged.update(settings)
    parts = str(case_key).split("|")
    if "vehicle_key" not in merged and parts:
        merged["vehicle_key"] = parts[0]
    if "od_id" not in merged and len(parts) > 1:
        merged["od_id"] = parts[1]
    code = {rel: _file_sha(rel) for rel in PHYSICS_DEPENDENCIES}
    inputs = {rel: _file_sha(rel) for rel in INPUT_DEPENDENCIES}
    inputs["protocol"] = "astra-primary"
    inputs["case_key"] = case_key
    return make_identity(
        case_key=case_key,
        graph=graph or graph_fingerprint(),
        inputs=inputs,
        settings=merged,
        code_hashes=code,
        solver_budget=solver_budget or {"max_seconds": MAX_SECONDS, "max_expansions": MAX_EXPANSIONS},
    )


def load_ckpt(path: Path, expect: dict[str, Any] | None = None) -> dict | None:
    """Filename alone never authorizes reuse. Legacy files without astra-ckpt-v2 are rejected."""
    if expect is None:
        expect = case_identity(case_key=path.stem)
    return load_matched(path, expect)


def save_ckpt(path: Path, row: dict, identity: dict[str, Any] | None = None) -> None:
    if identity is None:
        identity = case_identity(case_key=str(row.get("physical_key") or path.stem))
    save_atomic(path, row, identity)


def prepare_protocol(**kwargs) -> dict[str, Any]:
    from astra_review.paths import PRIMARY_GEOMETRY

    geometry = kwargs.pop("geometry_version", PRIMARY_GEOMETRY)
    defaults = dict(
        payload=5300.0,
        q=2,
        time_step_min=2,
        speed_patch=True,
        refrigeration_on=True,
        weather_id="cool",
        soc_min=0.10,
        terrain_profile_version="stored",
        init_energy_policy="legacy_round",
    )
    defaults.update(kwargs)
    if geometry == "astra_atan2_horizontal":
        from astra_review.geometry_patch import install

        install()
    return prepare_mission(**defaults)


def tru_totals(extras, *, refrigeration_on: bool) -> dict[str, Any]:
    if not refrigeration_on:
        return {
            "trace_complete": bool(getattr(extras, "trace_complete", False)),
            "E_refrig_drive_kwh": 0.0 if getattr(extras, "trace_complete", False) else None,
            "E_refrig_stationary_kwh": 0.0 if getattr(extras, "trace_complete", False) else None,
            "E_refrig_total_kwh": 0.0 if getattr(extras, "trace_complete", False) else None,
            "missing_reason": None if getattr(extras, "trace_complete", False) else "incomplete_trace",
        }
    complete = bool(getattr(extras, "trace_complete", False))
    drive = getattr(extras, "E_refrig_drive_kwh", None)
    stat = getattr(extras, "E_refrig_stationary_kwh", None)
    if not complete or drive is None or stat is None:
        return {
            "trace_complete": complete,
            "E_refrig_drive_kwh": None,
            "E_refrig_stationary_kwh": None,
            "E_refrig_total_kwh": None,
            "missing_reason": "incomplete_or_unavailable_trace",
        }
    return {
        "trace_complete": True,
        "E_refrig_drive_kwh": float(drive),
        "E_refrig_stationary_kwh": float(stat),
        "E_refrig_total_kwh": float(drive) + float(stat),
        "missing_reason": None,
    }


def hos_audit(inst, extras, *, refrigeration_on: bool) -> dict[str, Any]:
    """Independent chronological HOS check. Padding an original trace is not verification."""
    if not bool(getattr(inst, "hos_in_search", True)):
        return {
            "hos_required": False,
            "hos_ok": True,
            "hos_schedule_ok": None,
            "hos_needed": None,
            "daily_driving_ok": None,
            "daily_driving_min": None,
            "hos_notes": "hos_not_required",
        }
    trace = list(getattr(extras, "action_trace", []) or [])
    if not trace:
        return {
            "hos_required": True,
            "hos_ok": False,
            "hos_schedule_ok": False,
            "hos_needed": True,
            "daily_driving_ok": False,
            "daily_driving_min": None,
            "hos_notes": "missing_action_trace",
        }
    sched = validate_schedule_from_replay_trace(trace)
    rest = set(getattr(inst, "stations", {}) or {}) | set(getattr(inst, "active_stations", set()) or set())
    hos = propose_chronological_hos_plan(
        trace,
        refrigeration_on=bool(refrigeration_on),
        verified_rest_nodes=rest,
    )
    original_ok = bool(sched.ok and (not hos.needed) and hos.daily_driving_ok)
    return {
        "hos_required": True,
        "hos_ok": original_ok,
        "hos_schedule_ok": bool(sched.ok),
        "hos_needed": bool(hos.needed),
        "daily_driving_ok": bool(hos.daily_driving_ok),
        "daily_driving_min": hos.daily_driving_min,
        "hos_notes": hos.notes,
    }


def replay_actions(
    pack: dict,
    installed: set[str],
    actions: list[dict],
    *,
    refrigeration_on: bool,
    name: str,
    hos_in_search: bool = True,
) -> dict:
    ctx, tmpl, cfg, meta = prepared_parts(pack)
    inst, permitted = operational_instance(
        pack, installed=installed, name=name, hos_in_search=hos_in_search
    )
    from astra_review.charge_check import audit_witness_charges

    drep = replay_solution(inst, actions)
    crep, extras = continuous_replay_multiroute(ctx, inst, actions, emit_trace=True)
    tru = tru_totals(extras, refrigeration_on=refrigeration_on)
    hos = hos_audit(inst, extras, refrigeration_on=refrigeration_on)
    charges = audit_witness_charges(inst, actions, list(getattr(extras, "action_trace", []) or []), ctx=ctx)
    ok = bool(drep.ok and crep.ok and hos["hos_ok"] and (tru["trace_complete"] or not refrigeration_on))
    if refrigeration_on:
        ok = bool(ok and tru["E_refrig_total_kwh"] is not None)
    ok = bool(ok and charges.get("ok") is True)
    first = None
    if not ok:
        first = (
            getattr(drep, "reason", None)
            or crep.reason
            or (None if hos["hos_ok"] else f"hos_audit:{hos.get('hos_notes')}")
            or tru.get("missing_reason")
            or charges.get("reason")
        )
    return {
        "discrete_ok": bool(drep.ok),
        "continuous_ok": bool(crep.ok),
        "min_soc": getattr(extras, "min_soc", None),
        "arrival_soc": getattr(extras, "arrival_soc", None),
        "charge_min_phys": None
        if getattr(extras, "charge_duration_s", None) is None
        else float(extras.charge_duration_s) / 60.0,
        "wait_min_phys": None
        if getattr(extras, "wait_duration_s", None) is None
        else float(extras.wait_duration_s) / 60.0,
        "drive_min_phys": None
        if getattr(extras, "drive_duration_s", None) is None
        else float(extras.drive_duration_s) / 60.0,
        "elapsed_min": None
        if not getattr(extras, "action_trace", None)
        else float(extras.action_trace[-1]["t_end_s"]) / 60.0,
        **tru,
        **hos,
        "replay_ok": ok,
        "charge_ok": charges.get("ok"),
        "first_violation": first,
        "permitted": sorted(permitted),
        "action_trace": list(getattr(extras, "action_trace", []) or []),
    }


def classify_eval(ev: dict, *, refrigeration_on: bool) -> dict[str, Any]:
    status = str(ev.get("status") or ev.get("solver_status") or "")
    term = str(ev.get("termination_reason") or "")
    # evaluate_prepared may not export split TRU; require complete trip fields when present.
    tru_total = None
    missing = None
    if refrigeration_on:
        if ev.get("trace_complete") is False:
            missing = "incomplete_or_unavailable_trace"
        # Prefer explicit complete totals if the evaluator later adds them.
        if ev.get("E_refrig_total_kwh") is not None:
            tru_total = float(ev["E_refrig_total_kwh"])
        elif ev.get("action_trace_json"):
            try:
                acts = json.loads(ev["action_trace_json"]) if isinstance(ev["action_trace_json"], str) else ev["action_trace_json"]
                vals = [a.get("E_refrig_kwh") for a in acts if a.get("E_refrig_kwh") is not None]
                if vals and all(v is not None for v in vals):
                    tru_total = float(sum(float(v) for v in vals))
            except Exception:  # noqa: BLE001
                missing = "tru_parse_failed"
    hos_ok = ev.get("hos_ok")
    hos_adjusted = ev.get("hos_adjusted") is True
    flags_explicit = (
        ev.get("operationally_served") is True
        and ev.get("discrete_replay_valid") is True
        and ev.get("physical_replay_valid") is True
        and hos_ok is True
        and ev.get("hos_adjusted") is not True
    )
    if flags_explicit and (not refrigeration_on or tru_total is not None):
        return {
            "disposition": "F",
            "reason": "verified_operational_solve",
            "evidence_level": "new_solve",
            "E_refrig_total_kwh": tru_total,
            "missing_reason": missing,
        }
    exhausted = status in {"INFEASIBLE", "infeasible"} and term in EXHAUSTED
    limited = (
        status in {"TIMEOUT", "LIMIT", "TIME_LIMIT", "LIMIT_REACHED"}
        or "limit" in term.lower()
        or "timeout" in term.lower()
    )
    if (
        limited
        and ev.get("feasible_incumbent_verified") is True
        and ev.get("discrete_replay_valid") is True
        and ev.get("physical_replay_valid") is True
        and hos_ok is True
        and not hos_adjusted
        and (not refrigeration_on or tru_total is not None)
    ):
        return {
            "disposition": "F",
            "reason": "limit_with_verified_witness",
            "evidence_level": "new_solve",
            "E_refrig_total_kwh": tru_total,
            "missing_reason": missing,
        }
    if exhausted and ev.get("operationally_served") is not True and not limited:
        return {
            "disposition": "I",
            "reason": term,
            "evidence_level": "new_solve",
            "E_refrig_total_kwh": None,
            "missing_reason": "not_served",
        }
    return {
        "disposition": "U",
        "reason": term or status or ev.get("physical_failure_reason") or "unresolved",
        "evidence_level": "unresolved",
        "E_refrig_total_kwh": tru_total,
        "missing_reason": missing or "unresolved",
    }


def solve_installed(
    pack: dict,
    installed: set[str],
    *,
    refrigeration_on: bool,
    escalate: bool = True,
) -> dict[str, Any]:
    ev = evaluate_prepared(
        pack,
        installed=set(installed),
        max_seconds=MAX_SECONDS,
        max_expansions=MAX_EXPANSIONS,
        include_energy_only=False,
    )
    classified = classify_eval(ev, refrigeration_on=refrigeration_on)
    if classified["disposition"] == "U" and escalate:
        ev2 = evaluate_prepared(
            pack,
            installed=set(installed),
            max_seconds=ESC_SECONDS,
            max_expansions=ESC_EXPANSIONS,
            include_energy_only=False,
        )
        classified = classify_eval(ev2, refrigeration_on=refrigeration_on)
        classified["escalated"] = True
        ev = ev2
    else:
        classified["escalated"] = False
    classified.update(
        {
            "solver_status": ev.get("status") or ev.get("solver_status"),
            "termination_reason": ev.get("termination_reason"),
            "objective": ev.get("objective"),
            "min_soc": ev.get("min_soc"),
            "arrival_soc": ev.get("arrival_soc"),
            "charge_min_phys": ev.get("charge_min_phys"),
            "wait_min_phys": ev.get("wait_min_phys"),
            "drive_min_phys": ev.get("drive_min_phys"),
            "n_expansions": ev.get("n_expansions"),
            "operationally_served": ev.get("operationally_served"),
            "discrete_ok": ev.get("discrete_replay_valid"),
            "continuous_ok": ev.get("physical_replay_valid"),
            "hos_ok": ev.get("hos_ok"),
            "solver_action_trace_json": ev.get("solver_action_trace_json"),
            "action_trace_json": ev.get("action_trace_json"),
        }
    )
    # A solver F still needs the independent charge check on the saved actions.
    if classified["disposition"] == "F":
        from astra_review.charge_check import audit_witness_charges
        from astra_review.ops_instance import operational_instance
        from astra_review.session import parse_action_blob

        inst, _ = operational_instance(pack, installed=set(installed), name="solve_charge_audit")
        ctx, _, _, _ = prepared_parts(pack)
        try:
            solver = parse_action_blob(classified.get("solver_action_trace_json"))
            physical = parse_action_blob(classified.get("action_trace_json"))
        except Exception:  # noqa: BLE001
            solver, physical = [], []
        charges = (
            audit_witness_charges(inst, solver, physical, ctx=ctx)
            if solver and physical
            else {"ok": False, "reason": "missing_action_trace"}
        )
        classified["charge_ok"] = charges.get("ok")
        if charges.get("ok") is not True:
            classified["disposition"] = "U"
            classified["reason"] = "solve_charge_audit_failed"
            classified["evidence_level"] = "unresolved"
            classified["charge_fail"] = (charges.get("charges") or [])[:3]
    else:
        classified["charge_ok"] = None
    return classified
