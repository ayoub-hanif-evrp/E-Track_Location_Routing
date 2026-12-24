#!/usr/bin/env python3
"""Replay U2 and U4 witnesses and store microsegment SOC, speed and energy."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute
from morocco_etruck.optimization.replay import replay_solution
from astra_review.declared_infra import installed_ids_for_infra

from astra_review.eval_ops import prepare_protocol, write_csv
from astra_review.ops_instance import operational_instance
from astra_review.paths import ART, FE, PRIMARY_GEOMETRY, ROOT, RUN
from astra_review.session import load_solver_actions, prepared_parts

CASES = ("U2", "U4")


def main() -> int:
    import pandas as pd

    pairs = pd.read_csv(
        FE
        / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
    )
    out = RUN / "phase3" / "micros"
    out.mkdir(parents=True, exist_ok=True)
    legacy_out = ART / "phase3" / "micros"
    legacy_out.mkdir(parents=True, exist_ok=True)
    summary = []
    for pid in CASES:
        rec = pairs[pairs.pair_id == pid].iloc[0]
        pack = prepare_protocol(
            vehicle_key=str(rec.vehicle_key),
            od_id=str(rec.od_id),
            soc=float(rec.soc_frac),
            geometry_version=PRIMARY_GEOMETRY,
        )
        ctx, _tmpl, _cfg, _meta = prepared_parts(pack)
        installed = installed_ids_for_infra(str(rec.succ_infra))
        inst, _permitted = operational_instance(
            pack, installed=installed, name=f"astra|micro|{pid}", hos_in_search=True
        )
        actions = load_solver_actions(ROOT / str(rec.b3_trace_path))
        drep = replay_solution(inst, actions)
        crep, extras = continuous_replay_multiroute(ctx, inst, actions, emit_trace=True)
        micros = list(extras.micro_trace or [])
        acts = list(extras.action_trace or [])
        write_csv(out / f"{pid}_micro_trace.csv", micros)
        (out / f"{pid}_action_trace.json").write_text(json.dumps(acts, indent=2), encoding="utf-8")
        write_csv(legacy_out / f"{pid}_micro_trace.csv", micros)
        (legacy_out / f"{pid}_action_trace.json").write_text(json.dumps(acts, indent=2), encoding="utf-8")
        min_row = None
        if micros:
            min_row = min(micros, key=lambda r: float(r["soc_after"]))
        summary.append(
            {
                "pair_id": pid,
                "vehicle_key": rec.vehicle_key,
                "od_id": rec.od_id,
                "soc_frac": float(rec.soc_frac),
                "succ_infra": rec.succ_infra,
                "discrete_ok": bool(drep.ok),
                "continuous_ok": bool(crep.ok),
                "trace_complete": bool(extras.trace_complete),
                "n_micro": len(micros),
                "n_actions": len(acts),
                "min_soc": extras.min_soc,
                "min_soc_time_s": extras.min_soc_time_s,
                "min_soc_distance_m": extras.min_soc_distance_m,
                "micro_min_soc_after": None if min_row is None else float(min_row["soc_after"]),
                "micro_min_t_end_s": None if min_row is None else float(min_row["t_end_s"]),
                "geometry": PRIMARY_GEOMETRY,
            }
        )
        print(pid, summary[-1], flush=True)
    write_csv(out / "unlock_micro_summary.csv", summary)
    (out / "unlock_micro_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_csv(legacy_out / "unlock_micro_summary.csv", summary)
    (legacy_out / "unlock_micro_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0 if all(r["continuous_ok"] and r["trace_complete"] for r in summary) else 2


if __name__ == "__main__":
    raise SystemExit(main())
