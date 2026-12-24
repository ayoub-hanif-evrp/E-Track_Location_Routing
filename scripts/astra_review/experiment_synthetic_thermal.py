#!/usr/bin/env python3
"""Distinct synthetic 10/20/30/40 C sweep. Historical cool/hot fixtures stay guarded."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time
from dataclasses import replace
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.refrigeration import tru_electrical_power_w  # noqa: E402
from morocco_etruck.energy.weather import CorridorWeatherDay  # noqa: E402
from morocco_etruck.optimization.multiroute_physics import drive_table_for_macro  # noqa: E402
from astra_review.eval_ops import prepare_protocol, replay_actions, solve_installed, write_csv  # noqa: E402
from astra_review.paths import ART, FE, ROOT  # noqa: E402
from astra_review.session import load_solver_actions, prepared_parts  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402

TEMPS = (10.0, 20.0, 30.0, 40.0)
TRANSITIONS = [
    ("U1", "eactros_600", "casa_agadir", 0.5, "I1"),
    ("U2", "eactros_600", "casa_agadir", 0.8, "I1"),
    ("U3", "eactros_600", "casa_marrakech", 0.5, "I1"),
    ("U4", "volvo_475", "casa_agadir", 0.8, "I1"),
    ("U5", "eactros_600", "casa_tangier", 0.8, "I2"),
    ("U6", "volvo_475", "rabat_tangier", 0.8, "I2"),
    ("U7", "eactros_600", "agadir_casa", 0.8, "I3"),
]


def override_temperature(weather: CorridorWeatherDay, t_c: float) -> CorridorWeatherDay:
    points = {k: replace(p, T_mean_c=float(t_c)) for k, p in weather.points.items()}
    return CorridorWeatherDay(day_id=f"synthetic_{int(t_c)}C", date="synthetic", points=points)


def rebuild_tables(pack: dict, weather: CorridorWeatherDay) -> None:
    ctx, tmpl, cfg, meta = prepared_parts(pack)
    ctx.weather = weather
    vehicle_yaml = ROOT / str(meta.get("vehicle_yaml") or "configs/vehicles/eactros_600.yaml")
    fridge_yaml = ROOT / str(meta.get("refrigeration_yaml") or meta.get("fridge_yaml") or "configs/energy/pass2_tomato_firm_ripe.yaml")
    e_min = int(getattr(tmpl, "E_truck_min", 0) or 0)
    e_cap = int(getattr(tmpl, "E_truck_cap", 0) or 0)
    q = int(getattr(tmpl, "energy_quantum_kwh", 2) or 2)
    ts = int(getattr(tmpl, "time_step_min", 2) or 2)
    for arc in tmpl.arcs:
        aid = str(getattr(arc, "arc_id", "") or "")
        macro = ctx.macros_by_arc_id.get(aid)
        if macro is None:
            continue
        table = drive_table_for_macro(
            macro,
            vehicle=ctx.vehicle,
            fridge=ctx.fridge,
            weather=weather,
            gcm_kg=ctx.gcm_kg,
            refrigeration_on=bool(ctx.refrigeration_on),
            power_source=str(ctx.power_source),
            E_truck_min=e_min,
            E_truck_cap=e_cap,
            E_trailer_min=getattr(tmpl, "E_trailer_min", None),
            E_trailer_cap=getattr(tmpl, "E_trailer_cap", None),
            energy_quantum_kwh=q,
            time_step_min=ts,
            vehicle_yaml=vehicle_yaml,
            fridge_yaml=fridge_yaml,
            cache_dir=None,
            speed_policy=ctx.speed_policy,
        )
        object.__setattr__(arc, "drive_table", table) if hasattr(arc, "__dataclass_fields__") else setattr(arc, "drive_table", table)


def main() -> int:
    out = ART / "phase3" / "synthetic_thermal"
    out.mkdir(parents=True, exist_ok=True)
    pack0 = prepare_protocol(vehicle_key="eactros_600", od_id="casa_agadir", soc=0.8)
    ctx0, tmpl0, cfg0, meta0 = prepared_parts(pack0)
    fridge = ctx0.fridge
    power_rows = []
    for t in TEMPS:
        power_rows.append(
            {
                "T_amb_c": t,
                "setpoint_c": fridge.setpoint_c,
                "UA_w_per_k": fridge.UA_w_per_k,
                "tru_transmission_w": tru_electrical_power_w(t, replace(fridge, respiration_w=0.0)),
                "tru_transmission_respiration_w": tru_electrical_power_w(t, fridge),
                "respiration_w": getattr(fridge, "respiration_w", 0.0),
                "uc_davis_respiration_proxy_w": 7.5 * 122.0 * 5.3 * 4184.0 / 86400.0,
                "wind_held": "cool-fixture wind and pressure retained; only T_mean_c replaced",
                "respiration_note": "Production tomato yaml leaves respiration_w at 0. Proxy is a labeled UC Davis check, not a live load.",
            }
        )
    write_csv(out / "synthetic_tru_power.csv", power_rows)

    import pandas as pd

    pairs = {
        r["pair_id"]: r
        for r in pd.read_csv(
            FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
        ).to_dict("records")
    }
    rows = []
    t0 = time.perf_counter()
    n_solve = n_replay = n_prep = 0
    for pair_id, vehicle, od, soc, infra in TRANSITIONS:
        pack = prepare_protocol(vehicle_key=vehicle, od_id=od, soc=soc, weather_id="cool")
        n_prep += 1
        ctx, tmpl, cfg, meta = prepared_parts(pack)
        cool_weather = ctx.weather
        installed = installed_ids_for_infra(infra)
        evid = pairs[pair_id]["b3_trace_path"]
        actions = load_solver_actions(ROOT / evid)
        for t in TEMPS:
            weather = override_temperature(cool_weather, t)
            rebuild_tables(pack, weather)
            fx = replay_actions(
                pack,
                installed,
                actions,
                refrigeration_on=True,
                name=f"syn|{pair_id}|{t}",
            )
            n_replay += 1
            if fx.get("replay_ok"):
                disp, reason, level = "F", "cool_witness_replays_at_synthetic_T", "fresh_replay"
                min_soc = fx.get("min_soc")
            else:
                solved = solve_installed(pack, installed, refrigeration_on=True)
                n_solve += 1
                disp, reason, level = solved["disposition"], solved["reason"], solved["evidence_level"]
                min_soc = solved.get("min_soc")
            rows.append(
                {
                    "pair_id": pair_id,
                    "vehicle_key": vehicle,
                    "od_id": od,
                    "soc_frac": soc,
                    "infra_tag": infra,
                    "T_amb_c": t,
                    "protocol": "synthetic_constant_temperature",
                    "historical_fixture": False,
                    "disposition": disp,
                    "reason": reason,
                    "evidence_level": level,
                    "min_soc": min_soc,
                    "replay_first_violation": fx.get("first_violation"),
                }
            )
            print(disp, pair_id, t, reason, flush=True)
    write_csv(out / "synthetic_thermal_transitions.csv", rows)
    summary = {
        "n": len(rows),
        "F": sum(1 for r in rows if r["disposition"] == "F"),
        "I": sum(1 for r in rows if r["disposition"] == "I"),
        "U": sum(1 for r in rows if r["disposition"] == "U"),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "wall_s": time.perf_counter() - t0,
        "temps_c": list(TEMPS),
        "note": "Distinct synthetic protocol. Historical cool/hot fixture guards were not relaxed. Wind and pressure stay at the cool fixture.",
    }
    (out / "synthetic_thermal_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
