#!/usr/bin/env python3
"""Replay terrain F witnesses and require explicit charge, HOS and replay flags."""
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

from astra_review.eval_ops import (  # noqa: E402
    case_identity,
    prepare_protocol,
    read_csv,
    replay_actions,
    save_ckpt,
    write_csv,
)
from astra_review.paths import PRIMARY_GEOMETRY, RUN  # noqa: E402
from astra_review.session import parse_action_blob  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402
from astra_review.experiment_terrain import SLICES, cell_id, ckpt_path, summarize  # noqa: E402


def slice_speed_patch(terrain: str, speed: str) -> bool:
    for t, patch, label in SLICES:
        if t == terrain and label == speed:
            return patch
    raise KeyError((terrain, speed))


def ident_for(row: dict):
    cid = cell_id(row["physical_key"], row["terrain"], row["speed"])
    return case_identity(
        case_key=cid,
        settings={
            "payload": 5300.0,
            "q": 2,
            "time_step_min": 2,
            "soc_min": 0.10,
            "weather_id": "cool",
            "refrigeration_on": True,
            "geometry": PRIMARY_GEOMETRY,
            "terrain": row["terrain"],
            "speed": row["speed"],
            "infra_tag": row["infra_tag"],
        },
    )


def nested_i_ok(rows: list[dict]) -> list[dict]:
    by = {(r["physical_key"], r["terrain"], r["speed"]): r for r in rows}
    bad = []
    for r in rows:
        if r["disposition"] != "I" or r.get("reason") != "nested_from_exhausted_I3":
            continue
        i3_key = "|".join(r["physical_key"].split("|")[:3] + ["I3"])
        i3 = by.get((i3_key, r["terrain"], r["speed"]))
        if not i3 or i3["disposition"] != "I":
            bad.append({"cell": cell_id(r["physical_key"], r["terrain"], r["speed"]), "reason": "nested_I_without_I3_I"})
            continue
        if i3.get("reason") not in {"infeasible_frontier_exhausted", "reused_primary_panel"}:
            bad.append(
                {
                    "cell": cell_id(r["physical_key"], r["terrain"], r["speed"]),
                    "reason": f"I3_reason_{i3.get('reason')}",
                }
            )
    return bad


def main() -> int:
    out = RUN / "phase3" / "terrain"
    ckpt = out / "checkpoints"
    panel_path = out / "terrain_speed_panel.csv"
    rows = read_csv(panel_path)
    nested_bad = nested_i_ok(rows)
    t0 = time.perf_counter()
    packs = {}
    audit_rows = []
    n_prep = n_replay = n_fail = 0
    by_setup = defaultdict(list)
    for row in rows:
        if row["disposition"] != "F":
            continue
        if row.get("reason") == "reused_primary_panel":
            ok = str(row.get("charge_ok")).lower() == "true" and str(row.get("hos_ok")).lower() == "true"
            audit_rows.append(
                {
                    "cell": cell_id(row["physical_key"], row["terrain"], row["speed"]),
                    "physical_key": row["physical_key"],
                    "terrain": row["terrain"],
                    "speed": row["speed"],
                    "infra_tag": row["infra_tag"],
                    "source": "reused_primary_panel",
                    "replay_ok": True if ok else False,
                    "charge_ok": row.get("charge_ok"),
                    "hos_ok": row.get("hos_ok"),
                    "min_soc": row.get("min_soc"),
                    "status": "kept_F" if ok else "missing_primary_flags",
                }
            )
            if not ok:
                n_fail += 1
                row["disposition"] = "U"
                row["reason"] = "missing_primary_charge_or_hos_flags"
            continue
        by_setup[(row["vehicle_key"], row["od_id"], float(row["soc_frac"]), row["terrain"], row["speed"])].append(row)

    for setup, group in by_setup.items():
        vehicle, od, soc, terrain, speed = setup
        if setup not in packs:
            packs[setup] = prepare_protocol(
                vehicle_key=vehicle,
                od_id=od,
                soc=soc,
                speed_patch=slice_speed_patch(terrain, speed),
                terrain_profile_version=terrain,
                geometry_version=PRIMARY_GEOMETRY,
            )
            n_prep += 1
        pack = packs[setup]
        for row in group:
            cid = cell_id(row["physical_key"], row["terrain"], row["speed"])
            path = ckpt_path(ckpt, cid)
            blob = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
            raw = blob.get("solver_action_trace_json") or row.get("solver_action_trace_json")
            acts = parse_action_blob(raw) if raw else []
            rec = {
                "cell": cid,
                "physical_key": row["physical_key"],
                "terrain": terrain,
                "speed": speed,
                "infra_tag": row["infra_tag"],
                "source": row.get("reason"),
            }
            if not acts:
                rec.update({"status": "missing_actions", "replay_ok": False})
                n_fail += 1
                row["disposition"] = "U"
                row["reason"] = "terrain_f_missing_actions"
                audit_rows.append(rec)
                print("U", cid, rec["status"], flush=True)
                continue
            fx = replay_actions(
                pack,
                installed_ids_for_infra(row["infra_tag"]),
                acts,
                refrigeration_on=True,
                name=f"terrain_audit|{cid}",
            )
            n_replay += 1
            rec.update(
                {
                    "replay_ok": fx.get("replay_ok"),
                    "charge_ok": fx.get("charge_ok"),
                    "hos_ok": fx.get("hos_ok"),
                    "discrete_ok": fx.get("discrete_ok"),
                    "continuous_ok": fx.get("continuous_ok"),
                    "min_soc": fx.get("min_soc"),
                    "first_violation": fx.get("first_violation"),
                }
            )
            if fx.get("replay_ok") is True and fx.get("charge_ok") is True and fx.get("hos_ok") is True:
                rec["status"] = "verified_F"
                row["charge_ok"] = True
                row["hos_ok"] = True
                row["discrete_ok"] = fx.get("discrete_ok")
                row["continuous_ok"] = fx.get("continuous_ok")
                row["min_soc"] = fx.get("min_soc")
            else:
                rec["status"] = "failed_audit"
                n_fail += 1
                row["disposition"] = "U"
                row["reason"] = f"terrain_f_audit_failed:{fx.get('first_violation')}"
                row["charge_ok"] = fx.get("charge_ok")
                row["hos_ok"] = fx.get("hos_ok")
            ident = blob.get("identity") or ident_for(row)
            save_ckpt(path, {k: v for k, v in {**blob, **row}.items() if k not in {"schema", "identity"}}, ident)
            audit_rows.append(rec)
            print(rec["status"], cid, rec.get("min_soc"), flush=True)

    write_csv(out / "terrain_f_witness_audit.csv", audit_rows)
    write_csv(panel_path, rows)
    summary_path = out / "terrain_speed_summary.json"
    prior = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else {}
    summary = summarize(
        rows,
        int(prior.get("n_prepare") or 0),
        int(prior.get("n_replay") or 0),
        int(prior.get("n_solve") or 0),
        int(prior.get("n_nested") or 0),
        t0,
    )
    summary["wall_s"] = prior.get("wall_s")
    summary["priority_only"] = False
    summary["f_audit"] = {
        "n_audit": len(audit_rows),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_fail": n_fail,
        "nested_i_failures": nested_bad,
        "wall_s": time.perf_counter() - t0,
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary["f_audit"], indent=2))
    return 2 if n_fail or nested_bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
