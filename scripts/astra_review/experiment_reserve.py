#!/usr/bin/env python3
"""No-delay reserve recovery on the seven historical transitions.

Uses corrected geometry, the verified primary panel, independent charge checks
and the same discrete charge/wait rules as search. Fixed-stop scope only.
"""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.optimization.operational_schedule import (  # noqa: E402
    validate_schedule_from_replay_trace,
)
from morocco_etruck.optimization.resource_transitions import (  # noqa: E402
    Label,
    apply_charge,
    apply_drive,
    apply_wait,
)
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402
from astra_review.eval_ops import prepare_protocol, read_csv, replay_actions, write_csv  # noqa: E402
from astra_review.ops_instance import operational_instance  # noqa: E402
from astra_review.paths import ART, PRIMARY_GEOMETRY, ROOT, RUN, primary_panel_csv  # noqa: E402
from astra_review.session import load_solver_actions, prepared_parts  # noqa: E402

PAIRS = ROOT / "results/final_evidence/experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
TOL_S = 1.0
TOL_SOC = 1e-6


def rows(path: Path):
    return read_csv(path)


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


def hos_ok(trace: list[dict]) -> bool:
    try:
        sched = validate_schedule_from_replay_trace(trace)
        return bool(sched.ok)
    except Exception:
        return False


def _panel_index() -> dict[str, dict]:
    path = ART / "phase2" / "panel_index.csv"
    return {r["physical_key"]: r for r in read_csv(path)}


def _verified_witness(pair: dict, panel: dict[str, dict], index: dict[str, dict]) -> tuple[Path, list[dict], str]:
    key = f"{pair['vehicle_key']}|{pair['od_id']}|{float(pair['soc_frac'])}|{pair['succ_infra']}"
    rec = panel.get(key)
    if rec is None:
        raise RuntimeError(f"missing verified primary row {key}")
    if rec["disposition"] != "F":
        raise RuntimeError(f"transition successor is not verified F: {key} {rec['disposition']}")
    evid = index.get(key, {}).get("evidence_path") or pair.get("b3_trace_path")
    if not evid:
        raise RuntimeError(f"no witness path for {key}")
    path = ROOT / evid
    return path, load_solver_actions(path), key


def classify_outcome(*, orig_wait: int, orig_charge_steps: int, orig_charge_kwh: int, best: dict, orig_min: float | None) -> str:
    if best.get("verification") == "baseline_invalid":
        return "failed_verification"
    if best.get("reason") not in {None, "original_retained", "selected"} and not best.get("ok", True):
        return "failed_verification"
    new_min = best.get("min_soc")
    gained = orig_min is not None and new_min is not None and float(new_min) > float(orig_min) + TOL_SOC
    if not gained:
        return "no_available_wait" if orig_wait == 0 else "no_gain"
    new_wait = int(best.get("wait_steps") or 0)
    new_charge_steps = int(best.get("charge_steps") or orig_charge_steps)
    new_de = int(best.get("delta_e_kwh") or orig_charge_kwh)
    if orig_wait > 0 and new_wait < orig_wait:
        return "wait_conversion"
    if new_de > orig_charge_kwh and new_charge_steps == orig_charge_steps:
        return "extra_charge_same_rounded_duration"
    if new_de > orig_charge_kwh:
        return "extra_charge"
    return "wait_conversion" if orig_wait > 0 else "no_gain"


