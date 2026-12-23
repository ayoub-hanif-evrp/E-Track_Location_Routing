#!/usr/bin/env python3
"""15% reserve panel: reuse tighter negatives and already-safe witnesses; reoptimize the rest."""
from __future__ import annotations

import json
import time

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import load_ckpt, prepare_protocol, read_csv, replay_actions, save_ckpt, solve_installed, write_csv
from astra_review.paths import ART, ROOT
from astra_review.session import load_solver_actions
from witness_certify_declared_infra import installed_ids_for_infra


def main() -> int:
    out = ART / "phase3" / "reserve15"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    panel = read_csv(ART / "phase2" / "panel_results.csv")
    index = {r["physical_key"]: r for r in read_csv(ART / "phase2" / "panel_index.csv")}
    rows = []
    n_prep = n_replay = n_solve = n_reuse = 0
    t0 = time.perf_counter()
    packs = {}
    for rec in panel:
        key = rec["physical_key"]
        cpath = ckpt / f"{key.replace('|', '_')}.json"
        cached = load_ckpt(cpath)
        if cached:
            rows.append(cached)
            continue
        base = {
            "physical_key": key,
            "vehicle_key": rec["vehicle_key"],
            "od_id": rec["od_id"],
            "soc_frac": rec["soc_frac"],
            "infra_tag": rec["infra_tag"],
            "primary_disposition": rec["disposition"],
            "primary_min_soc": rec.get("min_soc"),
        }
        if rec["disposition"] == "I":
            row = {
                **base,
                "disposition": "I",
                "reason": "reused_10pct_exhausted_negative_under_tighter_reserve",
                "evidence_level": "proven_equivalent_reuse",
                "min_soc": None,
            }
            n_reuse += 1
        elif rec["disposition"] == "F" and rec.get("min_soc") not in {None, ""} and float(rec["min_soc"]) + 1e-12 >= 0.15:
            row = {
                **base,
                "disposition": "F",
                "reason": "reused_primary_witness_already_at_or_above_15pct",
                "evidence_level": "proven_equivalent_reuse",
                "min_soc": rec.get("min_soc"),
            }
            n_reuse += 1
        else:
            setup = (rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))
            if setup not in packs:
                packs[setup] = prepare_protocol(
                    vehicle_key=setup[0],
                    od_id=setup[1],
                    soc=setup[2],
                    soc_min=0.15,
                )
                n_prep += 1
            pack = packs[setup]
            installed = installed_ids_for_infra(rec["infra_tag"])
            evid = index[key].get("evidence_path")
            replay_ok = False
            if evid:
                try:
                    actions = load_solver_actions(ROOT / evid)
                    fx = replay_actions(pack, installed, actions, refrigeration_on=True, name=f"r15|{key}")
                    n_replay += 1
                    replay_ok = bool(fx.get("replay_ok")) and fx.get("min_soc") is not None and float(fx["min_soc"]) + 1e-12 >= 0.15
                    if replay_ok:
                        row = {
                            **base,
                            "disposition": "F",
                            "reason": "primary_witness_replayed_at_15pct",
                            "evidence_level": "fresh_replay",
                            "min_soc": fx.get("min_soc"),
                        }
                except Exception as exc:  # noqa: BLE001
                    replay_ok = False
                    base["replay_error"] = f"{type(exc).__name__}:{exc}"
            if not replay_ok:
                solved = solve_installed(pack, installed, refrigeration_on=True)
                n_solve += 1
                row = {
                    **base,
                    "disposition": solved["disposition"],
                    "reason": solved["reason"],
                    "evidence_level": solved["evidence_level"],
                    "min_soc": solved.get("min_soc"),
                    "objective": solved.get("objective"),
                    "termination_reason": solved.get("termination_reason"),
                    "n_expansions": solved.get("n_expansions"),
                }
            print(row["disposition"], key, row["reason"], flush=True)
        save_ckpt(cpath, row)
        rows.append(row)
    write_csv(out / "reserve15_panel.csv", rows)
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
        "by_infra": {},
    }
    for tag in ("I0", "I1", "I2", "I3"):
        grp = [r for r in rows if r["infra_tag"] == tag]
        summary["by_infra"][tag] = {
            "F": sum(1 for r in grp if r["disposition"] == "F"),
            "I": sum(1 for r in grp if r["disposition"] == "I"),
            "U": sum(1 for r in grp if r["disposition"] == "U"),
            "N": len(grp),
        }
    (out / "reserve15_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
