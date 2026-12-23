#!/usr/bin/env python3
"""Allow +5/+10/+20 min stationary budget for transitions that stay below 15%."""
from __future__ import annotations

import csv
import json
import math

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.experiment_reserve import (  # noqa: E402
    PAIRS,
    apply_one,
    hos_ok,
    physical_arrival_s,
    prefix_to_first_charge,
    rows,
    start_label,
)
from astra_review.ops_instance import operational_instance
from astra_review.paths import ART, ROOT
from astra_review.session import load_solver_actions, prepared_parts
from protocol_prepare import prepare_mission
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute
from morocco_etruck.optimization.replay import replay_solution
from morocco_etruck.optimization.resource_transitions import apply_charge, apply_wait
from witness_certify_declared_infra import installed_ids_for_infra

# Importing experiment_reserve helpers is enough; delay allowances in 2-min steps.
ALLOWANCES_MIN = (5, 10, 20)


def main() -> int:
    flex = list(csv.DictReader((ART / "phase3" / "reserve" / "reserve_flexibility.csv").open(encoding="utf-8")))
    need = {r["pair_id"] for r in flex if str(r["reaches_15pct"]).lower() not in {"true", "1"}}
    out = ART / "phase3" / "reserve"
    packs = {}
    chosen = []
    trials = []
    for pair in rows(PAIRS):
        if pair["pair_id"] not in need:
            continue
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
        inst, _ = operational_instance(pack, installed=installed_ids_for_infra(pair["succ_infra"]), name=f"delay|{pair['pair_id']}")
        solver = load_solver_actions(ROOT / pair["b3_trace_path"])
        orig_arr = physical_arrival_s(ROOT / pair["b3_trace_path"])
        prefix, idx, lab_arr = prefix_to_first_charge(inst, solver)
        suffix = solver[idx + 1 :]
        orig_wait = 0
        rest = []
        for a in suffix:
            if a.get("type") == "WAIT" and orig_wait == 0 and not rest:
                orig_wait = int(a["steps"])
            else:
                rest.append(a)
        orig_charge_steps = int(solver[idx]["steps"])
        orig_stat = orig_charge_steps + orig_wait
        q = max(1, int(inst.energy_quantum_kwh))
        headroom = inst.E_truck_cap - lab_arr.E_truck
        ts = int(inst.time_step_min)
        for allow in ALLOWANCES_MIN:
            extra_steps = int(math.ceil(allow / ts))
            budget = orig_stat + extra_steps
            best = None
            nid = len(prefix) + 1
            for de in range(q, headroom + 1, q):
                ch = apply_charge(inst, lab_arr, de, nid)
                if not ch.ok or ch.label is None:
                    continue
                charge_steps = int(ch.label.t - lab_arr.t)
                max_wait = max(0, budget - charge_steps)
                wait_choices = sorted({0, max_wait, min(orig_wait, max_wait)})
                for w in wait_choices:
                    lab2 = ch.label
                    new_actions = list(prefix) + [dict(ch.label.action)]
                    if w > 0:
                        wr = apply_wait(inst, lab2, w, nid + 1)
                        if not wr.ok or wr.label is None:
                            continue
                        new_actions.append(dict(wr.label.action))
                    new_actions.extend(rest)
                    drep = replay_solution(inst, new_actions)
                    crep, extras = continuous_replay_multiroute(ctx, inst, new_actions, emit_trace=True)
                    arr = float(extras.action_trace[-1]["t_end_s"]) if extras.action_trace else None
                    delay = None if arr is None else arr - orig_arr
                    ok = bool(
                        drep.ok
                        and crep.ok
                        and hos_ok(list(extras.action_trace or []))
                        and delay is not None
                        and delay <= allow * 60 + 1e-6
                    )
                    rec = {
                        "pair_id": pair["pair_id"],
                        "allowance_min": allow,
                        "realizable_grid_min": extra_steps * ts,
                        "delta_e_kwh": de,
                        "charge_steps": charge_steps,
                        "wait_steps": w,
                        "min_soc": getattr(extras, "min_soc", None),
                        "delay_s": delay,
                        "grid_kwh": ch.label.action.get("grid_kwh"),
                        "ok": ok,
                    }
                    trials.append(rec)
                    if ok:
                        if best is None or float(rec["min_soc"]) > float(best["min_soc"]) + 1e-12:
                            best = rec
                        elif abs(float(rec["min_soc"]) - float(best["min_soc"])) <= 1e-12 and float(rec["grid_kwh"] or 1e9) < float(best["grid_kwh"] or 1e9):
                            best = rec
            chosen.append(
                {
                    "pair_id": pair["pair_id"],
                    "allowance_min": allow,
                    "realizable_grid_min": extra_steps * ts,
                    "best_min_soc": None if best is None else best["min_soc"],
                    "reaches_15pct": bool(best is not None and float(best["min_soc"]) >= 0.15),
                    "added_grid_kwh": None if best is None else best.get("grid_kwh"),
                    "delay_s": None if best is None else best.get("delay_s"),
                    "new_charge_kwh": None if best is None else best.get("delta_e_kwh"),
                    "new_wait_steps": None if best is None else best.get("wait_steps"),
                }
            )
            print(pair["pair_id"], allow, chosen[-1]["best_min_soc"], chosen[-1]["reaches_15pct"], flush=True)
    def wcsv(path, data):
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=sorted({k for r in data for k in r}))
            w.writeheader()
            w.writerows(data)
    wcsv(out / "reserve_delay_trials.csv", trials)
    wcsv(out / "reserve_delay_flexibility.csv", chosen)
    (out / "reserve_delay_summary.json").write_text(json.dumps(chosen, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