def main() -> int:
    out = RUN / "phase3" / "reserve"
    out.mkdir(parents=True, exist_ok=True)
    panel = {r["physical_key"]: r for r in read_csv(primary_panel_csv())}
    index = _panel_index()
    trials = []
    chosen = []
    packs = {}
    n_prep = 0
    failed = 0
    for pair in rows(PAIRS):
        vehicle = pair["vehicle_key"]
        od = pair["od_id"]
        soc = float(pair["soc_frac"])
        setup = (vehicle, od, soc)
        if setup not in packs:
            packs[setup] = prepare_protocol(
                vehicle_key=vehicle,
                od_id=od,
                soc=soc,
                geometry_version=PRIMARY_GEOMETRY,
            )
            n_prep += 1
        pack = packs[setup]
        ctx, tmpl, cfg, meta = prepared_parts(pack)
        installed = installed_ids_for_infra(pair["succ_infra"])
        inst, permitted = operational_instance(pack, installed=installed, name=f"reserve|{pair['pair_id']}")
        trace_path, solver, physical_key = _verified_witness(pair, panel, index)
        baseline_fx = replay_actions(pack, installed, solver, refrigeration_on=True, name=f"reserve0|{pair['pair_id']}")
        orig_arr = float(baseline_fx["elapsed_min"]) * 60.0 if baseline_fx.get("elapsed_min") is not None else None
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
            "min_soc": baseline_fx.get("min_soc"),
            "arrival_s": orig_arr,
            "grid_kwh": charge_act.get("grid_kwh"),
            "ok": bool(baseline_fx.get("replay_ok")),
            "charge_ok": baseline_fx.get("charge_ok"),
            "hos_ok": baseline_fx.get("hos_ok"),
            "delay_s": 0.0,
        }
        trials.append(baseline)
        if not baseline["ok"]:
            failed += 1
            chosen.append(
                {
                    "pair_id": pair["pair_id"],
                    "physical_key": physical_key,
                    "vehicle_key": vehicle,
                    "od_id": od,
                    "soc_frac": soc,
                    "succ_infra": pair["succ_infra"],
                    "original_min_soc": baseline["min_soc"],
                    "new_min_soc": None,
                    "verification": "baseline_invalid",
                    "outcome_class": "failed_verification",
                    "geometry": PRIMARY_GEOMETRY,
                    "first_violation": baseline_fx.get("first_violation"),
                }
            )
            print(pair["pair_id"], "baseline_invalid", baseline_fx.get("first_violation"), flush=True)
            continue
        best = dict(baseline)
        best["reason"] = "original_retained"
        best["ok"] = True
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
            max_wait = max(0, orig_stat - charge_steps)
            wait_choices = [0]
            if max_wait > 0:
                wait_choices.append(max_wait)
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
                fx = replay_actions(pack, installed, new_actions, refrigeration_on=True, name=f"reserve|{pair['pair_id']}|{de}|{w}")
                arr = None if fx.get("elapsed_min") is None else float(fx["elapsed_min"]) * 60.0
                delay = None if arr is None or orig_arr is None else arr - orig_arr
                rec = {
                    "pair_id": pair["pair_id"],
                    "kind": "trial",
                    "delta_e_kwh": de,
                    "charge_steps": charge_steps,
                    "wait_steps": w,
                    "grid_kwh": ch.label.action.get("grid_kwh"),
                    "min_soc": fx.get("min_soc"),
                    "arrival_s": arr,
                    "delay_s": delay,
                    "discrete_ok": fx.get("discrete_ok"),
                    "continuous_ok": fx.get("continuous_ok"),
                    "hos_ok": fx.get("hos_ok"),
                    "charge_ok": fx.get("charge_ok"),
                    "ok": bool(fx.get("replay_ok") and delay is not None and abs(delay) <= TOL_S),
                    "reason": None if fx.get("replay_ok") else fx.get("first_violation"),
                }
                if delay is not None and abs(delay) > TOL_S:
                    rec["reason"] = "arrival_changed"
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
        outcome = classify_outcome(
            orig_wait=orig_wait,
            orig_charge_steps=orig_charge_steps,
            orig_charge_kwh=int(charge_act["delta_e_kwh"]),
            best=best,
            orig_min=baseline["min_soc"],
        )
        row = {
            "pair_id": pair["pair_id"],
            "physical_key": physical_key,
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
            "original_charge_steps": orig_charge_steps,
            "new_charge_steps": best.get("charge_steps"),
            "reaches_15pct": bool(best.get("min_soc") is not None and float(best["min_soc"]) >= 0.15),
            "no_available_wait": orig_wait == 0,
            "routing_scope": "fixed_stop_same_drive_arcs",
            "search_scope": "first_charge_wait_reallocation_no_delay",
            "tolerance_s": TOL_S,
            "verification": best.get("reason"),
            "outcome_class": outcome,
            "geometry": PRIMARY_GEOMETRY,
            "charge_ok": best.get("charge_ok", baseline.get("charge_ok")),
            "hos_ok": best.get("hos_ok", baseline.get("hos_ok")),
        }
        chosen.append(row)
        print(pair["pair_id"], chosen[-1]["original_min_soc"], "->", chosen[-1]["new_min_soc"], outcome, flush=True)

    write_csv(out / "reserve_trials.csv", trials)
    write_csv(out / "reserve_flexibility.csv", chosen)
    summary = {
        "n": len(chosen),
        "n_prepare": n_prep,
        "failed_verification": failed + sum(1 for r in chosen if r.get("outcome_class") == "failed_verification"),
        "reaches_15pct": sum(1 for r in chosen if r.get("reaches_15pct") is True),
        "same_arrival": sum(
            1
            for r in chosen
            if r.get("physical_elapsed_diff_s") is not None and abs(float(r["physical_elapsed_diff_s"])) <= TOL_S
        ),
        "geometry": PRIMARY_GEOMETRY,
        "scope": "fixed_stop_first_charge_reallocation; not a global optimality claim",
        "rows": chosen,
    }
    (out / "reserve_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in summary if k != "rows"}, indent=2))
    return 0 if summary["failed_verification"] == 0 and len(chosen) == 7 else 2


if __name__ == "__main__":
    raise SystemExit(main())
