#!/usr/bin/env python3
"""Replay B3 witnesses and reuse exhausted negatives under the primary protocol."""
from __future__ import annotations

import csv
import json
import time
from collections import defaultdict
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from protocol_prepare import prepare_mission  # noqa: E402
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402
from astra_review.ops_instance import operational_instance  # noqa: E402
from astra_review.paths import ART, FE, ROOT  # noqa: E402
from astra_review.session import (  # noqa: E402
    load_physical_actions,
    load_solver_actions,
    prepared_parts,
    schema_pair_ok,
)
from witness_certify_declared_infra import installed_ids_for_infra  # noqa: E402

I_ORDER = ("I0", "I1", "I2", "I3")


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, data: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    if not data:
        tmp.write_text("", encoding="utf-8")
        tmp.replace(path)
        return
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        w.writeheader()
        w.writerows(data)
    tmp.replace(path)


def refrigeration_totals(extras) -> dict:
    complete = bool(getattr(extras, "trace_complete", False))
    drive = getattr(extras, "E_refrig_drive_kwh", None)
    stat = getattr(extras, "E_refrig_stationary_kwh", None)
    if not complete or drive is None or stat is None:
        return {
            "trace_complete": complete,
            "E_refrig_drive_kwh": None,
            "E_refrig_stationary_kwh": None,
            "E_refrig_total_kwh": None,
            "missing_reason": "incomplete_or_unavailable_trace",
        }
    return {
        "trace_complete": True,
        "E_refrig_drive_kwh": float(drive),
        "E_refrig_stationary_kwh": float(stat),
        "E_refrig_total_kwh": float(drive) + float(stat),
        "missing_reason": None,
    }


