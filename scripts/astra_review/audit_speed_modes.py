#!/usr/bin/env python3
"""Compare prescribed, peak-adaptive and continuous-only speed on the audited missions."""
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

from morocco_etruck.optimization.arc_preprocessing import simulate_drive_from_soc  # noqa: E402
from morocco_etruck.optimization.drive_table_cache import speed_policy_digest  # noqa: E402
from astra_review.eval_ops import load_ckpt, replay_actions, save_ckpt, solve_installed, write_csv  # noqa: E402
from astra_review.paths import ART, ROOT  # noqa: E402
from astra_review.session import load_solver_actions, prepared_parts  # noqa: E402
from astra_review.speed_modes import prepare_speed_mode  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402

CASES = [
    ("eactros_600", "casa_agadir", 0.8, "I1"),
    ("eactros_600", "agadir_casa", 0.8, "I3"),
    ("volvo_475", "casa_agadir", 0.8, "I1"),
    ("volvo_475", "agadir_casa", 0.8, "I3"),
    ("eactros_600", "casa_marrakech", 0.8, "I0"),  # flatter control
]
MODES = ("prescribed", "peak", "continuous_only")
WATCH = {"4cdd8ccfa29a6839", "de460fd517a844be"}


def _macros(ctx) -> dict:
    return dict(getattr(ctx, "macros_by_arc_id", None) or {})


def inspect_drive(mode: str, vehicle: str, od: str, soc: float, pack: dict, prepare_s: float) -> dict:
    ctx, tmpl, cfg, meta = prepared_parts(pack)
    live = getattr(ctx, "speed_policy", None) or {}
    usable = float(ctx.vehicle.usable_kwh)
    e_init = float(getattr(tmpl, "E_truck_init", 0) or 0)
    soc0 = e_init / usable if usable else soc
    trailer0 = None
    if getattr(tmpl, "E_trailer_init", None) is not None and getattr(ctx.fridge, "trailer_usable_kwh", None):
        trailer0 = float(tmpl.E_trailer_init) / float(ctx.fridge.trailer_usable_kwh)
    n_micro = n_slow = n_watch = n_watch_slow = 0
    n_below_floor = n_raised = n_1kmh = 0
    min_cmd = min_ach = None
    drive_s = drive_kwh = 0.0
    n_infeas_arcs = 0
    watch_rows = []
    for aid, macro in _macros(ctx).items():
        micros: list[dict] = []
        ok, dt_s, _soc_end, _tr, reason, energy = simulate_drive_from_soc(
            macro.micro_edges,
            macro.terrain,
            soc0=soc0,
            trailer_soc0=trailer0,
            vehicle=ctx.vehicle,
            weather=ctx.weather,
            fridge_cfg=ctx.fridge,
            gcm_kg=ctx.gcm_kg,
            refrigeration_on=bool(ctx.refrigeration_on),
            power_source=str(ctx.power_source),
            adapt_speed_to_peak_power=bool(getattr(ctx, "adapt_speed_to_peak_power", False)),
            adapt_speed_to_continuous_power=bool(getattr(ctx, "adapt_speed_to_continuous_power", False)),
            min_adapt_speed_mps=float(getattr(ctx, "min_adapt_speed_mps", 1.0 / 3.6)),
            micro_trace=micros,
            arc_id=str(aid),
        )
        if not ok:
            n_infeas_arcs += 1
        drive_s += float(dt_s or 0.0)
        drive_kwh += (
            float((energy or {}).get("E_traction_kwh") or 0.0)
            + float((energy or {}).get("E_aux_kwh") or 0.0)
            + float((energy or {}).get("E_refrig_kwh") or 0.0)
        )
        cruise_kmh = float(ctx.vehicle.cruise_mps) * 3.6
        cmd_by_i = {
            i: (float(edge.speed_mps) * 3.6 if edge.speed_mps is not None else cruise_kmh)
            for i, edge in enumerate(macro.micro_edges)
        }
        for m in micros:
            n_micro += 1
            adapted = bool(m.get("speed_adapted"))
            speed = m.get("speed_kmh")
            cmd = cmd_by_i.get(int(m.get("micro_index") or 0))
            if adapted:
                n_slow += 1
            if str(aid) in WATCH or str(m.get("arc_id")) in WATCH:
                n_watch += 1
                if adapted:
                    n_watch_slow += 1
                    watch_rows.append(
                        {
                            "mode": mode,
                            "vehicle_key": vehicle,
                            "od_id": od,
                            "arc_id": str(aid),
                            "micro_index": m.get("micro_index"),
                            "commanded_kmh": cmd,
                            "achieved_kmh": speed,
                            "speed_adapted": adapted,
                            "P_wheel_kw": m.get("P_wheel_kw"),
                        }
                    )
            if speed is not None:
                speed_f = float(speed)
                min_ach = speed_f if min_ach is None else min(min_ach, speed_f)
                if speed_f + 1e-6 < 40.0 and adapted:
                    n_below_floor += 1
                if speed_f <= 1.5:
                    n_1kmh += 1
            if cmd is not None:
                min_cmd = cmd if min_cmd is None else min(min_cmd, cmd)
                if speed is not None and float(speed) > float(cmd) + 1e-6:
                    n_raised += 1
        _ = reason
    return {
        "mode": mode,
        "vehicle_key": vehicle,
        "od_id": od,
        "soc_frac": soc,
        "prepare_s": prepare_s,
        "speed_patch_boolean": mode != "prescribed",
        "adapt_peak": bool(getattr(ctx, "adapt_speed_to_peak_power", False)),
        "adapt_continuous": bool(getattr(ctx, "adapt_speed_to_continuous_power", False)),
        "min_adapt_kmh": float(getattr(ctx, "min_adapt_speed_mps", float("nan"))) * 3.6,
        "speed_policy_digest": speed_policy_digest(live),
        "n_macros": len(_macros(ctx)),
        "n_micro": n_micro,
        "n_slowed_segments": n_slow,
        "n_watch_micro": n_watch,
        "n_watch_slowed": n_watch_slow,
        "n_infeasible_macros": n_infeas_arcs,
        "min_commanded_kmh": min_cmd,
        "min_achieved_kmh": min_ach,
        "n_floor_raised_already_slower_command": n_raised,
        "n_adapted_below_40": n_below_floor,
        "n_near_1kmh": n_1kmh,
        "macro_drive_time_s": drive_s,
        "macro_drive_energy_kwh": drive_kwh,
        "drive_sum_scope": "all prepared macros, not one itinerary",
        "mission_id": meta.get("mission_id"),
        "drive_table_fingerprint": meta.get("drive_table_fingerprint") or meta.get("preparation_fingerprint_sha256"),
        "watch_rows": watch_rows,
    }


