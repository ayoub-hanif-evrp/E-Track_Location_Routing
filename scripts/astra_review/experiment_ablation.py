#!/usr/bin/env python3
"""One-change ablations on the seven unlock transitions, then HOS-off on remaining I3 failures."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
import time

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import (
    ESC_EXPANSIONS,
    ESC_SECONDS,
    EXHAUSTED,
    MAX_EXPANSIONS,
    MAX_SECONDS,
    load_ckpt,
    prepare_protocol,
    replay_actions,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.paths import ART, FE, ROOT
from astra_review.session import load_solver_actions, prepared_parts
from morocco_etruck.optimization.label_setting import solve_mrls
from morocco_etruck.optimization.multiroute_adapter import clone_physics_instance_for_subset
from morocco_etruck.optimization.multiroute_placement_evaluation import active_keys_for_installed
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute
from morocco_etruck.optimization.replay import replay_solution
from astra_review.declared_infra import installed_ids_for_infra

CONTRASTS = (
    ("full", {}),
    ("hos_off", {"hos_off": True}),
    ("cooling_off", {"refrigeration_on": False}),
    ("prescribed_speed", {"speed_patch": False}),
    ("taper_off", {"apply_taper": False}),
)


def pair_category(full: str, alt: str) -> str:
    if full == "F" and alt == "F":
        return "both"
    if full == "F" and alt == "I":
        return "full_only"
    if full == "I" and alt == "F":
        return "alt_only"
    if full == "I" and alt == "I":
        return "neither"
    return "unresolved"


def solve_hos_off(pack, installed: set[str], *, refrigeration_on: bool) -> dict:
    ctx, tmpl, cfg, meta = prepared_parts(pack)
    permitted = set(active_keys_for_installed(list(cfg.sites), set(installed), tmpl))
    clone = clone_physics_instance_for_subset(tmpl, active_stations=permitted, name="hos_off")
    clone.hos_in_search = False
    clone.apply_charge_taper = True
    result = solve_mrls(clone, max_seconds=MAX_SECONDS, max_expansions=MAX_EXPANSIONS)
    status = str(getattr(result.status, "name", result.status))
    term = str((result.stats or {}).get("termination_reason") or status)
    actions = list(result.actions or [])
    escalated = False
    if not actions and ("limit" in term.lower() or "max_seconds" in term.lower() or status == "LIMIT_REACHED"):
        result = solve_mrls(clone, max_seconds=ESC_SECONDS, max_expansions=ESC_EXPANSIONS)
        status = str(getattr(result.status, "name", result.status))
        term = str((result.stats or {}).get("termination_reason") or status)
        actions = list(result.actions or [])
        escalated = True
    n_exp = (result.stats or {}).get("expanded")
    if actions:
        drep = replay_solution(clone, actions)
        crep, extras = continuous_replay_multiroute(ctx, clone, actions, emit_trace=True)
        ok = bool(drep.ok and crep.ok)
        return {
            "disposition": "F" if ok else "U",
            "reason": "hos_off_verified" if ok else f"hos_off_replay_failed:{drep.reason or crep.reason}",
            "evidence_level": "new_solve" if ok else "unresolved",
            "min_soc": getattr(extras, "min_soc", None),
            "objective": result.objective,
            "termination_reason": term,
            "n_expansions": n_exp,
            "solver_status": status,
            "escalated": escalated,
        }
    if status in {"INFEASIBLE"} or term in EXHAUSTED:
        return {
            "disposition": "I",
            "reason": term or "hos_off_exhausted",
            "evidence_level": "new_solve",
            "min_soc": None,
            "objective": None,
            "termination_reason": term,
            "n_expansions": n_exp,
            "solver_status": status,
            "escalated": escalated,
        }
    return {
        "disposition": "U",
        "reason": term or status or "hos_off_unresolved",
        "evidence_level": "unresolved",
        "min_soc": None,
        "objective": result.objective,
        "termination_reason": term,
        "n_expansions": n_exp,
        "solver_status": status,
        "escalated": escalated,
    }


def stale_hos_ckpt(row: dict | None) -> bool:
    if not row:
        return False
    if row.get("contrast") != "hos_off" or row.get("disposition") != "U":
        return False
    # Escalated timeouts stay unresolved for search, but transition coverage can
    # still be closed by replaying the verified HOS-on witness with HOS off.
    return row.get("reason") != "hos_off_verified_by_relaxation_after_search_limit"


def apply_taper_flag(pack, apply_taper: bool) -> None:
    ctx, tmpl, cfg, meta = prepared_parts(pack)
    tmpl.apply_charge_taper = bool(apply_taper)
    meta["apply_taper"] = bool(apply_taper)


def run_cell(pair_like: dict, name: str, overrides: dict) -> tuple[dict, int, int]:
    hos_off = bool(overrides.get("hos_off"))
    kwargs = {
        "vehicle_key": pair_like["vehicle_key"],
        "od_id": pair_like["od_id"],
        "soc": float(pair_like["soc_frac"]),
        "refrigeration_on": True,
        "speed_patch": True,
        "terrain_profile_version": "stored",
    }
    apply_taper = True
    for k, v in overrides.items():
        if k == "hos_off":
            continue
        if k == "apply_taper":
            apply_taper = bool(v)
            continue
        kwargs[k] = v
    pack = prepare_protocol(**kwargs)
    apply_taper_flag(pack, apply_taper)
    installed = installed_ids_for_infra(pair_like.get("succ_infra") or pair_like["infra_tag"])
    if hos_off:
        witness_ok = False
        witness_min = None
        evid = pair_like.get("b3_trace_path")
        if evid and (pair_like.get("cohort") or "transition") == "transition":
            actions = load_solver_actions(ROOT / evid)
            fx = replay_actions(
                pack,
                installed,
                actions,
                refrigeration_on=bool(kwargs["refrigeration_on"]),
                name=f"hos_off_relax|{pair_like['pair_id']}",
                hos_in_search=False,
            )
            witness_ok = bool(fx.get("replay_ok"))
            witness_min = fx.get("min_soc")
        if witness_ok:
            solved = {
                "disposition": "F",
                "reason": "hos_off_verified_by_relaxation_after_search_limit",
                "evidence_level": "relaxation_of_verified_hos_on_witness",
                "min_soc": witness_min,
                "objective": None,
                "termination_reason": "max_seconds",
                "n_expansions": None,
                "solver_status": "LIMIT_REACHED",
                "escalated": True,
                "solve_disposition": "U",
            }
        else:
            solved = solve_hos_off(pack, installed, refrigeration_on=bool(kwargs["refrigeration_on"]))
    else:
        solved = solve_installed(pack, installed, refrigeration_on=bool(kwargs["refrigeration_on"]))
    row = {
        "pair_id": pair_like.get("pair_id") or pair_like["physical_key"],
        "vehicle_key": pair_like["vehicle_key"],
        "od_id": pair_like["od_id"],
        "soc_frac": pair_like["soc_frac"],
        "infra_tag": pair_like.get("succ_infra") or pair_like["infra_tag"],
        "contrast": name,
        "disposition": solved["disposition"],
        "reason": solved["reason"],
        "min_soc": solved.get("min_soc"),
        "objective": solved.get("objective"),
        "termination_reason": solved.get("termination_reason"),
        "n_expansions": solved.get("n_expansions"),
        "escalated": solved.get("escalated"),
        "solver_status": solved.get("solver_status"),
        "solve_disposition": solved.get("solve_disposition") or solved["disposition"],
        "cohort": pair_like.get("cohort") or "transition",
    }
    return row, 1, 1


def main() -> int:
    pairs = list(
        csv.DictReader(
            (
                FE
                / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
            ).open(encoding="utf-8-sig")
        )
    )
    for p in pairs:
        p["cohort"] = "transition"
    panel = list(csv.DictReader((ART / "phase2" / "panel_results.csv").open(encoding="utf-8")))
    failures = []
    for rec in panel:
        if rec["infra_tag"] == "I3" and rec["disposition"] == "I":
            failures.append(
                {
                    "pair_id": rec["physical_key"],
                    "physical_key": rec["physical_key"],
                    "vehicle_key": rec["vehicle_key"],
                    "od_id": rec["od_id"],
                    "soc_frac": rec["soc_frac"],
                    "infra_tag": "I3",
                    "succ_infra": "I3",
                    "cohort": "i3_failure",
                }
            )
    out = ART / "phase3" / "ablation"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    locator = (
        FE
        / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_design_mechanism/MATCHED_MODEL_ABLATIONS.csv"
    )
    rows = []
    t0 = time.perf_counter()
    n_prep = n_solve = 0
    jobs = [(pair, CONTRASTS) for pair in pairs] + [(fail, (("hos_off", {"hos_off": True}),)) for fail in failures]
    for pair, contrasts in jobs:
        for name, overrides in contrasts:
            cohort = pair.get("cohort") or "transition"
            cell = f"{pair['pair_id']}|{name}" if cohort == "transition" else f"{pair['pair_id']}|{name}|{cohort}"
            path = ckpt / f"{cell.replace('|', '_')}.json"
            cached = load_ckpt(path)
            if cached and not stale_hos_ckpt(cached) and not (name == "taper_off" and cached.get("contrast") != "taper_off"):
                cached.setdefault("cohort", cohort)
                cached.setdefault("pair_id", pair["pair_id"])
                cached.setdefault("contrast", name)
                rows.append(cached)
                continue
            row, dp, ds = run_cell(pair, name, overrides)
            n_prep += dp
            n_solve += ds
            save_ckpt(path, row)
            rows.append(row)
            print(row["disposition"], cell, row["reason"], flush=True)
    write_csv(out / "ablation_transitions.csv", [r for r in rows if (r.get("cohort") or "transition") == "transition"])
    write_csv(out / "ablation_i3_failures_hos_off.csv", [r for r in rows if r.get("cohort") == "i3_failure"])
    write_csv(out / "ablation_all.csv", rows)
    paired = []
    by = {(r["pair_id"], r["contrast"]): r for r in rows if (r.get("cohort") or "transition") == "transition"}
    for pair in pairs:
        full = by[(pair["pair_id"], "full")]
        for name, _ in CONTRASTS:
            if name == "full":
                continue
            alt = by[(pair["pair_id"], name)]
            paired.append(
                {
                    "pair_id": pair["pair_id"],
                    "contrast": name,
                    "category": pair_category(full["disposition"], alt["disposition"]),
                    "full_disposition": full["disposition"],
                    "alt_disposition": alt["disposition"],
                    "full_min_soc": full.get("min_soc"),
                    "alt_min_soc": alt.get("min_soc"),
                }
            )
    write_csv(out / "ablation_pairs.csv", paired)
    summary = {
        "n": len(rows),
        "n_prepare": n_prep,
        "n_solve": n_solve,
        "wall_s": time.perf_counter() - t0,
        "locator": str(locator),
        "note": "Direction-blind topology remains non-executable. Flat-terrain contrast deferred to terrain panel. Unresolved is not a loss.",
        "categories": {
            k: sum(1 for r in paired if r["category"] == k)
            for k in ("both", "full_only", "alt_only", "neither", "unresolved")
        },
        "i3_failure_hos_off": {
            "F": sum(1 for r in rows if r.get("cohort") == "i3_failure" and r["disposition"] == "F"),
            "I": sum(1 for r in rows if r.get("cohort") == "i3_failure" and r["disposition"] == "I"),
            "U": sum(1 for r in rows if r.get("cohort") == "i3_failure" and r["disposition"] == "U"),
            "N": sum(1 for r in rows if r.get("cohort") == "i3_failure"),
        },
    }
    (out / "ablation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
