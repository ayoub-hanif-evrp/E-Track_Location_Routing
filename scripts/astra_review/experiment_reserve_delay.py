#!/usr/bin/env python3
"""Allow +5/+10/+20 min stationary budget for transitions that stay below 15%."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import math

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.optimization.resource_transitions import apply_charge, apply_wait  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402
from astra_review.eval_ops import prepare_protocol, read_csv, replay_actions, write_csv  # noqa: E402
from astra_review.experiment_reserve import (  # noqa: E402
    PAIRS,
    _verified_witness,
    prefix_to_first_charge,
    rows,
)
from astra_review.ops_instance import operational_instance  # noqa: E402
from astra_review.paths import ART, PRIMARY_GEOMETRY, RUN, primary_panel_csv, reserve_flexibility_csv  # noqa: E402
from astra_review.session import prepared_parts  # noqa: E402

ALLOWANCES_MIN = (5, 10, 20)


def main() -> int:
    flex_path = reserve_flexibility_csv()
    if flex_path is None:
        print("reserve flexibility table missing; delay experiment blocked")
        return 1
    flex = read_csv(flex_path)
    need = {r["pair_id"] for r in flex if str(r.get("reaches_15pct")).lower() not in {"true", "1"}}
    out = RUN / "phase3" / "reserve"
    out.mkdir(parents=True, exist_ok=True)
    panel = {r["physical_key"]: r for r in read_csv(primary_panel_csv())}
    index = {r["physical_key"]: r for r in read_csv(ART / "phase2" / "panel_index.csv")}
    packs = {}
    chosen = []
    trials = []
    n_prep = 0
    for pair in rows(PAIRS):
        if pair["pair_id"] not in need:
            continue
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
        prepared_parts(pack)
        installed = installed_ids_for_infra(pair["succ_infra"])
        inst, _ = operational_instance(pack, installed=installed, name=f"delay|{pair['pair_id']}")
        _trace_path, solver, physical_key = _verified_witness(pair, panel, index)
        baseline = replay_actions(pack, installed, solver, refrigeration_on=True, name=f"delay0|{pair['pair_id']}")
        if not baseline.get("replay_ok") or baseline.get("elapsed_min") is None:
            print(pair["pair_id"], "baseline_invalid", baseline.get("first_violation"), flush=True)
            return 2
        orig_arr = float(baseline["elapsed_min"]) * 60.0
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
                    new_actions = list(prefix) + [dict(ch.label.action)]
                    if w > 0:
                        wr = apply_wait(inst, ch.label, w, nid + 1)
                        if not wr.ok or wr.label is None:
                            continue
                        new_actions.append(dict(wr.label.action))
                    new_actions.extend(rest)
                    fx = replay_actions(
                        pack,
                        installed,
                        new_actions,
                        refrigeration_on=True,
                        name=f"delay|{pair['pair_id']}|{allow}|{de}|{w}",
                    )
                    arr = None if fx.get("elapsed_min") is None else float(fx["elapsed_min"]) * 60.0
                    delay = None if arr is None else arr - orig_arr
                    ok = bool(fx.get("replay_ok") and delay is not None and delay <= allow * 60 + 1.0)
                    rec = {
                        "pair_id": pair["pair_id"],
                        "physical_key": physical_key,
                        "allowance_min": allow,
                        "realizable_grid_min": extra_steps * ts,
                        "delta_e_kwh": de,
                        "charge_steps": charge_steps,
                        "wait_steps": w,
                        "min_soc": fx.get("min_soc"),
                        "delay_s": delay,
                        "grid_kwh": ch.label.action.get("grid_kwh"),
                        "charge_ok": fx.get("charge_ok"),
                        "hos_ok": fx.get("hos_ok"),
                        "ok": ok,
                    }
                    trials.append(rec)
                    if ok:
                        if best is None or float(rec["min_soc"]) > float(best["min_soc"]) + 1e-12:
                            best = rec
                        elif abs(float(rec["min_soc"]) - float(best["min_soc"])) <= 1e-12 and float(
                            rec["grid_kwh"] or 1e9
                        ) < float(best["grid_kwh"] or 1e9):
                            best = rec
            chosen.append(
                {
                    "pair_id": pair["pair_id"],
                    "physical_key": physical_key,
                    "allowance_min": allow,
                    "realizable_grid_min": extra_steps * ts,
                    "best_min_soc": None if best is None else best["min_soc"],
                    "reaches_15pct": bool(best is not None and float(best["min_soc"]) >= 0.15),
                    "added_grid_kwh": None if best is None else best.get("grid_kwh"),
                    "delay_s": None if best is None else best.get("delay_s"),
                    "new_charge_kwh": None if best is None else best.get("delta_e_kwh"),
                    "new_wait_steps": None if best is None else best.get("wait_steps"),
                    "geometry": PRIMARY_GEOMETRY,
                }
            )
            print(pair["pair_id"], allow, chosen[-1]["best_min_soc"], chosen[-1]["reaches_15pct"], flush=True)
    write_csv(out / "reserve_delay_trials.csv", trials)
    write_csv(out / "reserve_delay_flexibility.csv", chosen)
    summary = {"n": len(chosen), "n_prepare": n_prep, "needed_pairs": sorted(need), "rows": chosen}
    (out / "reserve_delay_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return 0 if chosen or not need else 2


if __name__ == "__main__":
    raise SystemExit(main())
