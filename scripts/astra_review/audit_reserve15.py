#!/usr/bin/env python3
"""Charge-audit 15% F rows. Replay saved witnesses; re-solve only untraced solves."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.charge_check import audit_witness_charges
from astra_review.declared_infra import installed_ids_for_infra
from astra_review.eval_ops import prepare_protocol, read_csv, replay_actions, solve_installed, write_csv
from astra_review.ops_instance import operational_instance
from astra_review.paths import ART, PRIMARY_GEOMETRY, ROOT, RUN
from astra_review.session import load_solver_actions, parse_action_blob


def main() -> int:
    src = RUN / "phase3" / "reserve15" / "reserve15_panel.csv"
    if not src.is_file():
        print("reserve15 panel missing")
        return 1
    rows = read_csv(src)
    index = {r["physical_key"]: r for r in read_csv(ART / "phase2" / "panel_index.csv")}
    packs = {}
    n_prep = n_replay = n_solve = 0
    out_rows = []
    unresolved = 0
    for rec in rows:
        row = dict(rec)
        if rec["disposition"] != "F":
            out_rows.append(row)
            continue
        setup = (rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))
        if setup not in packs:
            packs[setup] = prepare_protocol(
                vehicle_key=setup[0],
                od_id=setup[1],
                soc=setup[2],
                soc_min=0.15,
                geometry_version=PRIMARY_GEOMETRY,
            )
            n_prep += 1
        pack = packs[setup]
        installed = installed_ids_for_infra(rec["infra_tag"])
        if rec.get("reason") == "primary_witness_replayed_at_15pct":
            evid = index.get(rec["physical_key"], {}).get("evidence_path")
            if not evid:
                row["disposition"] = "U"
                row["reason"] = "missing_primary_witness_path"
                row["evidence_level"] = "unresolved"
                unresolved += 1
            else:
                actions = load_solver_actions(ROOT / evid)
                fx = replay_actions(pack, installed, actions, refrigeration_on=True, name=f"r15audit|{rec['physical_key']}")
                n_replay += 1
                ok = bool(
                    fx.get("replay_ok")
                    and fx.get("charge_ok") is True
                    and fx.get("hos_ok") is True
                    and fx.get("min_soc") is not None
                    and float(fx["min_soc"]) + 1e-12 >= 0.15
                )
                row["charge_ok"] = fx.get("charge_ok")
                row["hos_ok"] = fx.get("hos_ok")
                row["min_soc"] = fx.get("min_soc")
                if not ok:
                    row["disposition"] = "U"
                    row["reason"] = fx.get("first_violation") or "reserve15_replay_audit_failed"
                    row["evidence_level"] = "unresolved"
                    unresolved += 1
        else:
            solved = solve_installed(pack, installed, refrigeration_on=True)
            n_solve += 1
            solver = parse_action_blob(solved.get("solver_action_trace_json"))
            physical = parse_action_blob(solved.get("action_trace_json"))
            inst, _ = operational_instance(pack, installed=installed, name=f"r15resolve|{rec['physical_key']}")
            from astra_review.session import prepared_parts

            ctx, _, _, _ = prepared_parts(pack)
            charges = (
                audit_witness_charges(inst, solver, physical, ctx=ctx)
                if solver and physical
                else {"ok": False, "reason": "missing_action_trace"}
            )
            row.update(
                {
                    "disposition": solved["disposition"],
                    "reason": solved["reason"],
                    "evidence_level": solved["evidence_level"],
                    "min_soc": solved.get("min_soc"),
                    "charge_ok": charges.get("ok"),
                    "hos_ok": solved.get("hos_ok"),
                    "solver_action_trace_json": solved.get("solver_action_trace_json"),
                    "action_trace_json": solved.get("action_trace_json"),
                    "termination_reason": solved.get("termination_reason"),
                    "n_expansions": solved.get("n_expansions"),
                }
            )
            if solved["disposition"] == "F" and (
                charges.get("ok") is not True
                or solved.get("min_soc") is None
                or float(solved["min_soc"]) + 1e-12 < 0.15
            ):
                row["disposition"] = "U"
                row["reason"] = "solve_charge_or_reserve_audit_failed"
                row["evidence_level"] = "unresolved"
            if row["disposition"] == "U":
                unresolved += 1
        print(row["disposition"], rec["physical_key"], row["reason"], flush=True)
        out_rows.append(row)
    write_csv(RUN / "phase3" / "reserve15" / "reserve15_panel_audited.csv", out_rows)
    summary = {
        "n": len(out_rows),
        "F": sum(1 for r in out_rows if r["disposition"] == "F"),
        "I": sum(1 for r in out_rows if r["disposition"] == "I"),
        "U": sum(1 for r in out_rows if r["disposition"] == "U"),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "by_infra": {},
    }
    for tag in ("I0", "I1", "I2", "I3"):
        grp = [r for r in out_rows if r["infra_tag"] == tag]
        summary["by_infra"][tag] = {
            "F": sum(1 for r in grp if r["disposition"] == "F"),
            "I": sum(1 for r in grp if r["disposition"] == "I"),
            "U": sum(1 for r in grp if r["disposition"] == "U"),
            "N": len(grp),
        }
    (RUN / "phase3" / "reserve15" / "reserve15_audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["U"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
