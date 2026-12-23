#!/usr/bin/env python3
"""Panel-wide cooling-off contrast after recording the cohort cost."""
from __future__ import annotations

import json
import time

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import (  # noqa: E402
    load_ckpt,
    prepare_protocol,
    read_csv,
    replay_actions,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.paths import ART, ROOT  # noqa: E402
from astra_review.session import load_solver_actions  # noqa: E402
from witness_certify_declared_infra import installed_ids_for_infra  # noqa: E402


def main() -> int:
    prior = json.loads((ART / "phase3" / "thermal" / "thermal_summary.json").read_text(encoding="utf-8"))
    out = ART / "phase3" / "thermal_panel"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    cost = {
        "prior_cohort_cells": prior.get("n_cells"),
        "prior_cohort_wall_s": prior.get("wall_s"),
        "planned_panel_keys": 136,
        "decision": "expand cooling-off across the primary panel after recording cohort cost",
    }
    (out / "expansion_cost.json").write_text(json.dumps(cost, indent=2), encoding="utf-8")

    panel = read_csv(ART / "phase2" / "panel_results.csv")
    index = {r["physical_key"]: r for r in read_csv(ART / "phase2" / "panel_index.csv")}
    rows = []
    n_prep = n_replay = n_solve = 0
    t0 = time.perf_counter()
    packs = {}
    for rec in panel:
        key = rec["physical_key"]
        path = ckpt / f"{key.replace('|', '_')}.json"
        cached = load_ckpt(path)
        if cached:
            rows.append(cached)
            continue
        setup = (rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))
        if setup not in packs:
            packs[setup] = prepare_protocol(
                vehicle_key=setup[0],
                od_id=setup[1],
                soc=setup[2],
                refrigeration_on=False,
            )
            n_prep += 1
        pack = packs[setup]
        installed = installed_ids_for_infra(rec["infra_tag"])
        row = {
            "physical_key": key,
            "vehicle_key": rec["vehicle_key"],
            "od_id": rec["od_id"],
            "soc_frac": rec["soc_frac"],
            "infra_tag": rec["infra_tag"],
            "cooling_on_disposition": rec["disposition"],
            "refrigeration_on": False,
        }
        evid = (index.get(key) or {}).get("evidence_path")
        if rec["disposition"] == "F" and evid:
            try:
                actions = load_solver_actions(ROOT / evid)
                fx = replay_actions(
                    pack,
                    installed,
                    actions,
                    refrigeration_on=False,
                    name=f"cooloff|{key}",
                )
                n_replay += 1
                if fx.get("replay_ok"):
                    row.update(
                        {
                            "disposition": "F",
                            "reason": "cooling_on_witness_replays_with_cooling_off",
                            "evidence_level": "fresh_replay",
                            "min_soc": fx.get("min_soc"),
                            "elapsed_min": fx.get("elapsed_min"),
                            "charge_min_phys": fx.get("charge_min_phys"),
                        }
                    )
                    save_ckpt(path, row)
                    rows.append(row)
                    print("F", key, row["reason"], flush=True)
                    continue
            except Exception as exc:  # noqa: BLE001
                row["replay_error"] = str(exc)
        solved = solve_installed(pack, installed, refrigeration_on=False)
        n_solve += 1
        row.update(
            {
                "disposition": solved["disposition"],
                "reason": solved["reason"],
                "evidence_level": solved["evidence_level"],
                "min_soc": solved.get("min_soc"),
                "elapsed_min": None,
                "charge_min_phys": solved.get("charge_min_phys"),
                "solver_status": solved.get("solver_status"),
                "termination_reason": solved.get("termination_reason"),
                "n_expansions": solved.get("n_expansions"),
            }
        )
        save_ckpt(path, row)
        rows.append(row)
        print(row["disposition"], key, row["reason"], flush=True)

    write_csv(out / "cooling_off_panel.csv", rows)
    pairs = []
    by_key = {r["physical_key"]: r for r in rows}
    for rec in panel:
        off = by_key[rec["physical_key"]]
        on_d, off_d = rec["disposition"], off["disposition"]
        if on_d == "F" and off_d == "F":
            cat = "both"
        elif on_d == "I" and off_d == "I":
            cat = "neither"
        elif on_d == "F" and off_d == "I":
            cat = "on_only"
        elif on_d == "I" and off_d == "F":
            cat = "off_only"
        else:
            cat = "unresolved"
        pairs.append(
            {
                "physical_key": rec["physical_key"],
                "cooling_on": on_d,
                "cooling_off": off_d,
                "category": cat,
            }
        )
    write_csv(out / "cooling_off_pairs.csv", pairs)
    summary = {
        "n": len(rows),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "wall_s": time.perf_counter() - t0,
        "categories": {k: sum(1 for r in pairs if r["category"] == k) for k in ("both", "on_only", "off_only", "neither", "unresolved")},
        "prior_cost": cost,
    }
    (out / "cooling_off_panel_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
