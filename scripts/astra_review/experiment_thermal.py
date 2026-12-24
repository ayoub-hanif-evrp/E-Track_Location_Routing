#!/usr/bin/env python3
"""Cooling, hot one-minute, and respiration contrasts with complete TRU totals."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.refrigeration import respiration_heat_w
from astra_review.eval_ops import case_identity, load_ckpt, prepare_protocol, replay_actions, save_ckpt, solve_installed, write_csv
from astra_review.paths import PRIMARY_GEOMETRY, RUN
from astra_review.declared_infra import installed_ids_for_infra

RESP_W = respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=5.3)

COOL_PAIRS = [
    ("eactros_600", "casa_agadir", 0.5, "I1"),
    ("eactros_600", "casa_marrakech", 0.5, "I1"),
    ("volvo_475", "casa_marrakech", 0.5, "I3"),
]
HOT_TS1 = [
    ("eactros_600", "casa_agadir", 0.5, False),
    ("eactros_600", "casa_agadir", 0.5, True),
    ("volvo_475", "casa_agadir", 0.8, False),
    ("volvo_475", "casa_agadir", 0.8, True),
]
TRANSITIONS = [
    ("U1", "eactros_600", "casa_agadir", 0.5, "I1"),
    ("U2", "eactros_600", "casa_agadir", 0.8, "I1"),
    ("U3", "eactros_600", "casa_marrakech", 0.5, "I1"),
    ("U4", "volvo_475", "casa_agadir", 0.8, "I1"),
    ("U5", "eactros_600", "casa_tangier", 0.8, "I2"),
    ("U6", "volvo_475", "rabat_tangier", 0.8, "I2"),
    ("U7", "eactros_600", "agadir_casa", 0.8, "I3"),
]
LOW_SOC = [
    (veh, od, 0.5, "I3")
    for veh in ("eactros_600", "volvo_475")
    for od in ("casa_agadir", "casa_marrakech", "marrakech_agadir")
]


def cell_id(*parts) -> str:
    return "|".join(str(p) for p in parts)


def run_cell(out_ckpt: Path, spec: dict) -> dict:
    cid = spec["cell_id"]
    path = out_ckpt / f"{cid.replace('|', '_')}.json"
    ident = case_identity(
        case_key=cid,
        settings={
            "payload": 5300.0,
            "q": 2,
            "time_step_min": int(spec["time_step_min"]),
            "soc_min": 0.10,
            "weather_id": spec["weather_id"],
            "refrigeration_on": bool(spec["refrigeration_on"]),
            "respiration_w": spec.get("respiration_w"),
            "geometry": PRIMARY_GEOMETRY,
            "infra_tag": spec["infra_tag"],
        },
    )
    cached = load_ckpt(path, ident)
    if cached:
        return cached
    pack = prepare_protocol(
        vehicle_key=spec["vehicle_key"],
        od_id=spec["od_id"],
        soc=float(spec["soc_frac"]),
        refrigeration_on=bool(spec["refrigeration_on"]),
        weather_id=spec["weather_id"],
        time_step_min=int(spec["time_step_min"]),
        respiration_w=spec.get("respiration_w"),
        geometry_version=PRIMARY_GEOMETRY,
    )
    installed = installed_ids_for_infra(spec["infra_tag"])
    solved = solve_installed(pack, installed, refrigeration_on=bool(spec["refrigeration_on"]))
    row = {**spec, **{k: solved.get(k) for k in solved if k not in {"solver_action_trace_json", "action_trace_json"}}}
    if solved.get("solver_action_trace_json") and solved.get("disposition") == "F":
        actions = json.loads(solved["solver_action_trace_json"]) if isinstance(solved["solver_action_trace_json"], str) else solved["solver_action_trace_json"]
        fx = replay_actions(
            pack,
            installed,
            actions,
            refrigeration_on=bool(spec["refrigeration_on"]),
            name=f"thermal|{cid}",
        )
        row["E_refrig_drive_kwh"] = fx.get("E_refrig_drive_kwh")
        row["E_refrig_stationary_kwh"] = fx.get("E_refrig_stationary_kwh")
        row["E_refrig_total_kwh"] = fx.get("E_refrig_total_kwh")
        row["trace_complete"] = fx.get("trace_complete")
        row["elapsed_min"] = fx.get("elapsed_min")
        row["charge_min_phys"] = fx.get("charge_min_phys")
        row["wait_min_phys"] = fx.get("wait_min_phys")
        row["drive_min_phys"] = fx.get("drive_min_phys")
        row["charge_ok"] = fx.get("charge_ok")
        row["hos_ok"] = fx.get("hos_ok")
        row["discrete_ok"] = fx.get("discrete_ok")
        row["continuous_ok"] = fx.get("continuous_ok")
        if fx.get("replay_ok") is not True or fx.get("charge_ok") is not True or fx.get("hos_ok") is not True:
            row["disposition"] = "U"
            row["reason"] = f"thermal_replay_audit_failed:{fx.get('first_violation')}"
        elif spec["refrigeration_on"] and fx.get("E_refrig_total_kwh") is None:
            row["disposition"] = "U"
            row["reason"] = "tru_total_unavailable"
        trace_path = path.with_suffix(".actions.json")
        trace_path.write_text(
            json.dumps(
                {
                    "solver_action_trace_json": solved.get("solver_action_trace_json"),
                    "action_trace_json": solved.get("action_trace_json"),
                }
            ),
            encoding="utf-8",
        )
        row["trace_path"] = str(trace_path)
    elif solved.get("disposition") != "F":
        row["E_refrig_total_kwh"] = None
        row["missing_reason"] = "not_served"
    row["geometry"] = PRIMARY_GEOMETRY
    save_ckpt(path, row, ident)
    print(row.get("disposition"), cid, row.get("reason"), flush=True)
    return row


def main() -> int:
    out = RUN / "phase3" / "thermal"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    (out / "respiration_proxy.json").write_text(
        json.dumps(
            {
                "rate_ml_co2_per_kg_h": 7.5,
                "payload_t": 5.3,
                "respiration_w": RESP_W,
                "formula": "r * 122 * m_t * 4184 / 86400",
                "setpoint_c": 9.0,
                "UA_w_per_k": 80.0,
                "source": "configs/energy/pass2_tomato_firm_ripe.yaml and UC Davis tomato proxy",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    specs = []
    for veh, od, soc, infra in COOL_PAIRS:
        for on in (False, True):
            specs.append(
                {
                    "family": "cool_pair",
                    "cell_id": cell_id("cool_pair", veh, od, soc, infra, int(on)),
                    "vehicle_key": veh,
                    "od_id": od,
                    "soc_frac": soc,
                    "infra_tag": infra,
                    "weather_id": "cool",
                    "refrigeration_on": on,
                    "respiration_w": 0.0,
                    "time_step_min": 2,
                }
            )
    for veh, od, soc, on in HOT_TS1:
        specs.append(
            {
                "family": "hot_ts1",
                "cell_id": cell_id("hot_ts1", veh, od, soc, int(on)),
                "vehicle_key": veh,
                "od_id": od,
                "soc_frac": soc,
                "infra_tag": "I1",
                "weather_id": "hot",
                "refrigeration_on": on,
                "respiration_w": 0.0,
                "time_step_min": 1,
            }
        )
    cohort = [(f"trans_{pid}", veh, od, soc, infra) for pid, veh, od, soc, infra in TRANSITIONS]
    cohort += [(f"low_{veh}_{od}", veh, od, soc, infra) for veh, od, soc, infra in LOW_SOC]
    seen = set()
    for tag, veh, od, soc, infra in cohort:
        key = (veh, od, soc, infra)
        if key in seen:
            continue
        seen.add(key)
        for weather in ("cool", "hot"):
            for mode, on, resp in (
                ("off", False, 0.0),
                ("transmission", True, 0.0),
                ("transmission_respiration", True, RESP_W),
            ):
                specs.append(
                    {
                        "family": "cohort",
                        "cohort_tag": tag,
                        "cell_id": cell_id("cohort", veh, od, soc, infra, weather, mode),
                        "vehicle_key": veh,
                        "od_id": od,
                        "soc_frac": soc,
                        "infra_tag": infra,
                        "weather_id": weather,
                        "refrigeration_on": on,
                        "respiration_w": resp,
                        "cooling_mode": mode,
                        "time_step_min": 2,
                    }
                )
    (out / "design_index.json").write_text(json.dumps({"n": len(specs), "respiration_w": RESP_W}, indent=2), encoding="utf-8")
    t0 = time.perf_counter()
    rows = [run_cell(ckpt, spec) for spec in specs]
    write_csv(out / "thermal_cells.csv", rows)

    pairs = []
    by = {(r["vehicle_key"], r["od_id"], str(r["soc_frac"]), r["infra_tag"], r["weather_id"], r.get("cooling_mode") or ("on" if r["refrigeration_on"] in {True, "True", "true"} else "off"), str(r["time_step_min"])): r for r in rows}
    for r in rows:
        if r.get("family") != "cohort" or r.get("cooling_mode") != "off":
            continue
        on = next(
            (
                x
                for x in rows
                if x.get("family") == "cohort"
                and x["vehicle_key"] == r["vehicle_key"]
                and x["od_id"] == r["od_id"]
                and str(x["soc_frac"]) == str(r["soc_frac"])
                and x["infra_tag"] == r["infra_tag"]
                and x["weather_id"] == r["weather_id"]
                and x.get("cooling_mode") == "transmission"
            ),
            None,
        )
        if on is None:
            continue
        off_f = r.get("disposition") == "F"
        on_f = on.get("disposition") == "F"
        if off_f and on_f:
            cat = "both"
        elif off_f:
            cat = "off_only"
        elif on_f:
            cat = "on_only"
        elif r.get("disposition") == "I" and on.get("disposition") == "I":
            cat = "neither"
        else:
            cat = "unresolved"
        rec = {
            "vehicle_key": r["vehicle_key"],
            "od_id": r["od_id"],
            "soc_frac": r["soc_frac"],
            "infra_tag": r["infra_tag"],
            "weather_id": r["weather_id"],
            "category": cat,
            "off_disposition": r.get("disposition"),
            "on_disposition": on.get("disposition"),
        }
        if cat == "both":
            rec["delta_charge_min"] = None if r.get("charge_min_phys") is None or on.get("charge_min_phys") is None else float(on["charge_min_phys"]) - float(r["charge_min_phys"])
            rec["delta_wait_min"] = None if r.get("wait_min_phys") is None or on.get("wait_min_phys") is None else float(on["wait_min_phys"]) - float(r["wait_min_phys"])
            rec["delta_elapsed_min"] = None if r.get("elapsed_min") is None or on.get("elapsed_min") is None else float(on["elapsed_min"]) - float(r["elapsed_min"])
            rec["on_E_refrig_total_kwh"] = on.get("E_refrig_total_kwh")
            rec["off_E_refrig_total_kwh"] = r.get("E_refrig_total_kwh")
        else:
            rec["delta_charge_min"] = None
            rec["delta_wait_min"] = None
            rec["on_E_refrig_total_kwh"] = on.get("E_refrig_total_kwh") if on_f else None
            rec["off_E_refrig_total_kwh"] = None
        pairs.append(rec)
    write_csv(out / "thermal_pairs.csv", pairs)
    summary = {
        "n_cells": len(rows),
        "n_pairs": len(pairs),
        "wall_s": time.perf_counter() - t0,
        "categories": {k: sum(1 for r in pairs if r["category"] == k) for k in ("both", "off_only", "on_only", "neither", "unresolved")},
        "respiration_w": RESP_W,
    }
    (out / "thermal_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