def main() -> int:
    out = ART / "phase2"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    index = rows(out / "panel_index.csv")
    by_setup: dict[tuple, list[dict]] = defaultdict(list)
    for r in index:
        by_setup[(r["vehicle_key"], r["od_id"], float(r["soc_frac"]))].append(r)

    results = []
    n_prep = n_replay = n_solve = 0
    t_all = time.perf_counter()
    for setup, keys in sorted(by_setup.items()):
        vehicle, od, soc = setup
        pack = None
        setup_id = f"{vehicle}|{od}|{soc}"
        for rec in sorted(keys, key=lambda r: r["infra_tag"]):
            key = rec["physical_key"]
            cpath = ckpt / f"{key.replace('|', '_')}.json"
            if cpath.is_file():
                results.append(json.loads(cpath.read_text(encoding="utf-8")))
                continue
            t0 = time.perf_counter()
            row = {
                "physical_key": key,
                "vehicle_key": vehicle,
                "od_id": od,
                "soc_frac": soc,
                "payload_kg": 5300.0,
                "infra_tag": rec["infra_tag"],
                "historical_served": rec["historical_served"] in {True, "True", "true"},
                "disposition": "U",
                "reason": "not_run",
                "evidence_level": None,
                "min_soc": None,
                "arrival_soc": None,
                "objective": rec.get("historical_objective"),
                "discrete_ok": None,
                "continuous_ok": None,
                "trace_complete": None,
                "E_refrig_total_kwh": None,
                "first_violation": None,
                "prepare_s": None,
                "eval_s": None,
            }
            try:
                if pack is None:
                    tp = time.perf_counter()
                    pack = prepare_mission(
                        vehicle_key=vehicle,
                        od_id=od,
                        payload=5300.0,
                        soc=soc,
                        q=2,
                        time_step_min=2,
                        speed_patch=True,
                        refrigeration_on=True,
                        weather_id="cool",
                        soc_min=0.10,
                    )
                    n_prep += 1
                    row["prepare_s"] = time.perf_counter() - tp
                    ctx, tmpl, cfg, meta = prepared_parts(pack)
                    if not getattr(ctx, "speed_policy", None):
                        raise ValueError("missing live speed policy")
                    if not bool(getattr(ctx, "adapt_speed_to_peak_power", False)):
                        raise ValueError("peak adaptation not active")
                installed = installed_ids_for_infra(rec["infra_tag"])
                inst, permitted = operational_instance(
                    pack, installed=installed, name=f"astra|{key}"
                )
                ctx, tmpl, cfg, meta = prepared_parts(pack)
                served = rec["historical_served"] in {True, "True", "true"}
                if served:
                    trace = ROOT / rec["evidence_path"]
                    solver = load_solver_actions(trace)
                    physical = load_physical_actions(trace)
                    schema = schema_pair_ok(solver, physical)
                    if not schema["one_to_one"]:
                        row.update(disposition="U", reason="schema_mismatch", first_violation=str(schema["mismatches"][:3]))
                    else:
                        drep = replay_solution(inst, solver)
                        crep, extras = continuous_replay_multiroute(
                            ctx, inst, solver, emit_trace=True
                        )
                        n_replay += 1
                        tru = refrigeration_totals(extras)
                        row["discrete_ok"] = bool(drep.ok)
                        row["continuous_ok"] = bool(crep.ok)
                        row["trace_complete"] = tru["trace_complete"]
                        row["E_refrig_total_kwh"] = tru["E_refrig_total_kwh"]
                        row["min_soc"] = getattr(extras, "min_soc", None)
                        row["arrival_soc"] = getattr(extras, "arrival_soc", None)
                        if drep.ok and crep.ok and tru["trace_complete"]:
                            row["disposition"] = "F"
                            row["reason"] = "fresh_replay_b3"
                            row["evidence_level"] = "fresh_replay"
                        else:
                            row["disposition"] = "U"
                            row["reason"] = "replay_rejected"
                            row["first_violation"] = (
                                getattr(drep, "reason", None)
                                or crep.reason
                                or tru["missing_reason"]
                            )
                else:
                    term = rec.get("negative_termination") or ""
                    disp = rec.get("negative_disposition") or ""
                    identical = (
                        rec.get("speed_patch") in {"True", "true"}
                        and rec.get("weather_id") == "cool"
                        and float(rec.get("soc_min") or 0) == 0.1
                        and rec.get("refrigeration_on") in {"True", "true"}
                    )
                    if (
                        identical
                        and disp == "current_restricted_infeasible"
                        and term == "infeasible_frontier_exhausted"
                    ):
                        row["disposition"] = "I"
                        row["reason"] = "reused_exhausted_negative"
                        row["evidence_level"] = "proven_equivalent_reuse"
                    else:
                        row["disposition"] = "U"
                        row["reason"] = "negative_needs_fresh_search"
                        row["evidence_level"] = "unresolved"
            except Exception as exc:  # noqa: BLE001
                row["disposition"] = "U"
                row["reason"] = f"exception:{type(exc).__name__}:{exc}"
            row["eval_s"] = time.perf_counter() - t0
            cpath.write_text(json.dumps(row, indent=2, default=str), encoding="utf-8")
            results.append(row)
            print(
                f"{row['disposition']} {key} {row['reason']} {row['eval_s']:.1f}s",
                flush=True,
            )

    write_csv(out / "panel_results.csv", results)
    summary = {
        "n_keys": len(results),
        "F": sum(1 for r in results if r["disposition"] == "F"),
        "I": sum(1 for r in results if r["disposition"] == "I"),
        "U": sum(1 for r in results if r["disposition"] == "U"),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "wall_s": time.perf_counter() - t_all,
        "by_infra": {},
    }
    for tag in I_ORDER:
        grp = [r for r in results if r["infra_tag"] == tag]
        # physical 34-case denominator: unique vehicle/od/soc
        cases = {(r["vehicle_key"], r["od_id"], r["soc_frac"]) for r in grp}
        summary["by_infra"][tag] = {
            "N_keys": len(grp),
            "N_cases": len(cases),
            "F": sum(1 for r in grp if r["disposition"] == "F"),
            "I": sum(1 for r in grp if r["disposition"] == "I"),
            "U": sum(1 for r in grp if r["disposition"] == "U"),
        }
    (out / "panel_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["U"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
