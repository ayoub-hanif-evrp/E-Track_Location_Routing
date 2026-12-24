#!/usr/bin/env python3
"""Terrain × speed panel: reuse primary slice; nested witnesses for other slices."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import argparse
import json
import time
from collections import defaultdict

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import (  # noqa: E402
    case_identity,
    load_ckpt,
    prepare_protocol,
    read_csv,
    replay_actions,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.paths import PRIMARY_GEOMETRY, ROOT, RUN, panel_index_csv, primary_panel_csv  # noqa: E402
from astra_review.session import load_solver_actions, parse_action_blob  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402

SLICES = [
    ("stored", True, "peak"),
    ("stored", False, "prescribed"),
    ("glo30_ma30", True, "peak"),
    ("glo30_ma30", False, "prescribed"),
    ("glo30_ma90", True, "peak"),
    ("glo30_ma90", False, "prescribed"),
]
I_ORDER = ("I0", "I1", "I2", "I3")


def priority_keys(index: list[dict], panel: list[dict]) -> set[str]:
    keys = set()
    for r in index:
        if r.get("unlock_pair_id"):
            keys.add(r["physical_key"])
    for r in panel:
        if r["infra_tag"] == "I3" and r["disposition"] == "I":
            keys.add(r["physical_key"])
        if r["od_id"] in {"casa_agadir", "agadir_casa"} and r["infra_tag"] == "I3":
            keys.add(r["physical_key"])
    return keys


def cell_id(key: str, terrain: str, speed: str) -> str:
    return f"{key}|{terrain}|{speed}"


def ckpt_path(ckpt_dir, cid: str):
    return ckpt_dir / f"{cid.replace('|', '_')}.json"


def actions_of(row: dict) -> list[dict] | None:
    raw = row.get("solver_action_trace_json")
    if not raw:
        return None
    try:
        acts = parse_action_blob(raw)
    except Exception:  # noqa: BLE001
        return None
    if acts and all("type" in a for a in acts):
        return acts
    return None


def summarize(rows: list[dict], n_prep: int, n_replay: int, n_solve: int, n_nested: int, t0: float) -> dict:
    summary = {
        "n": len(rows),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "n_nested": n_nested,
        "wall_s": time.perf_counter() - t0,
        "by_slice": {},
    }
    for terrain, _speed_patch, speed_label in SLICES:
        grp = [r for r in rows if r["terrain"] == terrain and r["speed"] == speed_label]
        cases_i0 = {(r["vehicle_key"], r["od_id"], str(r["soc_frac"])) for r in grp if r["infra_tag"] == "I0"}
        summary["by_slice"][f"{terrain}|{speed_label}"] = {
            "N": len(grp),
            "F": sum(1 for r in grp if r["disposition"] == "F"),
            "I": sum(1 for r in grp if r["disposition"] == "I"),
            "U": sum(1 for r in grp if r["disposition"] == "U"),
            "I0_F": sum(1 for r in grp if r["infra_tag"] == "I0" and r["disposition"] == "F"),
            "I3_F": sum(1 for r in grp if r["infra_tag"] == "I3" and r["disposition"] == "F"),
            "I0_U": sum(1 for r in grp if r["infra_tag"] == "I0" and r["disposition"] == "U"),
            "I3_U": sum(1 for r in grp if r["infra_tag"] == "I3" and r["disposition"] == "U"),
            "N_cases": len(cases_i0) if cases_i0 else len({(r["vehicle_key"], r["od_id"], str(r["soc_frac"])) for r in grp}),
            "priority_F": sum(1 for r in grp if r.get("priority") and r["disposition"] == "F"),
            "priority_N": sum(1 for r in grp if r.get("priority")),
            "complete": len(grp) >= 136,
        }
    return summary


def base_row(rec, terrain, speed_label, pri) -> dict:
    return {
        "physical_key": rec["physical_key"],
        "vehicle_key": rec["vehicle_key"],
        "od_id": rec["od_id"],
        "soc_frac": rec["soc_frac"],
        "infra_tag": rec["infra_tag"],
        "terrain": terrain,
        "speed": speed_label,
        "disposition": "U",
        "reason": "not_run",
        "evidence_level": None,
        "min_soc": None,
        "fixed_replay_ok": None,
        "priority": rec["physical_key"] in pri,
        "solver_action_trace_json": None,
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--priority-only", action="store_true")
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()

    out = RUN / "phase3" / "terrain"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    index = read_csv(panel_index_csv())
    panel = {r["physical_key"]: r for r in read_csv(primary_panel_csv())}
    pri = priority_keys(index, list(panel.values()))
    design = {
        "n_planned": 136 * len(SLICES),
        "slices": [{"terrain": a, "speed_patch": b, "speed_label": c} for a, b, c in SLICES],
        "priority_n": len(pri),
        "priority_only": bool(args.priority_only),
        "reuse_primary": "stored+peak reuses the verified corrected-geometry primary panel",
        "geometry": PRIMARY_GEOMETRY,
        "nested_reuse": "I3 exhausted implies lower infra I; lower-infra F witness replayed on supersets for feasibility only",
    }
    (out / "design_index.json").write_text(json.dumps(design, indent=2), encoding="utf-8")

    rows_by_id: dict[str, dict] = {}
    n_prep = n_replay = n_solve = n_nested = 0
    t0 = time.perf_counter()

    for rec in index:
        key = rec["physical_key"]
        base = panel[key]
        cid = cell_id(key, "stored", "peak")
        rows_by_id[cid] = {
            "physical_key": key,
            "vehicle_key": rec["vehicle_key"],
            "od_id": rec["od_id"],
            "soc_frac": rec["soc_frac"],
            "infra_tag": rec["infra_tag"],
            "terrain": "stored",
            "speed": "peak",
            "disposition": base["disposition"],
            "reason": "reused_primary_panel",
            "evidence_level": "proven_equivalent_reuse",
            "min_soc": base.get("min_soc"),
            "fixed_replay_ok": True if base["disposition"] == "F" else None,
            "priority": key in pri,
            "geometry": base.get("geometry") or PRIMARY_GEOMETRY,
            "charge_ok": base.get("charge_ok"),
            "hos_ok": base.get("hos_ok"),
        }

    ordered = sorted(index, key=lambda r: (0 if r["physical_key"] in pri else 1, r["physical_key"]))
    if args.priority_only:
        ordered = [r for r in ordered if r["physical_key"] in pri]

    index_by_key = {r["physical_key"]: r for r in index}

    for terrain, speed_patch, speed_label in SLICES:
        if terrain == "stored" and speed_patch:
            continue
        by_setup = defaultdict(list)
        for rec in ordered:
            by_setup[(rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))].append(rec)
        for setup, keys in by_setup.items():
            vehicle, od, soc = setup
            pack = None
            setup_rows = {}
            for rec in keys:
                cid = cell_id(rec["physical_key"], terrain, speed_label)
                ident = case_identity(
                    case_key=cid,
                    settings={
                        "payload": 5300.0,
                        "q": 2,
                        "time_step_min": 2,
                        "soc_min": 0.10,
                        "weather_id": "cool",
                        "refrigeration_on": True,
                        "geometry": PRIMARY_GEOMETRY,
                        "terrain": terrain,
                        "speed": speed_label,
                        "infra_tag": rec["infra_tag"],
                    },
                )
                cached = load_ckpt(ckpt_path(ckpt, cid), ident)
                if cached:
                    setup_rows[rec["infra_tag"]] = cached
                    rows_by_id[cid] = cached
            missing = [rec for rec in keys if rec["infra_tag"] not in setup_rows]
            if not missing:
                continue
            if pack is None:
                pack = prepare_protocol(
                    vehicle_key=vehicle,
                    od_id=od,
                    soc=soc,
                    speed_patch=speed_patch,
                    terrain_profile_version=terrain,
                    geometry_version=PRIMARY_GEOMETRY,
                )
                n_prep += 1

            def ensure_pack():
                return pack

            # Evaluate I3 first so an exhausted larger set can close subsets.
            recs_by_infra = {r["infra_tag"]: r for r in keys}
            eval_order = ["I3", "I0", "I1", "I2"]
            for tag in eval_order:
                rec = recs_by_infra.get(tag)
                if rec is None:
                    continue
                cid = cell_id(rec["physical_key"], terrain, speed_label)
                if rec["infra_tag"] in setup_rows:
                    continue
                row = base_row(rec, terrain, speed_label, pri)
                try:
                    if rec.get("historical_served") in {"True", "true"} and rec.get("evidence_path"):
                        actions = load_solver_actions(ROOT / rec["evidence_path"])
                        fx = replay_actions(
                            ensure_pack(),
                            installed_ids_for_infra(tag),
                            actions,
                            refrigeration_on=True,
                            name=f"fixed|{cid}",
                        )
                        n_replay += 1
                        row["fixed_replay_ok"] = bool(fx["replay_ok"])
                        row["fixed_min_soc"] = fx.get("min_soc")
                        row["fixed_violation"] = fx.get("first_violation")

                    # Nested infeasibility from an exhausted I3 on the same physics.
                    i3 = setup_rows.get("I3")
                    if tag != "I3" and i3 and i3.get("disposition") == "I":
                        row.update(
                            {
                                "disposition": "I",
                                "reason": "nested_from_exhausted_I3",
                                "evidence_level": "proven_equivalent_reuse",
                            }
                        )
                        n_nested += 1
                    else:
                        # Nested feasibility from a verified lower-infra witness.
                        nested_ok = False
                        for lower in I_ORDER:
                            if I_ORDER.index(lower) >= I_ORDER.index(tag):
                                break
                            prev = setup_rows.get(lower)
                            if not prev or prev.get("disposition") != "F":
                                continue
                            acts = actions_of(prev)
                            if not acts:
                                evid = index_by_key.get(prev["physical_key"], {}).get("evidence_path")
                                if evid and terrain == "stored" and speed_label == "peak":
                                    acts = load_solver_actions(ROOT / evid)
                            if not acts:
                                continue
                            fx = replay_actions(
                                ensure_pack(),
                                installed_ids_for_infra(tag),
                                acts,
                                refrigeration_on=True,
                                name=f"nested|{cid}|{lower}",
                            )
                            n_replay += 1
                            if fx["replay_ok"] and fx.get("charge_ok") is True and fx.get("hos_ok") is True:
                                row.update(
                                    {
                                        "disposition": "F",
                                        "reason": f"nested_witness_from_{lower}",
                                        "evidence_level": "nested_witness_feasibility",
                                        "min_soc": fx.get("min_soc"),
                                        "solver_action_trace_json": json.dumps(acts),
                                        "charge_ok": fx.get("charge_ok"),
                                        "hos_ok": fx.get("hos_ok"),
                                        "discrete_ok": fx.get("discrete_ok"),
                                        "continuous_ok": fx.get("continuous_ok"),
                                    }
                                )
                                nested_ok = True
                                n_nested += 1
                                break
                        if not nested_ok:
                            solved = solve_installed(
                                ensure_pack(),
                                installed_ids_for_infra(tag),
                                refrigeration_on=True,
                            )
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
                                    "escalated": solved.get("escalated"),
                                    "solver_action_trace_json": solved.get("solver_action_trace_json"),
                                    "charge_ok": solved.get("charge_ok"),
                                    "hos_ok": solved.get("hos_ok"),
                                    "discrete_ok": solved.get("discrete_ok"),
                                    "continuous_ok": solved.get("continuous_ok"),
                                }
                            )
                except Exception as exc:  # noqa: BLE001
                    row["disposition"] = "U"
                    row["reason"] = f"exception:{type(exc).__name__}:{exc}"
                row["geometry"] = PRIMARY_GEOMETRY
                ident = case_identity(
                    case_key=cid,
                    settings={
                        "payload": 5300.0,
                        "q": 2,
                        "time_step_min": 2,
                        "soc_min": 0.10,
                        "weather_id": "cool",
                        "refrigeration_on": True,
                        "geometry": PRIMARY_GEOMETRY,
                        "terrain": terrain,
                        "speed": speed_label,
                        "infra_tag": rec["infra_tag"],
                    },
                )
                save_ckpt(ckpt_path(ckpt, cid), row, ident)
                setup_rows[tag] = row
                rows_by_id[cid] = row
                print(row["disposition"], cid, row["reason"], flush=True)

        rows = list(rows_by_id.values())
        write_csv(out / "terrain_speed_panel.csv", rows)
        summary = summarize(rows, n_prep, n_replay, n_solve, n_nested, t0)
        summary["priority_only"] = bool(args.priority_only)
        (out / "terrain_speed_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(
            json.dumps(
                {"slice_done": f"{terrain}|{speed_label}", **summary["by_slice"][f"{terrain}|{speed_label}"]},
                indent=2,
            ),
            flush=True,
        )

    rows = list(rows_by_id.values())
    write_csv(out / "terrain_speed_panel.csv", rows)
    summary = summarize(rows, n_prep, n_replay, n_solve, n_nested, t0)
    summary["priority_only"] = bool(args.priority_only)
    (out / "terrain_speed_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
