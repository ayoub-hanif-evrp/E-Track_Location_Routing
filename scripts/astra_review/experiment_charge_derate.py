#!/usr/bin/env python3
"""Nominal versus 85% charger power on the seven unlock transitions."""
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

from astra_review.declared_infra import installed_ids_for_infra

from astra_review.eval_ops import prepare_protocol, replay_actions, solve_installed, write_csv
from astra_review.paths import ART, FE, ROOT
from astra_review.session import load_physical_actions, load_solver_actions

PAIRS = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"


def _sum_action(acts: list[dict], kind: str, field: str) -> float:
    return float(sum(float(a.get(field) or 0.0) for a in acts if a.get("action_type") == kind))


def main() -> int:
    import pandas as pd

    pairs = pd.read_csv(PAIRS)
    out = ART / "phase3" / "derate"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    rows = []
    t0 = time.time()
    n_prepare = 0
    n_replay = 0
    n_solve = 0
    for rec in pairs.itertuples():
        path = ckpt / f"{rec.pair_id}.json"
        if path.is_file():
            rows.append(json.loads(path.read_text(encoding="utf-8")))
            continue
        physical = load_physical_actions(ROOT / str(rec.b3_trace_path))
        solver = load_solver_actions(ROOT / str(rec.b3_trace_path))
        nominal = {
            "charge_min": _sum_action(physical, "CHARGE", "dt_s") / 60.0,
            "wait_min": _sum_action(physical, "WAIT", "dt_s") / 60.0,
            "charge_kwh": _sum_action(physical, "CHARGE", "charge_kwh"),
            "min_soc": float(rec.succ_replay_min_soc),
        }
        pack = prepare_protocol(
            vehicle_key=str(rec.vehicle_key),
            od_id=str(rec.od_id),
            soc=float(rec.soc_frac),
            charge_power_derate=0.85,
        )
        n_prepare += 1
        installed = installed_ids_for_infra(str(rec.succ_infra))
        replay = replay_actions(
            pack,
            installed,
            solver,
            refrigeration_on=True,
            name=f"astra|derate|{rec.pair_id}",
        )
        n_replay += 1
        row = {
            "pair_id": rec.pair_id,
            "vehicle_key": rec.vehicle_key,
            "od_id": rec.od_id,
            "soc_frac": float(rec.soc_frac),
            "succ_infra": rec.succ_infra,
            "nominal_charge_min": nominal["charge_min"],
            "nominal_wait_min": nominal["wait_min"],
            "nominal_charge_kwh": nominal["charge_kwh"],
            "nominal_min_soc": nominal["min_soc"],
            "derate": 0.85,
            "witness_replay_ok": bool(replay["replay_ok"]),
            "witness_first_violation": replay.get("first_violation"),
        }
        if replay["replay_ok"]:
            row.update(
                {
                    "disposition": "F",
                    "evidence_level": "fresh_replay_same_actions",
                    "derate_charge_min": replay.get("charge_min_phys"),
                    "derate_wait_min": replay.get("wait_min_phys"),
                    "derate_min_soc": replay.get("min_soc"),
                    "reason": "verified_same_witness_at_85pct",
                }
            )
        else:
            solved = solve_installed(pack, installed, refrigeration_on=True, escalate=True)
            n_solve += 1
            row.update(
                {
                    "disposition": solved["disposition"],
                    "evidence_level": solved.get("evidence_level"),
                    "derate_charge_min": solved.get("charge_min_phys"),
                    "derate_wait_min": solved.get("wait_min_phys"),
                    "derate_min_soc": solved.get("min_soc"),
                    "reason": solved.get("reason"),
                    "solver_status": solved.get("solver_status"),
                    "termination_reason": solved.get("termination_reason"),
                    "escalated": solved.get("escalated"),
                }
            )
        path.write_text(json.dumps(row, indent=2, default=str), encoding="utf-8")
        rows.append(row)
        print(rec.pair_id, row["disposition"], row.get("reason"), flush=True)
    write_csv(out / "charge_derate_transitions.csv", rows)
    summary = {
        "n": len(rows),
        "F": sum(1 for r in rows if r["disposition"] == "F"),
        "I": sum(1 for r in rows if r["disposition"] == "I"),
        "U": sum(1 for r in rows if r["disposition"] == "U"),
        "same_witness_replay_ok": sum(1 for r in rows if r.get("witness_replay_ok")),
        "n_prepare": n_prepare,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "wall_s": time.time() - t0,
    }
    (out / "charge_derate_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["U"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
