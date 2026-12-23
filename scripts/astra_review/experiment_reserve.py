#!/usr/bin/env python3
"""No-delay reserve recovery on the seven historical transitions."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from protocol_prepare import prepare_mission  # noqa: E402
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402
from morocco_etruck.optimization.resource_transitions import (  # noqa: E402
    Label,
    apply_charge,
    apply_drive,
    apply_wait,
)
from morocco_etruck.optimization.operational_schedule import (  # noqa: E402
    validate_schedule_from_replay_trace,
)
from astra_review.ops_instance import operational_instance  # noqa: E402
from astra_review.paths import ART, FE, ROOT  # noqa: E402
from astra_review.session import load_physical_actions, load_solver_actions, prepared_parts  # noqa: E402
from witness_certify_declared_infra import installed_ids_for_infra  # noqa: E402

PAIRS = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def start_label(inst) -> Label:
    return Label(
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


def apply_one(inst, lab: Label, act: dict, nid: int) -> Label:
    typ = act.get("type")
    if typ == "DRIVE":
        from morocco_etruck.optimization.replay import resolve_drive_arc

        arc, err = resolve_drive_arc(
            inst,
            u=act["u"],
            v=act["v"],
            arc_id=act.get("arc_id"),
            road_cost=int(act["road_cost"]) if "road_cost" in act else None,
            dt_steps=int(act["dt_steps"]) if "dt_steps" in act else None,
        )
        if arc is None:
            raise RuntimeError(err)
        r = apply_drive(inst, lab, arc, nid)
    elif typ == "CHARGE":
        r = apply_charge(inst, lab, int(act["delta_e_kwh"]), nid)
    elif typ == "WAIT":
        r = apply_wait(inst, lab, int(act["steps"]), nid)
    else:
        raise RuntimeError(f"bad action {typ}")
    if not r.ok or r.label is None:
        raise RuntimeError(r.reason)
    return r.label


def prefix_to_first_charge(inst, actions: list[dict]) -> tuple[list[dict], int, Label]:
    lab = start_label(inst)
    nid = 1
    for i, act in enumerate(actions):
        if act.get("type") == "CHARGE":
            return actions[:i], i, lab
        lab = apply_one(inst, lab, act, nid)
        nid += 1
    raise RuntimeError("no CHARGE in witness")


def physical_arrival_s(trace_path: Path) -> float:
    acts = load_physical_actions(trace_path)
    return float(acts[-1]["t_end_s"])


def hos_ok(trace: list[dict]) -> bool:
    try:
        sched = validate_schedule_from_replay_trace(trace)
        return bool(sched.ok)
    except Exception:
        return False


def main() -> int:
    out = ART / "phase3" / "reserve"
    out.mkdir(parents=True, exist_ok=True)
    trials = []
    chosen = []
    packs = {}
    for pair in rows(PAIRS):
        vehicle = pair["vehicle_key"]
        od = pair["od_id"]
        soc = float(pair["soc_frac"])
        setup = (vehicle, od, soc)
        if setup not in packs:
            packs[setup] = prepare_mission(
                vehicle_key=vehicle,
                od_id=od,
                payload=5300.0,
                soc=soc,
                q=2,
                time_step_min=2,
                speed_patch=True,
                refrigeration_on=True,
                weather_id="cool",
                soc_min=0.10,
            )
        pack = packs[setup]
        ctx, tmpl, cfg, meta = prepared_parts(pack)
        installed = installed_ids_for_infra(pair["succ_infra"])
        inst, permitted = operational_instance(pack, installed=installed, name=f"reserve|{pair['pair_id']}")
        trace_path = ROOT / pair["b3_trace_path"]
        solver = load_solver_actions(trace_path)
        orig_arr = physical_arrival_s(trace_path)
        crep0, extras0 = continuous_replay_multiroute(ctx, inst, solver, emit_trace=True)
        prefix, idx, lab_arr = prefix_to_first_charge(inst, solver)
        charge_act = solver[idx]
        suffix = solver[idx + 1 :]
        orig_wait = 0
        rest = []
        for a in suffix:
            if a.get("type") == "WAIT" and orig_wait == 0 and not rest:
                orig_wait = int(a["steps"])
            else:
                rest.append(a)
        orig_charge_steps = int(charge_act["steps"])
        orig_stat = orig_charge_steps + orig_wait
        q = max(1, int(inst.energy_quantum_kwh))
        headroom = inst.E_truck_cap - lab_arr.E_truck
        baseline = {
            "pair_id": pair["pair_id"],
            "kind": "original",
            "delta_e_kwh": int(charge_act["delta_e_kwh"]),
            "charge_steps": orig_charge_steps,
            "wait_steps": orig_wait,
            "min_soc": getattr(extras0, "min_soc", None),
            "arrival_s": orig_arr,
            "grid_kwh": charge_act.get("grid_kwh"),
            "ok": bool(crep0.ok),
            "delay_s": 0.0,
        }
        trials.append(baseline)
        best = dict(baseline)
        best["reason"] = "original_retained"
        nid = len(prefix) + 1
        for de in range(q, headroom + 1, q):
            ch = apply_charge(inst, lab_arr, de, nid)
            trial = {
                "pair_id": pair["pair_id"],
                "kind": "trial",
                "delta_e_kwh": de,
                "ok": False,
                "reason": None,
            }
            if not ch.ok or ch.label is None:
                trial["reason"] = ch.reason
                trials.append(trial)
                continue
            charge_steps = int(ch.label.t - lab_arr.t)
            # Keep original stationary budget so arrival cannot be delayed by extra stop time.
            max_wait = max(0, orig_stat - charge_steps)
            wait_choices = [0]
            if max_wait > 0:
                wait_choices.append(max_wait)
                # also keep original wait if it still fits
                if orig_wait not in wait_choices and orig_wait <= max_wait:
                    wait_choices.append(orig_wait)
            wait_choices = sorted(set(wait_choices))
            accepted_any = False
            for w in wait_choices:
                lab2 = ch.label
                new_actions = list(prefix) + [dict(ch.label.action)]
                if w > 0:
                    wr = apply_wait(inst, lab2, w, nid + 1)
                    if not wr.ok or wr.label is None:
                        trials.append({**trial, "wait_steps": w, "reason": wr.reason, "charge_steps": charge_steps})
                        continue
                    lab2 = wr.label
                    new_actions.append(dict(wr.label.action))
                new_actions.extend(rest)
                drep = replay_solution(inst, new_actions)
                crep, extras = continuous_replay_multiroute(ctx, inst, new_actions, emit_trace=True)
                arr = None
                if extras.action_trace:
                    arr = float(extras.action_trace[-1]["t_end_s"])
                delay = None if arr is None else arr - orig_arr
                brk_ok = hos_ok(list(extras.action_trace or []))
                rec = {
                    "pair_id": pair["pair_id"],
                    "kind": "trial",
                    "delta_e_kwh": de,
                    "charge_steps": charge_steps,
                    "wait_steps": w,
                    "grid_kwh": ch.label.action.get("grid_kwh"),
                    "min_soc": getattr(extras, "min_soc", None),
                    "arrival_s": arr,
                    "delay_s": delay,
                    "discrete_ok": bool(drep.ok),
                    "continuous_ok": bool(crep.ok),
                    "hos_ok": brk_ok,
                    "ok": bool(drep.ok and crep.ok and brk_ok and delay is not None and delay <= 1e-6),
                    "reason": None
                    if drep.ok
                    else getattr(drep, "reason", None),
                }
                if not crep.ok:
                    rec["reason"] = crep.reason
                elif delay is not None and delay > 1e-6:
                    rec["reason"] = "arrival_delay"
                    rec["ok"] = False
                elif not brk_ok:
                    rec["reason"] = "hos_break"
                    rec["ok"] = False
                trials.append(rec)
                if rec["ok"]:
                    accepted_any = True
                    better = False
                    if best.get("min_soc") is None:
                        better = True
                    elif rec["min_soc"] is not None and rec["min_soc"] > float(best["min_soc"]) + 1e-12:
                        better = True
                    elif rec["min_soc"] is not None and abs(rec["min_soc"] - float(best["min_soc"])) <= 1e-12:
                        if float(rec.get("grid_kwh") or 1e9) < float(best.get("grid_kwh") or 1e9):
                            better = True
                        elif float(rec.get("grid_kwh") or 1e9) == float(best.get("grid_kwh") or 1e9):
                            if float(rec.get("arrival_s") or 1e18) < float(best.get("arrival_s") or 1e18):
                                better = True
                    if better:
                        best = dict(rec)
                        best["reason"] = "selected"
            if not accepted_any and de == int(charge_act["delta_e_kwh"]):
                pass
        orig_margin = None if baseline["min_soc"] is None else (float(baseline["min_soc"]) - 0.10) * 100
        new_margin = None if best.get("min_soc") is None else (float(best["min_soc"]) - 0.10) * 100
        chosen.append(
            {
                "pair_id": pair["pair_id"],
                "vehicle_key": vehicle,
                "od_id": od,
                "soc_frac": soc,
                "succ_infra": pair["succ_infra"],
                "original_min_soc": baseline["min_soc"],
                "new_min_soc": best.get("min_soc"),
                "original_margin_pp": orig_margin,
                "new_margin_pp": new_margin,
                "delta_margin_pp": None if orig_margin is None or new_margin is None else new_margin - orig_margin,
                "baseline_grid_kwh": baseline.get("grid_kwh"),
                "new_grid_kwh": best.get("grid_kwh"),
                "added_grid_kwh": None
                if best.get("grid_kwh") is None or baseline.get("grid_kwh") is None
                else float(best["grid_kwh"]) - float(baseline["grid_kwh"]),
                "physical_elapsed_diff_s": best.get("delay_s"),
                "original_charge_kwh": baseline["delta_e_kwh"],
                "new_charge_kwh": best.get("delta_e_kwh"),
                "original_wait_steps": orig_wait,
                "new_wait_steps": best.get("wait_steps"),
                "reaches_15pct": bool(best.get("min_soc") is not None and float(best["min_soc"]) >= 0.15),
                "no_available_wait": orig_wait == 0,
                "routing_scope": "fixed_stop_same_drive_arcs",
                "verification": best.get("reason"),
            }
        )
        print(pair["pair_id"], chosen[-1]["original_min_soc"], "->", chosen[-1]["new_min_soc"], flush=True)

    def wcsv(path: Path, data: list[dict]) -> None:
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=sorted({k for r in data for k in r}))
            w.writeheader()
            w.writerows(data)

    wcsv(out / "reserve_trials.csv", trials)
    wcsv(out / "reserve_flexibility.csv", chosen)
    (out / "reserve_summary.json").write_text(json.dumps(chosen, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
