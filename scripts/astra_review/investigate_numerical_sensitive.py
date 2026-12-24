#!/usr/bin/env python3
"""Targeted corrected-geometry numerical checks. Does not repeat the U5 I2 timeout."""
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

from astra_review.eval_ops import prepare_protocol, replay_actions, solve_installed, write_csv
from astra_review.paths import PRIMARY_GEOMETRY, RUN
from astra_review.declared_infra import installed_ids_for_infra
from astra_review.session import parse_action_blob


def _actions_from_solve(solved: dict) -> list[dict]:
    for key in ("solver_action_trace_json", "action_trace_json"):
        blob = solved.get(key)
        if blob:
            return parse_action_blob(blob)
    return []


def main() -> int:
    out = RUN / "phase3" / "numerical"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    report: dict = {
        "geometry": PRIMARY_GEOMETRY,
        "u5_i2_timeout_repeated": False,
        "notes": [
            "U5 I2 at q=1 kWh / t=1 min is not re-solved. The previous I2 timeout is left unresolved unless an I3 witness is legal under I2.",
            "Volvo Rabat-Tangier 80% I0/I1 are re-solved at q=1 / t=1 with traces, then the (1,1) actions are replayed on the primary (2,2) instance.",
        ],
    }

    print("prep eActros Casa-Tangier 80% q=1 t=1", flush=True)
    u5_pack = prepare_protocol(
        vehicle_key="eactros_600",
        od_id="casa_tangier",
        soc=0.8,
        q=1,
        time_step_min=1,
    )
    print("solve U5 I3", flush=True)
    u5_i3 = solve_installed(u5_pack, installed_ids_for_infra("I3"), refrigeration_on=True, escalate=True)
    i3_actions = _actions_from_solve(u5_i3)
    u5 = {
        "physical_key": "eactros_600|casa_tangier|0.8|I2",
        "i3_disposition": u5_i3.get("disposition"),
        "i3_reason": u5_i3.get("reason"),
        "i3_min_soc": u5_i3.get("min_soc"),
        "i3_n_expansions": u5_i3.get("n_expansions"),
        "i3_n_actions": len(i3_actions),
        "i2_disposition": "U",
        "i2_reason": "kept_unresolved_unless_i3_witness_legal_under_i2",
    }
    if u5_i3.get("disposition") == "F" and i3_actions:
        i2_replay = replay_actions(
            u5_pack,
            installed_ids_for_infra("I2"),
            i3_actions,
            refrigeration_on=True,
            name="u5|I3witness|I2",
        )
        u5["i2_replay_of_i3_witness"] = {
            k: i2_replay.get(k)
            for k in (
                "replay_ok",
                "discrete_ok",
                "continuous_ok",
                "hos_ok",
                "charge_ok",
                "min_soc",
                "first_violation",
            )
        }
        if i2_replay.get("replay_ok") is True:
            u5["i2_disposition"] = "F"
            u5["i2_reason"] = "i3_witness_legal_under_i2"
            u5["i2_min_soc"] = i2_replay.get("min_soc")
        else:
            u5["i2_disposition"] = "U"
            u5["i2_reason"] = "i3_witness_illegal_under_i2_and_i2_search_not_repeated"
    else:
        u5["i2_reason"] = "i3_witness_unavailable_and_i2_search_not_repeated"
    (out / "u5_i3_witness_i2_replay.json").write_text(json.dumps(u5, indent=2, default=str), encoding="utf-8")
    if i3_actions:
        (out / "u5_i3_actions.json").write_text(json.dumps(i3_actions, indent=2), encoding="utf-8")
    report["u5"] = u5
    print(json.dumps({"u5": u5}, indent=2, default=str), flush=True)

    volvo_rows = []
    print("prep Volvo Rabat-Tangier 80% q=1 t=1", flush=True)
    pack11 = prepare_protocol(
        vehicle_key="volvo_475",
        od_id="rabat_tangier",
        soc=0.8,
        q=1,
        time_step_min=1,
    )
    print("prep Volvo Rabat-Tangier 80% q=2 t=2", flush=True)
    pack22 = prepare_protocol(
        vehicle_key="volvo_475",
        od_id="rabat_tangier",
        soc=0.8,
        q=2,
        time_step_min=2,
    )
    for infra in ("I0", "I1"):
        print(f"solve Volvo {infra} q=1 t=1", flush=True)
        solved = solve_installed(pack11, installed_ids_for_infra(infra), refrigeration_on=True, escalate=True)
        actions = _actions_from_solve(solved)
        row = {
            "physical_key": f"volvo_475|rabat_tangier|0.8|{infra}",
            "grid": "1kWh_1min",
            "disposition": solved.get("disposition"),
            "reason": solved.get("reason"),
            "min_soc": solved.get("min_soc"),
            "objective": solved.get("objective"),
            "n_expansions": solved.get("n_expansions"),
            "n_actions": len(actions),
            "termination_reason": solved.get("termination_reason"),
        }
        if actions:
            replay11 = replay_actions(
                pack11,
                installed_ids_for_infra(infra),
                actions,
                refrigeration_on=True,
                name=f"volvo|{infra}|11",
            )
            replay22 = replay_actions(
                pack22,
                installed_ids_for_infra(infra),
                actions,
                refrigeration_on=True,
                name=f"volvo|{infra}|22",
            )
            row["replay_11"] = {
                k: replay11.get(k)
                for k in ("replay_ok", "min_soc", "arrival_soc", "elapsed_min", "first_violation", "charge_ok", "hos_ok")
            }
            row["replay_22_of_11_actions"] = {
                k: replay22.get(k)
                for k in ("replay_ok", "min_soc", "arrival_soc", "elapsed_min", "first_violation", "charge_ok", "hos_ok")
            }
            (out / f"volvo_rabat_tangier_{infra}_11_actions.json").write_text(
                json.dumps(actions, indent=2), encoding="utf-8"
            )
        volvo_rows.append(row)
        print(json.dumps(row, indent=2, default=str), flush=True)
    write_csv(out / "volvo_rabat_tangier_grid_compare.csv", volvo_rows)
    report["volvo_rabat_tangier"] = volvo_rows
    report["seconds"] = round(time.perf_counter() - t0, 1)
    (out / "numerical_sensitive_report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str), flush=True)
    unresolved = u5.get("i2_disposition") == "U" or any(r.get("disposition") == "U" for r in volvo_rows)
    return 2 if unresolved else 0


if __name__ == "__main__":
    raise SystemExit(main())
