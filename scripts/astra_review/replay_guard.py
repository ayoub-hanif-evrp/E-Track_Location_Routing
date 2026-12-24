"""ASTRA replay wrapper: stored charge steps must match the re-derived duration."""
from __future__ import annotations

from morocco_etruck.optimization.replay import ReplayReport, replay_solution, resolve_drive_arc
from morocco_etruck.optimization.resource_transitions import Label, apply_charge, apply_drive, apply_wait


def _fail(lab: Label | None, path: list[str], reason: str) -> ReplayReport:
    if lab is None:
        return ReplayReport(False, None, None, None, None, path, reason=reason)
    return ReplayReport(False, lab.cost, lab.t, lab.E_truck, lab.E_trailer, path, reason=reason)


def replay_solution_checked(inst, actions: list[dict]) -> ReplayReport:
    """Replay solver actions and reject a CHARGE whose stored steps disagree."""
    report = replay_solution(inst, actions)
    if not report.ok:
        return report
    if not any(
        str(act.get("type") or act.get("action_type") or "") == "CHARGE" and "steps" in act
        for act in actions
    ):
        return report

    lab = Label(
        node=inst.origin,
        t=0,
        E_truck=inst.E_truck_init,
        E_trailer=inst.E_trailer_init,
        cost=0,
        pred_id=None,
        action={"type": "START"},
        label_id=0,
        can_charge=inst.origin in inst.active_stations,
    )
    path = [lab.node]
    nid = 0
    for act in actions:
        typ = str(act.get("type") or "")
        if typ == "DRIVE":
            arc, reason = resolve_drive_arc(
                inst,
                u=str(act.get("u") or lab.node),
                v=str(act.get("v") or ""),
                arc_id=act.get("arc_id"),
                road_cost=act.get("road_cost"),
                dt_steps=act.get("dt_steps"),
                dE_truck_kwh=act.get("dE_truck_kwh"),
            )
            if arc is None:
                return _fail(lab, path, reason or "drive_unresolved")
            moved = apply_drive(inst, lab, arc, nid)
            if not moved.ok or moved.label is None:
                return _fail(lab, path, moved.reason or "drive_failed")
            lab = moved.label
            path.append(lab.node)
            nid += 1
        elif typ == "CHARGE":
            t_before = int(lab.t)
            charged = apply_charge(inst, lab, int(act["delta_e_kwh"]), nid)
            if not charged.ok or charged.label is None:
                return _fail(lab, path, charged.reason or "charge_failed")
            lab = charged.label
            nid += 1
            if "steps" in act:
                derived = int(lab.t) - t_before
                stored = int(act["steps"])
                if derived != stored:
                    return _fail(lab, path, f"charge_steps_mismatch:{derived}!={stored}")
        elif typ == "WAIT":
            waited = apply_wait(inst, lab, int(act["steps"]), nid)
            if not waited.ok or waited.label is None:
                return _fail(lab, path, waited.reason or "wait_failed")
            lab = waited.label
            nid += 1
        else:
            return _fail(lab, path, f"unknown_action:{typ}")
    return report
