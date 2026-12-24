#!/usr/bin/env python3
"""Integer-grid resolution checks on the seven transitions."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import load_ckpt, prepare_protocol, save_ckpt, solve_installed, write_csv
from astra_review.paths import ART, FE
from astra_review.declared_infra import installed_ids_for_infra

GRIDS = [(2, 2), (1, 2), (2, 1), (1, 1)]


def main() -> int:
    import csv

    pairs = list(csv.DictReader((FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv").open(encoding="utf-8-sig")))
    out = ART / "phase3" / "numerical"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    rows = []
    t0 = time.perf_counter()
    n_prep = n_solve = 0
    for pair in pairs:
        for q, ts in GRIDS:
            cell = f"{pair['pair_id']}|q{q}|t{ts}"
            path = ckpt / f"{cell.replace('|', '_')}.json"
            cached = load_ckpt(path)
            if cached:
                rows.append(cached)
                continue
            if q == 2 and ts == 2:
                panel = list(csv.DictReader((ART / "phase2" / "panel_results.csv").open(encoding="utf-8")))
                prow = next(
                    r
                    for r in panel
                    if r["vehicle_key"] == pair["vehicle_key"]
                    and r["od_id"] == pair["od_id"]
                    and float(r["soc_frac"]) == float(pair["soc_frac"])
                    and r["infra_tag"] == pair["succ_infra"]
                )
                row = {
                    "pair_id": pair["pair_id"],
                    "vehicle_key": pair["vehicle_key"],
                    "od_id": pair["od_id"],
                    "soc_frac": pair["soc_frac"],
                    "infra_tag": pair["succ_infra"],
                    "q_kwh": q,
                    "time_step_min": ts,
                    "disposition": prow["disposition"],
                    "reason": "reused_primary_2kwh_2min",
                    "min_soc": prow.get("min_soc"),
                    "objective": prow.get("objective"),
                    "charge_min_phys": None,
                    "n_expansions": None,
                    "termination_reason": prow.get("reason"),
                    "evidence_level": "proven_equivalent_reuse",
                }
                save_ckpt(path, row)
                rows.append(row)
                print(row["disposition"], cell, row["reason"], flush=True)
                continue
            pack = prepare_protocol(
                vehicle_key=pair["vehicle_key"],
                od_id=pair["od_id"],
                soc=float(pair["soc_frac"]),
                q=q,
                time_step_min=ts,
            )
            n_prep += 1
            solved = solve_installed(pack, installed_ids_for_infra(pair["succ_infra"]), refrigeration_on=True)
            n_solve += 1
            row = {
                "pair_id": pair["pair_id"],
                "vehicle_key": pair["vehicle_key"],
                "od_id": pair["od_id"],
                "soc_frac": pair["soc_frac"],
                "infra_tag": pair["succ_infra"],
                "q_kwh": q,
                "time_step_min": ts,
                "disposition": solved["disposition"],
                "reason": solved["reason"],
                "min_soc": solved.get("min_soc"),
                "objective": solved.get("objective"),
                "charge_min_phys": solved.get("charge_min_phys"),
                "n_expansions": solved.get("n_expansions"),
                "termination_reason": solved.get("termination_reason"),
            }
            save_ckpt(path, row)
            rows.append(row)
            print(row["disposition"], cell, row["reason"], flush=True)
    write_csv(out / "numerical_resolution.csv", rows)
    summary = {"n": len(rows), "n_prepare": n_prep, "n_solve": n_solve, "wall_s": time.perf_counter() - t0}
    (out / "numerical_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
