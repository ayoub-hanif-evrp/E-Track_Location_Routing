#!/usr/bin/env python3
"""(1 kWh, 1 min) numerical check on the primary panel. Witness replay before a new search."""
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


def _ident(key: str, infra: str):
    return case_identity(
        case_key=key,
        settings={
            "payload": 5300.0,
            "q": 1,
            "time_step_min": 1,
            "soc_min": 0.10,
            "weather_id": "cool",
            "refrigeration_on": True,
            "geometry": PRIMARY_GEOMETRY,
            "infra_tag": infra,
        },
    )


def main() -> int:
    out = RUN / "phase3" / "numerical_panel"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    panel = read_csv(primary_panel_csv())
    index = {r["physical_key"]: r for r in read_csv(panel_index_csv())}
    trans = {}
    sensitive_path = RUN / "phase3" / "numerical" / "numerical_sensitive_report.json"
    sensitive = json.loads(sensitive_path.read_text(encoding="utf-8")) if sensitive_path.is_file() else {}
    rows = []
    n_prep = n_replay = n_solve = n_reuse = 0
    t0 = time.perf_counter()
    packs = {}
    for rec in panel:
        key = rec["physical_key"]
        path = ckpt / f"{key.replace('|', '_')}.json"
        ident = _ident(key, rec["infra_tag"])
        cached = load_ckpt(path, ident)
        if cached:
            rows.append(cached)
            continue
        tkey = (rec["vehicle_key"], rec["od_id"], str(float(rec["soc_frac"])), rec["infra_tag"])
        setup = (rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))
        if setup not in packs:
            packs[setup] = prepare_protocol(
                vehicle_key=setup[0],
                od_id=setup[1],
                soc=setup[2],
                q=1,
                time_step_min=1,
                geometry_version=PRIMARY_GEOMETRY,
            )
            n_prep += 1
        pack = packs[setup]
        installed = installed_ids_for_infra(rec["infra_tag"])
        row = {
            "physical_key": key,
            "vehicle_key": rec["vehicle_key"],
            "od_id": rec["od_id"],
            "soc_frac": rec["soc_frac"],
            "infra_tag": rec["infra_tag"],
            "q_kwh": 1,
            "time_step_min": 1,
            "primary_disposition": rec["disposition"],
        }
        evid = (index.get(key) or {}).get("evidence_path")
        if rec["disposition"] == "F" and evid:
            try:
                fx = replay_actions(
                    pack,
                    installed,
                    load_solver_actions(ROOT / evid),
                    refrigeration_on=True,
                    name=f"q11|{key}",
                )
                n_replay += 1
                if fx.get("replay_ok") and fx.get("charge_ok") is True and fx.get("hos_ok") is True:
                    row.update(
                        {
                            "disposition": "F",
                            "reason": "primary_witness_replays_on_1kwh_1min",
                            "evidence_level": "fresh_replay",
                            "min_soc": fx.get("min_soc"),
                            "charge_ok": fx.get("charge_ok"),
                            "hos_ok": fx.get("hos_ok"),
                            "discrete_ok": fx.get("discrete_ok"),
                            "continuous_ok": fx.get("continuous_ok"),
                        }
                    )
                    row["geometry"] = PRIMARY_GEOMETRY
                    save_ckpt(path, row, ident)
                    rows.append(row)
                    print("F", key, row["reason"], flush=True)
                    continue
            except Exception as exc:  # noqa: BLE001
                row["replay_error"] = str(exc)
        # Do not repeat the unchanged U5 I2 timeout. Accept the I3 witness if it is legal under I2.
        u5 = (sensitive.get("u5") or {})
        if key == "eactros_600|casa_tangier|0.8|I2" and u5.get("i2_disposition") == "F":
            acts_path = RUN / "phase3" / "numerical" / "u5_i3_actions.json"
            if acts_path.is_file():
                blob = json.loads(acts_path.read_text(encoding="utf-8"))
                if isinstance(blob, list):
                    acts = blob
                else:
                    acts = blob.get("solver_actions") or blob.get("actions") or blob.get("solver_action_trace_json") or []
                if isinstance(acts, str):
                    acts = parse_action_blob(acts)
                fx = replay_actions(pack, installed, acts, refrigeration_on=True, name=f"q11|{key}|i3witness")
                n_replay += 1
                if fx.get("replay_ok") and fx.get("charge_ok") is True and fx.get("hos_ok") is True:
                    row.update(
                        {
                            "disposition": "F",
                            "reason": "i3_witness_legal_under_i2",
                            "evidence_level": "fresh_replay",
                            "min_soc": fx.get("min_soc"),
                            "charge_ok": fx.get("charge_ok"),
                            "hos_ok": fx.get("hos_ok"),
                            "discrete_ok": fx.get("discrete_ok"),
                            "continuous_ok": fx.get("continuous_ok"),
                            "geometry": PRIMARY_GEOMETRY,
                        }
                    )
                    save_ckpt(path, row, ident)
                    rows.append(row)
                    print("F", key, row["reason"], flush=True)
                    continue
            row.update(
                {
                    "disposition": "U",
                    "reason": "kept_unresolved_transition_timeout",
                    "evidence_level": "unresolved",
                    "min_soc": None,
                    "geometry": PRIMARY_GEOMETRY,
                }
            )
            save_ckpt(path, row, ident)
            rows.append(row)
            print("U", key, row["reason"], flush=True)
            continue
        solved = solve_installed(pack, installed, refrigeration_on=True)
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
                "charge_ok": solved.get("charge_ok"),
                "hos_ok": solved.get("hos_ok"),
                "discrete_ok": solved.get("discrete_ok"),
                "continuous_ok": solved.get("continuous_ok"),
            }
        )
        row["geometry"] = PRIMARY_GEOMETRY
        save_ckpt(path, row, ident)
        rows.append(row)
        print(row["disposition"], key, row["reason"], flush=True)

    write_csv(out / "numerical_panel.csv", rows)
    summary = {
        "n": len(rows),
        "F": sum(1 for r in rows if r["disposition"] == "F"),
        "I": sum(1 for r in rows if r["disposition"] == "I"),
        "U": sum(1 for r in rows if r["disposition"] == "U"),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "n_reuse": n_reuse,
        "wall_s": time.perf_counter() - t0,
        "note": "Primary (2,2) witness replay is attempted first. Unchanged U5 timeout is not repeated.",
    }
    (out / "numerical_panel_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
