#!/usr/bin/env python3
"""Exact-departure audit: physical SOC energy versus legacy_round and conservative_floor_q."""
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

from morocco_etruck.energy.battery_bounds import declared_init_kwh_from_soc  # noqa: E402
from astra_review.eval_ops import (  # noqa: E402
    load_ckpt,
    prepare_protocol,
    read_csv,
    replay_actions,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.paths import ART, ROOT  # noqa: E402
from astra_review.session import load_solver_actions  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402

VEHICLES = {
    "eactros_600": 600.0,
    "volvo_475": 475.0,
}


def identity_rows() -> list[dict]:
    rows = []
    for vehicle, usable in VEHICLES.items():
        for soc in (0.5, 0.8):
            physical = soc * usable
            legacy = declared_init_kwh_from_soc(soc, usable, quantum_kwh=2, policy="legacy_round")
            conservative = declared_init_kwh_from_soc(soc, usable, quantum_kwh=2, policy="conservative_floor_q")
            rows.append(
                {
                    "vehicle_key": vehicle,
                    "soc_frac": soc,
                    "usable_kwh": usable,
                    "physical_kwh": physical,
                    "legacy_round_kwh": legacy,
                    "conservative_floor_q_kwh": conservative,
                    "legacy_minus_physical_kwh": legacy - physical,
                    "conservative_minus_physical_kwh": conservative - physical,
                    "policies_differ": legacy != conservative,
                }
            )
    return rows


def main() -> int:
    out = ART / "phase1" / "exact_departure"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    ids = identity_rows()
    write_csv(out / "departure_identity.csv", ids)

    panel = read_csv(ART / "phase2" / "panel_results.csv")
    index = {r["physical_key"]: r for r in read_csv(ART / "phase2" / "panel_index.csv")}
    # Re-evaluate keys whose declared init differs across policies.
    targets = [
        r
        for r in panel
        if any(
            i["vehicle_key"] == r["vehicle_key"]
            and abs(float(i["soc_frac"]) - float(r["soc_frac"])) < 1e-12
            and i["policies_differ"]
            for i in ids
        )
    ]
    rows = []
    n_prep = n_replay = n_solve = 0
    t0 = time.perf_counter()
    packs: dict[tuple, dict] = {}
    for rec in targets:
        key = rec["physical_key"]
        path = ckpt / f"{key.replace('|', '_')}.json"
        cached = load_ckpt(path)
        if cached:
            rows.append(cached)
            continue
        setup = (rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))
        if setup not in packs:
            packs[setup] = prepare_protocol(
                vehicle_key=setup[0],
                od_id=setup[1],
                soc=setup[2],
                init_energy_policy="conservative_floor_q",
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
            "legacy_disposition": rec["disposition"],
            "init_energy_policy": "conservative_floor_q",
        }
        evid = (index.get(key) or {}).get("evidence_path")
        replayed = None
        if rec["disposition"] == "F" and evid:
            try:
                actions = load_solver_actions(ROOT / evid)
                replayed = replay_actions(
                    pack,
                    installed,
                    actions,
                    refrigeration_on=True,
                    name=f"cons|{key}",
                )
                n_replay += 1
            except Exception as exc:  # noqa: BLE001
                replayed = {"replay_ok": False, "first_violation": str(exc)}
        if replayed and replayed.get("replay_ok"):
            row.update(
                {
                    "disposition": "F",
                    "reason": "legacy_witness_replays_under_conservative_init",
                    "evidence_level": "fresh_replay",
                    "min_soc": replayed.get("min_soc"),
                    "legacy_positive_lost": False,
                }
            )
        else:
            solved = solve_installed(pack, installed, refrigeration_on=True)
            n_solve += 1
            row.update(
                {
                    "disposition": solved["disposition"],
                    "reason": solved["reason"],
                    "evidence_level": solved["evidence_level"],
                    "min_soc": solved.get("min_soc"),
                    "legacy_positive_lost": rec["disposition"] == "F" and solved["disposition"] != "F",
                    "solver_status": solved.get("solver_status"),
                    "termination_reason": solved.get("termination_reason"),
                    "n_expansions": solved.get("n_expansions"),
                    "legacy_replay_first_violation": None if not replayed else replayed.get("first_violation"),
                }
            )
        save_ckpt(path, row)
        rows.append(row)
        print(row["disposition"], key, row["reason"], flush=True)

    write_csv(out / "conservative_panel.csv", rows)
    summary = {
        "n_identity": len(ids),
        "n_policy_diff_keys": len(targets),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "n_legacy_positive_lost": sum(1 for r in rows if r.get("legacy_positive_lost")),
        "volvo_50_physical_kwh": 237.5,
        "volvo_50_legacy_kwh": 238,
        "volvo_50_conservative_kwh": 236,
        "wall_s": time.perf_counter() - t0,
        "note": "Primary protocol remains legacy_round. Conservative results are a separate treatment.",
    }
    (out / "exact_departure_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