def confirm_solve_replay(mode: str, vehicle: str, od: str, soc: float, infra: str, pack: dict, index: dict) -> dict:
    installed = installed_ids_for_infra(infra)
    key = f"{vehicle}|{od}|{soc}|{infra}"
    evid = (index.get(key) or {}).get("evidence_path")
    replayed = None
    if mode == "peak" and evid:
        try:
            replayed = replay_actions(
                pack,
                installed,
                load_solver_actions(ROOT / evid),
                refrigeration_on=True,
                name=f"speed|{mode}|{key}",
            )
        except Exception as exc:  # noqa: BLE001
            replayed = {"replay_ok": False, "first_violation": str(exc)}
    solved = None
    if not (replayed and replayed.get("replay_ok")):
        solved = solve_installed(pack, installed, refrigeration_on=True)
        if solved.get("disposition") == "F" and solved.get("solver_action_trace_json"):
            raw = solved["solver_action_trace_json"]
            actions = json.loads(raw) if isinstance(raw, str) else raw
            replayed = replay_actions(pack, installed, actions, refrigeration_on=True, name=f"speedsol|{mode}|{key}")
    return {
        "physical_key": key,
        "infra_tag": infra,
        "peak_witness_replay_ok": None if replayed is None else bool(replayed.get("replay_ok")),
        "replay_min_soc": None if not replayed else replayed.get("min_soc"),
        "replay_elapsed_min": None if not replayed else replayed.get("elapsed_min"),
        "replay_charge_min": None if not replayed else replayed.get("charge_min_phys"),
        "replay_first_violation": None if not replayed else replayed.get("first_violation"),
        "solve_disposition": None if solved is None else solved.get("disposition"),
        "solve_reason": None if solved is None else solved.get("reason"),
        "n_expansions": None if solved is None else solved.get("n_expansions"),
        "policy_reached_solve": solved is not None or (replayed and replayed.get("replay_ok")),
        "policy_reached_replay": bool(replayed and replayed.get("replay_ok")),
    }


