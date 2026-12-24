#!/usr/bin/env python3
"""Route-flexibility and labeled constant-kWh/km ablations on the seven transitions."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time

import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import (  # noqa: E402
    load_ckpt,
    prepare_protocol,
    replay_actions,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.ops_instance import operational_instance  # noqa: E402
from astra_review.paths import ART, FE, ROOT  # noqa: E402
from astra_review.session import load_physical_actions, load_solver_actions, prepared_parts  # noqa: E402
from morocco_etruck.optimization.multiroute_adapter import shortest_path_allowed_arc_ids  # noqa: E402
from morocco_etruck.optimization.label_setting import solve_mrls  # noqa: E402
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402

KWH_PER_KM = 1.2  # labeled legacy Task 05A illustrative constant; not a physics result


def path_rows() -> list[dict]:
    return pd.read_csv(ROOT / "data/processed/multiroute/path_alternatives.csv").to_dict("records")


def constant_kwh_row(pair: dict, pack: dict) -> dict:
    evid = ROOT / pair["b3_trace_path"]
    physical = load_physical_actions(evid)
    drive = [a for a in physical if a.get("action_type") == "DRIVE"]
    dist_km = sum(float(a.get("length_m") or a.get("distance_m") or 0.0) for a in drive) / 1000.0
    e_phys = sum(float(a.get("E_net_kwh") or a.get("E_traction_kwh") or 0.0) for a in drive)
    e_const = dist_km * KWH_PER_KM
    return {
        "pair_id": pair["pair_id"],
        "vehicle_key": pair["vehicle_key"],
        "od_id": pair["od_id"],
        "soc_frac": pair["soc_frac"],
        "infra_tag": pair["succ_infra"],
        "contrast": "constant_kwh_per_km",
        "kwh_per_km": KWH_PER_KM,
        "drive_km": dist_km,
        "physics_drive_kwh": e_phys,
        "constant_drive_kwh": e_const,
        "disagreement_kwh": e_phys - e_const,
        "relative_disagreement": None if abs(e_const) < 1e-12 else (e_phys - e_const) / e_const,
        "note": "Labeled constant-kWh/km baseline on the verified drive sequence. Not a feasibility substitute.",
    }


def fixed_route_solve(pair: dict, pack: dict) -> dict:
    ctx, tmpl, cfg, meta = prepared_parts(pack)
    installed = installed_ids_for_infra(pair["succ_infra"])
    allowed = shortest_path_allowed_arc_ids(ctx, path_rows(), pair["od_id"])
    inst, permitted = operational_instance(
        pack,
        installed=installed,
        name=f"fixed|{pair['pair_id']}",
        allowed_arc_ids=allowed,
    )
    result = solve_mrls(inst, max_seconds=300.0, max_expansions=1_000_000)
    status = str(getattr(result.status, "name", result.status))
    term = str((result.stats or {}).get("termination_reason") or status)
    actions = list(result.actions or [])
    if not actions and ("limit" in term.lower() or status == "LIMIT_REACHED"):
        result = solve_mrls(inst, max_seconds=600.0, max_expansions=5_000_000)
        status = str(getattr(result.status, "name", result.status))
        term = str((result.stats or {}).get("termination_reason") or status)
        actions = list(result.actions or [])
    if actions:
        drep = replay_solution(inst, actions)
        crep, extras = continuous_replay_multiroute(ctx, inst, actions, emit_trace=True)
        ok = bool(drep.ok and crep.ok)
        return {
            "disposition": "F" if ok else "U",
            "reason": "fixed_route_verified" if ok else f"fixed_route_replay_failed:{drep.reason or crep.reason}",
            "min_soc": getattr(extras, "min_soc", None),
            "objective": result.objective,
            "n_allowed_arcs": len(allowed),
            "termination_reason": term,
            "solver_status": status,
            "n_expansions": (result.stats or {}).get("expanded"),
        }
    exhausted = status in {"INFEASIBLE"} or term in {"infeasible_frontier_exhausted", "frontier_exhausted", "empty_queue", "infeasible"}
    return {
        "disposition": "I" if exhausted else "U",
        "reason": term or status,
        "min_soc": None,
        "objective": None,
        "n_allowed_arcs": len(allowed),
        "termination_reason": term,
        "solver_status": status,
        "n_expansions": (result.stats or {}).get("expanded"),
    }


def main() -> int:
    pairs = pd.read_csv(
        FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
    ).to_dict("records")
    hist = pd.read_csv(FE / "tables/results/R-T10_fixed_vs_flexible_routing.csv")
    out = ART / "phase3" / "ablation"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    flex_rows = []
    const_rows = []
    t0 = time.perf_counter()
    n_solve = 0
    for pair in pairs:
        pack = prepare_protocol(
            vehicle_key=pair["vehicle_key"],
            od_id=pair["od_id"],
            soc=float(pair["soc_frac"]),
        )
        const_rows.append(constant_kwh_row(pair, pack))
        cell = f"{pair['pair_id']}|fixed_route"
        path = ckpt / f"{cell.replace('|', '_')}.json"
        cached = load_ckpt(path)
        if cached:
            flex_rows.append(cached)
            continue
        solved = fixed_route_solve(pair, pack)
        n_solve += 1
        hist_match = hist[
            (hist["od_id"] == pair["od_id"])
            & (hist["soc_frac"].astype(float) == float(pair["soc_frac"]))
        ]
        row = {
            "pair_id": pair["pair_id"],
            "vehicle_key": pair["vehicle_key"],
            "od_id": pair["od_id"],
            "soc_frac": pair["soc_frac"],
            "infra_tag": pair["succ_infra"],
            "contrast": "fixed_route",
            "flexible_disposition": "F",
            **solved,
            "historical_locator_rows": int(len(hist_match)),
            "historical_note": "R-T10 is a locator only, not a new matched sample.",
        }
        save_ckpt(path, row)
        flex_rows.append(row)
        print(row["disposition"], cell, row["reason"], flush=True)
    write_csv(out / "route_flexibility.csv", flex_rows)
    write_csv(out / "constant_kwh_per_km.csv", const_rows)
    summary = {
        "n_transitions": len(pairs),
        "n_fixed_solve": n_solve,
        "fixed_F": sum(1 for r in flex_rows if r["disposition"] == "F"),
        "fixed_I": sum(1 for r in flex_rows if r["disposition"] == "I"),
        "fixed_U": sum(1 for r in flex_rows if r["disposition"] == "U"),
        "kwh_per_km": KWH_PER_KM,
        "mean_abs_disagreement_kwh": sum(abs(float(r["disagreement_kwh"])) for r in const_rows) / max(1, len(const_rows)),
        "wall_s": time.perf_counter() - t0,
        "direction_blind": "non-executable; historical C20 remains withdrawn/caveated",
        "flat_terrain": "reported in the terrain panel, not as a separate fabricated contrast",
    }
    (out / "ablation_remainder_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
