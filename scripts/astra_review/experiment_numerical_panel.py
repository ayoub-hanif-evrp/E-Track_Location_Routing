#!/usr/bin/env python3
"""(1 kWh, 1 min) numerical check on the primary panel. Witness replay before a new search."""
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
    out = ART / "phase3" / "numerical_panel"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    panel = read_csv(ART / "phase2" / "panel_results.csv")
    index = {r["physical_key"]: r for r in read_csv(ART / "phase2" / "panel_index.csv")}
    trans = {}
    tpath = ART / "phase3" / "numerical" / "numerical_resolution.csv"
    if tpath.is_file():
        for r in read_csv(tpath):
            if str(r["q_kwh"]) in {"1", "1.0"} and str(r["time_step_min"]) in {"1", "1.0"}:
                trans[(r["vehicle_key"], r["od_id"], str(float(r["soc_frac"])), r["infra_tag"])] = r
    rows = []
    n_prep = n_replay = n_solve = n_reuse = 0
    t0 = time.perf_counter()
    packs = {}
    for rec in panel:
        key = rec["physical_key"]
        path = ckpt / f"{key.replace('|', '_')}.json"
        cached = load_ckpt(path)
        if cached:
            rows.append(cached)
            continue
        tkey = (rec["vehicle_key"], rec["od_id"], str(float(rec["soc_frac"])), rec["infra_tag"])
        if tkey in trans and trans[tkey]["disposition"] in {"F", "I"}:
            src = trans[tkey]
            row = {
                "physical_key": key,
                "vehicle_key": rec["vehicle_key"],
                "od_id": rec["od_id"],
                "soc_frac": rec["soc_frac"],
                "infra_tag": rec["infra_tag"],
                "q_kwh": 1,
                "time_step_min": 1,
                "disposition": src["disposition"],
                "reason": "reused_transition_grid",
                "evidence_level": "proven_equivalent_reuse",
                "min_soc": src.get("min_soc"),
                "primary_disposition": rec["disposition"],
            }
            n_reuse += 1
            save_ckpt(path, row)
            rows.append(row)
            continue
        setup = (rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))
        if setup not in packs:
            packs[setup] = prepare_protocol(vehicle_key=setup[0], od_id=setup[1], soc=setup[2], q=1, time_step_min=1)
            n_prep += 1
        pack = packs[setup]
        installed = installed_ids_for_infra(rec["infra_tag"])
        row = {
            "physical_key": key,
            "vehicle_key": rec["vehicle_key"],
            "od_id": rec["od_id"],
            "soc_frac": rec["soc_frac"],
            "infra_tag": rec["infra_tag"],
            "q_kwh": 1,
            "time_step_min": 1,
            "primary_disposition": rec["disposition"],
        }
        evid = (index.get(key) or {}).get("evidence_path")
        if rec["disposition"] == "F" and evid:
            try:
                fx = replay_actions(
                    pack,
                    installed,
                    load_solver_actions(ROOT / evid),
                    refrigeration_on=True,
                    name=f"q11|{key}",
                )
                n_replay += 1
                if fx.get("replay_ok"):
                    row.update(
                        {
                            "disposition": "F",
                            "reason": "primary_witness_replays_on_1kwh_1min",
                            "evidence_level": "fresh_replay",
                            "min_soc": fx.get("min_soc"),
                        }
                    )
                    save_ckpt(path, row)
                    rows.append(row)
                    print("F", key, row["reason"], flush=True)
                    continue
            except Exception as exc:  # noqa: BLE001
                row["replay_error"] = str(exc)
        # Do not repeat the unchanged U5 timeout. Search remaining keys.
        if tkey in trans and trans[tkey]["disposition"] == "U":
            row.update(
                {
                    "disposition": "U",
                    "reason": "kept_unresolved_transition_timeout",
                    "evidence_level": "unresolved",
                    "min_soc": None,
                }
            )
            save_ckpt(path, row)
            rows.append(row)
            print("U", key, row["reason"], flush=True)
            continue
        solved = solve_installed(pack, installed, refrigeration_on=True)
        n_solve += 1
        row.update(
            {
                "disposition": solved["disposition"],
                "reason": solved["reason"],
                "evidence_level": solved["evidence_level"],
                "min_soc": solved.get("min_soc"),
                "objective": solved.get("objective"),
                "solver_status": solved.get("solver_status"),
                "termination_reason": solved.get("termination_reason"),
                "n_expansions": solved.get("n_expansions"),
            }
        )
        save_ckpt(path, row)
        rows.append(row)
        print(row["disposition"], key, row["reason"], flush=True)

    write_csv(out / "numerical_panel.csv", rows)
    summary = {
        "n": len(rows),
        "F": sum(1 for r in rows if r["disposition"] == "F"),
        "I": sum(1 for r in rows if r["disposition"] == "I"),
        "U": sum(1 for r in rows if r["disposition"] == "U"),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "n_reuse": n_reuse,
        "wall_s": time.perf_counter() - t0,
        "note": "Primary (2,2) witness replay is attempted first. Unchanged U5 timeout is not repeated.",
    }
    (out / "numerical_panel_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
