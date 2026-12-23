#!/usr/bin/env python3
"""Phase B3 — certify witnesses using declared-infrastructure station authorization.

Permitted chargers come from declared install IDs mapped through placement sites
to station keys on the prepared OD graph. Trace CHARGE nodes are observational
only and never authorize a station.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from morocco_etruck.optimization.multiroute_adapter import clone_physics_instance_for_subset
from morocco_etruck.optimization.multiroute_placement_evaluation import (
    active_keys_for_installed,
)
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute
from morocco_etruck.optimization.replay import replay_solution

I_MAP = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}

NINE_SITE_IDS = frozenset(
    {
        "y_settat_ca",
        "y_benguerir_ca",
        "y_amskroud_ca",
        "y_settat_ac",
        "y_benguerir_ac",
        "y_bouznika_cr",
        "y_bouznika_rc",
        "y_larache_rt",
        "y_assilah_tr",
    }
)

REUSE_SCHEMA = "closeout-a4-v1"


def installed_ids_for_infra(infra_tag: str) -> set[str]:
    key = str(infra_tag)
    if key not in I_MAP:
        raise ValueError(f"unknown infra_tag {infra_tag!r}; expected I0–I3")
    return set(I_MAP[key])


def installed_ids_for_declared(installed: set[str] | list[str] | tuple[str, ...]) -> set[str]:
    """Explicit global installation IDs. Unknown ``y_*`` labels are rejected."""
    known = set(NINE_SITE_IDS)
    out = {str(x) for x in installed if str(x)}
    unknown = sorted(x for x in out if x not in known)
    if unknown:
        raise ValueError(f"unknown installation ids: {unknown}")
    return out


def effective_permitted_stations(pack: Mapping[str, Any], installed: set[str]) -> set[str]:
    """Declared install IDs → station keys present on the prepared template."""
    mid = pack["meta"]["mission_id"]
    tmpl = pack["context"]["prepared"][mid].template
    cfg = pack["cfg"]
    return set(active_keys_for_installed(list(cfg.sites), set(installed), tmpl))


def load_actions(trace_path: Path) -> list[dict[str, Any]]:
    raw = json.loads(Path(trace_path).read_text(encoding="utf-8"))
    acts = raw.get("solver_action_trace_json") or raw.get("action_trace_json") or []
    if isinstance(acts, str):
        try:
            acts = json.loads(acts)
        except Exception:  # noqa: BLE001
            return []
    return acts if isinstance(acts, list) else []


def charged_at_nodes(actions: Sequence[Mapping[str, Any]]) -> set[str]:
    return {str(a.get("node")) for a in actions if a.get("type") == "CHARGE" and a.get("node")}


def visited_nodes(actions: Sequence[Mapping[str, Any]]) -> set[str]:
    out: set[str] = set()
    for a in actions:
        if a.get("type") == "DRIVE":
            if a.get("u"):
                out.add(str(a["u"]))
            if a.get("v"):
                out.add(str(a["v"]))
        elif a.get("node"):
            out.add(str(a["node"]))
    return out


def station_authorization_ok(charged: set[str], permitted: set[str]) -> bool:
    return charged.issubset(permitted)


def certify_witness(
    *,
    pack: Mapping[str, Any],
    infra_tag: str,
    actions: Sequence[Mapping[str, Any]],
    case_id: str,
    panel_row: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return independent certification fields; never inherits panel replay flags."""
    installed = installed_ids_for_infra(infra_tag)
    permitted = effective_permitted_stations(pack, installed)
    charged = charged_at_nodes(actions)
    visited = visited_nodes(actions)
    auth_ok = station_authorization_ok(charged, permitted)

    mid = pack["meta"]["mission_id"]
    ctx = pack["context"]["prepared"][mid].ctx
    tmpl = pack["context"]["prepared"][mid].template
    inst = clone_physics_instance_for_subset(
        tmpl, active_stations=set(permitted), name=f"b3_cert_{case_id}"
    )
    # Match solver operational admissibility: HOS-on search/replay rules.
    inst.hos_in_search = True
    ts = max(1, int(getattr(inst, "time_step_min", 5) or 5))
    from morocco_etruck.optimization.resource_transitions import hos_step_limits_from_minutes

    max_d, min_b, max_day = hos_step_limits_from_minutes(ts)
    if getattr(inst, "hos_max_continuous_driving_steps", None) is None:
        inst.hos_max_continuous_driving_steps = int(max_d)
    if getattr(inst, "hos_min_break_steps", None) is None:
        inst.hos_min_break_steps = int(min_b)
    if getattr(inst, "hos_max_daily_driving_steps", None) is None:
        inst.hos_max_daily_driving_steps = int(max_day)
    if int(getattr(inst, "wait_max_steps", 0) or 0) < int(min_b):
        inst.wait_max_steps = int(min_b)
    if getattr(inst, "hos_rest_nodes", None) is None:
        inst.hos_rest_nodes = frozenset(inst.stations.keys()) | frozenset(
            inst.active_stations
        )

    discrete_ok = None
    discrete_reason = None
    try:
        # Prefer solver-style discrete actions when present in the action dicts.
        drep = replay_solution(inst, list(actions))
        discrete_ok = bool(drep.ok)
        discrete_reason = getattr(drep, "reason", None)
    except Exception as exc:  # noqa: BLE001
        discrete_ok = False
        discrete_reason = f"exception:{type(exc).__name__}:{exc}"

    cont_ok = False
    cont_reason = None
    min_soc = None
    arrival_soc = None
    action_trace: list[dict[str, Any]] = []
    try:
        crep, extras = continuous_replay_multiroute(ctx, inst, list(actions), emit_trace=True)
        cont_ok = bool(crep.ok)
        cont_reason = crep.reason
        min_soc = getattr(extras, "min_soc", None)
        arrival_soc = getattr(extras, "arrival_soc", None)
        raw_trace = getattr(extras, "action_trace", None) or []
        action_trace = list(raw_trace) if isinstance(raw_trace, list) else []
    except Exception as exc:  # noqa: BLE001
        cont_ok = False
        cont_reason = f"exception:{type(exc).__name__}:{exc}"

    # Independent physical HOS clocks — never default True from ReplayReport.
    from morocco_etruck.optimization.hos_adjustment import propose_chronological_hos_plan
    from morocco_etruck.optimization.operational_schedule import (
        validate_schedule_from_replay_trace,
    )

    hos_ok = False
    hos_cont_max = None
    hos_daily_min = None
    hos_daily_ok = None
    hos_violation = None
    if action_trace:
        try:
            sched = validate_schedule_from_replay_trace(action_trace)
            hos = propose_chronological_hos_plan(
                action_trace,
                refrigeration_on=False,
                verified_rest_nodes=set(permitted),
            )
            hos_cont_max = float(sched.continuous_driving_max_min)
            hos_daily_min = float(hos.daily_driving_min)
            hos_daily_ok = bool(hos.daily_driving_ok)
            hos_violation = getattr(sched, "violation", None)
            hos_ok = bool(sched.ok and hos.ok and hos.daily_driving_ok)
        except Exception as exc:  # noqa: BLE001
            hos_ok = False
            hos_violation = f"exception:{type(exc).__name__}:{exc}"
    elif discrete_ok:
        # No continuous trace → cannot certify independent HOS clocks.
        hos_ok = False
        hos_violation = "missing_action_trace_for_hos_audit"

    # Unauthorized charge must fail closed even if a looser replay somehow passed.
    if not auth_ok:
        cont_ok = False
        if cont_reason in (None, "ok", ""):
            cont_reason = "unauthorized_station"
        discrete_ok = False
        if discrete_reason in (None, "ok", ""):
            discrete_reason = "unauthorized_station"
        hos_ok = False

    verified_feasible = bool(cont_ok and auth_ok and hos_ok)
    verified_discrete = bool(discrete_ok and auth_ok)
    prep_fp = (pack.get("meta") or {}).get("preparation_fingerprint_sha256")
    run_id = hashlib.sha256(
        f"{prep_fp}|{sorted(permitted)}|{infra_tag}|b3".encode("utf-8")
    ).hexdigest()

    panel = panel_row or {}
    return {
        "case_id": case_id,
        "infra_tag": infra_tag,
        "declared_installed": ",".join(sorted(installed)),
        "effective_permitted_stations": ",".join(sorted(permitted)),
        "visited_nodes": ",".join(sorted(visited)),
        "charged_at_nodes": ",".join(sorted(charged)),
        "station_authorization_ok": auth_ok,
        "continuous_replay_ok": cont_ok,
        "continuous_replay_reason": cont_reason,
        "discrete_replay_ok_current": discrete_ok,
        "discrete_replay_reason": discrete_reason,
        "hos_audit_ok_current": hos_ok,
        "hos_continuous_drive_max_min": hos_cont_max,
        "hos_daily_driving_min": hos_daily_min,
        "hos_daily_driving_ok": hos_daily_ok,
        "hos_schedule_violation": hos_violation,
        "replay_min_soc": min_soc,
        "replay_arrival_soc": arrival_soc,
        "verified_feasible_witness": verified_feasible,
        "verified_discrete_feasible": verified_discrete,
        "restricted_discrete_infeasible": None,
        "optimality_proven_current": False,
        "solver_status": panel.get("status") or panel.get("solver_status"),
        "witness_objective": panel.get("objective"),
        "verified_optimal_objective": None,
        "energy_only_evaluated": None,
        "energy_only_status": None,
        "reuse_schema_version": REUSE_SCHEMA,
        "run_identity_sha256": run_id,
        "physical_preparation_sha256": prep_fp,
        "authoritative_admission": bool(verified_feasible),
        "provenance_status": "resolved",
        # observational panel fields (not used as certificates)
        "panel_discrete_replay_valid": panel.get("discrete_replay_valid"),
        "panel_physical_replay_valid": panel.get("physical_replay_valid"),
        "panel_audit_ok": panel.get("audit_ok"),
    }
