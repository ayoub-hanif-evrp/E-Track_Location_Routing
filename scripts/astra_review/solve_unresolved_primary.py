#!/usr/bin/env python3
"""Solve primary keys that remain U after corrected-geometry replay.

Does not repeat a recorded identical timeout. Historical negatives are solved
once because the grade correction changed the effective search problem.
"""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time
from collections import defaultdict

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402
from astra_review.eval_ops import (  # noqa: E402
    case_identity,
    load_ckpt,
    prepare_protocol,
    read_csv,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.paths import PRIMARY_GEOMETRY, RUN  # noqa: E402

SKIP_REASONS = {
    "kept_unresolved_transition_timeout",
}


def main() -> int:
    panel_path = RUN / "phase2" / "panel_results.csv"
    if not panel_path.is_file():
        raise SystemExit("missing final_v1 panel_results.csv")
    panel = read_csv(panel_path)
    out = RUN / "phase2"
    ckpt = out / "solve_checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    by_setup = defaultdict(list)
    for rec in panel:
        by_setup[(rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))].append(rec)

    n_prep = n_solve = n_skip = n_reuse = 0
    t0 = time.perf_counter()
    updated = []
    for setup, keys in sorted(by_setup.items()):
        vehicle, od, soc = setup
        pack = None
        for rec in sorted(keys, key=lambda r: r["infra_tag"]):
            key = rec["physical_key"]
            if rec.get("disposition") != "U":
                updated.append(rec)
                continue
            if rec.get("reason") in SKIP_REASONS:
                n_skip += 1
                updated.append(rec)
                print(f"SKIP {key} {rec.get('reason')}", flush=True)
                continue
            ident = case_identity(
                case_key=key,
                settings={
                    "payload": 5300.0,
                    "q": 2,
                    "time_step_min": 2,
                    "soc_min": 0.10,
                    "weather_id": "cool",
                    "refrigeration_on": True,
                    "geometry": PRIMARY_GEOMETRY,
                    "infra_tag": rec["infra_tag"],
                },
            )
            cpath = ckpt / f"{key.replace('|', '_')}.json"
            cached = load_ckpt(cpath, ident)
            if cached:
                n_reuse += 1
                merged = dict(rec)
                merged.update({k: cached.get(k) for k in cached if k not in {"schema", "identity"}})
                updated.append(merged)
                print(f"REUSE {key} {merged.get('disposition')} {merged.get('reason')}", flush=True)
                continue
            if pack is None:
                pack = prepare_protocol(vehicle_key=vehicle, od_id=od, soc=soc, geometry_version=PRIMARY_GEOMETRY)
                n_prep += 1
            installed = installed_ids_for_infra(rec["infra_tag"])
            solved = solve_installed(pack, installed, refrigeration_on=True, escalate=True)
            n_solve += 1
            merged = dict(rec)
            merged.update(
                {
                    "disposition": solved["disposition"],
                    "reason": solved["reason"],
                    "evidence_level": solved["evidence_level"],
                    "min_soc": solved.get("min_soc"),
                    "arrival_soc": solved.get("arrival_soc"),
                    "objective": solved.get("objective"),
                    "solver_status": solved.get("solver_status"),
                    "termination_reason": solved.get("termination_reason"),
                    "n_expansions": solved.get("n_expansions"),
                    "hos_ok": solved.get("hos_ok"),
                    "discrete_ok": solved.get("discrete_ok"),
                    "continuous_ok": solved.get("continuous_ok"),
                    "geometry": PRIMARY_GEOMETRY,
                }
            )
            # A solve labelled F still needs an independent charge check on the saved actions.
            if merged["disposition"] == "F":
                from astra_review.charge_check import audit_witness_charges
                from astra_review.ops_instance import operational_instance
                from astra_review.session import parse_action_blob

                inst, _ = operational_instance(pack, installed=installed, name=f"solve|{key}")
                from astra_review.session import prepared_parts

                ctx, _, _, _ = prepared_parts(pack)
                solver = parse_action_blob(solved.get("solver_action_trace_json"))
                physical = parse_action_blob(solved.get("action_trace_json"))
                charges = audit_witness_charges(inst, solver, physical, ctx=ctx) if solver and physical else {"ok": False, "reason": "missing_action_trace"}
                merged["charge_ok"] = charges.get("ok")
                if charges.get("ok") is not True:
                    merged["disposition"] = "U"
                    merged["reason"] = "solve_charge_audit_failed"
                    merged["evidence_level"] = "unresolved"
                    merged["charge_fail"] = (charges.get("charges") or [])[:3]
            save_ckpt(cpath, merged, ident)
            updated.append(merged)
            print(f"{merged['disposition']} {key} {merged['reason']}", flush=True)

    write_csv(out / "panel_results.csv", updated)
    summary = {
        "n_keys": len(updated),
        "F": sum(1 for r in updated if r["disposition"] == "F"),
        "I": sum(1 for r in updated if r["disposition"] == "I"),
        "U": sum(1 for r in updated if r["disposition"] == "U"),
        "n_prepare": n_prep,
        "n_solve": n_solve,
        "n_skip": n_skip,
        "n_reuse": n_reuse,
        "geometry": PRIMARY_GEOMETRY,
        "wall_s": time.perf_counter() - t0,
    }
    (out / "panel_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["U"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
