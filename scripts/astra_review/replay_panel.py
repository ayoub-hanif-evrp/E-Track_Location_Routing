#!/usr/bin/env python3
"""Replay B3 witnesses under the primary protocol. Negatives stay U until proven."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
import time
from collections import defaultdict
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute  # noqa: E402
from astra_review.charge_check import audit_witness_charges  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402
from astra_review.eval_ops import (  # noqa: E402
    case_identity,
    hos_audit,
    load_ckpt,
    prepare_protocol,
    save_ckpt,
    tru_totals,
)
from astra_review.ops_instance import operational_instance  # noqa: E402
from astra_review.paths import LEGACY_ART, PRIMARY_GEOMETRY, ROOT, RUN  # noqa: E402
from astra_review.replay_guard import replay_solution_checked as replay_solution  # noqa: E402
from astra_review.session import (  # noqa: E402
    load_physical_actions,
    load_solver_actions,
    prepared_parts,
    schema_pair_ok,
)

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
    fields: list[str] = []
    for row in data:
        for k in row:
            if k not in fields:
                fields.append(k)
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    tmp.replace(path)


def search_fingerprint(inst, permitted: set[str], meta: dict) -> dict:
    arcs = sorted(str(a) for a in (getattr(inst, "allowed_arc_ids", None) or []))
    return {
        "geometry": PRIMARY_GEOMETRY,
        "hos_in_search": bool(getattr(inst, "hos_in_search", False)),
        "hos_rest_nodes": sorted(str(n) for n in (getattr(inst, "hos_rest_nodes", None) or [])),
        "hos_max_continuous_driving_steps": getattr(inst, "hos_max_continuous_driving_steps", None),
        "hos_min_break_steps": getattr(inst, "hos_min_break_steps", None),
        "hos_max_daily_driving_steps": getattr(inst, "hos_max_daily_driving_steps", None),
        "active_stations": sorted(permitted),
        "n_allowed_arcs": len(arcs),
        "allowed_arc_digest": None if not arcs else __import__("hashlib").sha256(",".join(arcs).encode()).hexdigest(),
        "time_step_min": getattr(inst, "time_step_min", None),
        "energy_quantum_kwh": getattr(inst, "energy_quantum_kwh", None),
        "E_truck_min": getattr(inst, "E_truck_min", None),
        "E_truck_init": getattr(inst, "E_truck_init", None),
        "E_truck_cap": getattr(inst, "E_truck_cap", None),
        "apply_charge_taper": bool(getattr(inst, "apply_charge_taper", True)),
        "deadline_steps": getattr(inst, "deadline_steps", None),
        "physical_identity": meta.get("resolved_physical_identity_sha256"),
        "terrain_hash": meta.get("terrain_hash"),
    }


def main() -> int:
    out = RUN / "phase2"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    index_path = LEGACY_ART / "phase2" / "panel_index.csv"
    if (out / "panel_index.csv").is_file():
        index_path = out / "panel_index.csv"
    index = rows(index_path)
    by_setup: dict[tuple, list[dict]] = defaultdict(list)
    for r in index:
        by_setup[(r["vehicle_key"], r["od_id"], float(r["soc_frac"]))].append(r)

    results = []
    n_prep = n_replay = n_solve = n_reuse = 0
    t_all = time.perf_counter()
    for setup, keys in sorted(by_setup.items()):
        vehicle, od, soc = setup
        pack = None
        for rec in sorted(keys, key=lambda r: r["infra_tag"]):
            key = rec["physical_key"]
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
                solver_budget={"max_seconds": 0, "max_expansions": 0, "kind": "replay"},
            )
            cpath = ckpt / f"{key.replace('|', '_')}.json"
            cached = load_ckpt(cpath, ident)
            if cached:
                n_reuse += 1
                results.append(cached)
                print(f"REUSE {key} {cached.get('disposition')} {cached.get('reason')}", flush=True)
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
                "geometry": PRIMARY_GEOMETRY,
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
                "hos_ok": None,
                "charge_ok": None,
                "first_violation": None,
                "prepare_s": None,
                "eval_s": None,
            }
            try:
                if pack is None:
                    tp = time.perf_counter()
                    pack = prepare_protocol(
                        vehicle_key=vehicle,
                        od_id=od,
                        soc=soc,
                        geometry_version=PRIMARY_GEOMETRY,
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
                row["search_fingerprint"] = search_fingerprint(inst, permitted, meta)
                served = rec["historical_served"] in {True, "True", "true"}
                if served:
                    trace = ROOT / rec["evidence_path"]
                    solver = load_solver_actions(trace)
                    physical = load_physical_actions(trace)
                    schema = schema_pair_ok(solver, physical)
                    if not schema["one_to_one"]:
                        row.update(
                            disposition="U",
                            reason="schema_mismatch",
                            first_violation=str(schema["mismatches"][:3]),
                        )
                    else:
                        drep = replay_solution(inst, solver)
                        crep, extras = continuous_replay_multiroute(
                            ctx, inst, solver, emit_trace=True
                        )
                        n_replay += 1
                        tru = tru_totals(extras, refrigeration_on=True)
                        hos = hos_audit(inst, extras, refrigeration_on=True)
                        charges = audit_witness_charges(inst, solver, physical, ctx=ctx)
                        row["discrete_ok"] = drep.ok is True
                        row["continuous_ok"] = crep.ok is True
                        row["trace_complete"] = tru["trace_complete"]
                        row["E_refrig_total_kwh"] = tru["E_refrig_total_kwh"]
                        row["hos_ok"] = hos["hos_ok"]
                        row["charge_ok"] = charges["ok"] is True
                        row["n_charges"] = charges.get("n_charges")
                        row["min_soc"] = getattr(extras, "min_soc", None)
                        row["arrival_soc"] = getattr(extras, "arrival_soc", None)
                        if (
                            drep.ok is True
                            and crep.ok is True
                            and hos["hos_ok"] is True
                            and tru["trace_complete"] is True
                            and tru["E_refrig_total_kwh"] is not None
                            and charges["ok"] is True
                        ):
                            row["disposition"] = "F"
                            row["reason"] = "fresh_replay_corrected_geometry"
                            row["evidence_level"] = "fresh_replay"
                        else:
                            row["disposition"] = "U"
                            row["reason"] = "replay_rejected"
                            row["evidence_level"] = "unresolved"
                            row["first_violation"] = (
                                getattr(drep, "reason", None)
                                or crep.reason
                                or (None if hos["hos_ok"] is True else f"hos_audit:{hos.get('hos_notes')}")
                                or tru["missing_reason"]
                                or charges.get("reason")
                            )
                            if charges["ok"] is not True:
                                fails = [c for c in charges.get("charges") or [] if c.get("ok") is not True]
                                row["charge_fail"] = fails[:3]
                else:
                    row["disposition"] = "U"
                    row["reason"] = "negative_not_reusable_after_geometry_change"
                    row["evidence_level"] = "unresolved"
            except Exception as exc:  # noqa: BLE001
                row["disposition"] = "U"
                row["reason"] = f"exception:{type(exc).__name__}:{exc}"
                row["evidence_level"] = "unresolved"
            row["eval_s"] = time.perf_counter() - t0
            save_ckpt(cpath, row, ident)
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
        "n_reuse": n_reuse,
        "geometry": PRIMARY_GEOMETRY,
        "wall_s": time.perf_counter() - t_all,
        "by_infra": {},
    }
    for tag in I_ORDER:
        grp = [r for r in results if r["infra_tag"] == tag]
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