def main() -> int:
    out = ART / "phase1" / "speed_modes"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    index = {}
    idx_path = ART / "phase2" / "panel_index.csv"
    if idx_path.is_file():
        from astra_review.eval_ops import read_csv

        index = {r["physical_key"]: r for r in read_csv(idx_path)}
    rows = []
    watch_rows = []
    confirm_rows = []
    cache_rows = []
    for vehicle, od, soc, infra in CASES:
        for mode in MODES:
            cell = f"{mode}|{vehicle}|{od}|{soc}"
            path = ckpt / f"{cell.replace('|', '_')}.json"
            cached = load_ckpt(path)
            if cached:
                rows.append({k: v for k, v in cached.items() if k != "watch_rows"})
                watch_rows.extend(cached.get("watch_rows") or [])
                if cached.get("confirm"):
                    confirm_rows.append(cached["confirm"])
                print("cached", cell, flush=True)
                continue
            t0 = time.perf_counter()
            pack = prepare_speed_mode(
                mode,
                vehicle_key=vehicle,
                od_id=od,
                payload=5300.0,
                soc=soc,
                q=2,
                time_step_min=2,
                refrigeration_on=True,
                weather_id="cool",
                soc_min=0.10,
            )
            rec = inspect_drive(mode, vehicle, od, soc, pack, time.perf_counter() - t0)
            rec["confirm"] = confirm_solve_replay(mode, vehicle, od, soc, infra, pack, index)
            rec["confirm"]["mode"] = mode
            rec["confirm"]["vehicle_key"] = vehicle
            rec["confirm"]["od_id"] = od
            save_ckpt(path, {k: v for k, v in rec.items() if k != "watch_rows"} | {"watch_rows": rec.get("watch_rows") or []})
            rows.append({k: v for k, v in rec.items() if k != "watch_rows"})
            watch_rows.extend(rec.get("watch_rows") or [])
            confirm_rows.append(rec["confirm"])
            print(mode, vehicle, od, rec["adapt_peak"], rec["adapt_continuous"], rec["n_slowed_segments"], flush=True)
        t0 = time.perf_counter()
        first = prepare_speed_mode("peak", vehicle_key=vehicle, od_id=od, payload=5300.0, soc=soc)
        cold_s = time.perf_counter() - t0
        t1 = time.perf_counter()
        second = prepare_speed_mode("peak", vehicle_key=vehicle, od_id=od, payload=5300.0, soc=soc)
        warm_s = time.perf_counter() - t1
        d1 = speed_policy_digest(prepared_parts(first)[0].speed_policy)
        d2 = speed_policy_digest(prepared_parts(second)[0].speed_policy)
        cache_rows.append(
            {
                "vehicle_key": vehicle,
                "od_id": od,
                "order": "forward_then_repeat",
                "first_digest": d1,
                "second_digest": d2,
                "first_s": cold_s,
                "second_s": warm_s,
                "digests_equal": d1 == d2,
            }
        )
    rev = list(reversed(CASES[:4]))
    rev_digests = []
    for vehicle, od, soc, _infra in rev:
        pack = prepare_speed_mode("peak", vehicle_key=vehicle, od_id=od, payload=5300.0, soc=soc)
        rev_digests.append(
            {
                "vehicle_key": vehicle,
                "od_id": od,
                "digest": speed_policy_digest(prepared_parts(pack)[0].speed_policy),
            }
        )
    write_csv(out / "speed_mode_comparison.csv", rows)
    write_csv(out / "speed_mode_watch_arcs.csv", watch_rows)
    write_csv(out / "speed_mode_solve_replay.csv", confirm_rows)
    write_csv(out / "speed_cache_order.csv", cache_rows)
    # Spec table: boolean setting plus observed slowed segments.
    write_csv(
        out / "speed_policy_audit.csv",
        [
            {
                "mode": r["mode"],
                "vehicle_key": r["vehicle_key"],
                "od_id": r["od_id"],
                "speed_patch_boolean": r["speed_patch_boolean"],
                "adapt_peak": r["adapt_peak"],
                "adapt_continuous": r["adapt_continuous"],
                "n_slowed_segments": r["n_slowed_segments"],
                "n_watch_slowed": r["n_watch_slowed"],
                "min_adapt_kmh": r["min_adapt_kmh"],
            }
            for r in rows
        ],
    )
    summary = {
        "n_rows": len(rows),
        "modes": list(MODES),
        "n_floor_raised": sum(int(r["n_floor_raised_already_slower_command"]) for r in rows),
        "n_near_1kmh": sum(int(r["n_near_1kmh"]) for r in rows),
        "all_cache_digests_equal": all(r["digests_equal"] for r in cache_rows),
        "n_solve_replay_ok": sum(1 for r in confirm_rows if r.get("policy_reached_replay")),
        "reversed_order": rev_digests,
        "no_1kmh_fallback": all(int(r["n_near_1kmh"]) == 0 for r in rows),
        "floor_kmh": 40.0,
    }
    (out / "speed_mode_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
