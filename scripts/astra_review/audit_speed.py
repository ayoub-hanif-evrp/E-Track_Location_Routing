#!/usr/bin/env python3
"""Instrument live speed-policy identity and microsegment adaptation."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
import sys
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ROOT = ensure_paths()

from protocol_prepare import prepare_mission  # noqa: E402
from morocco_etruck.optimization.drive_table_cache import speed_policy_digest  # noqa: E402
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402
from astra_review.paths import ART, FE  # noqa: E402
from astra_review.session import (  # noqa: E402
    load_physical_actions,
    load_solver_actions,
    prepared_parts,
    schema_pair_ok,
)

WATCH_ARCS = {"4cdd8ccfa29a6839", "de460fd517a844be"}


def _unlock_u2() -> dict:
    import pandas as pd

    pairs = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
    u = pd.read_csv(pairs)
    row = u[u["pair_id"].astype(str) == "U2"].iloc[0]
    path = ROOT / str(row["b3_trace_path"])
    return {
        "row": row.to_dict(),
        "path": path,
        "solver": load_solver_actions(path),
        "physical": load_physical_actions(path),
    }


def audit_one(vehicle_key: str, od_id: str, soc: float) -> dict:
    pack = prepare_mission(
        vehicle_key=vehicle_key,
        od_id=od_id,
        payload=5300.0,
        soc=soc,
        q=2,
        time_step_min=2,
        speed_patch=True,
        refrigeration_on=True,
        weather_id="cool",
        soc_min=0.10,
    )
    ctx, tmpl, cfg, meta = prepared_parts(pack)
    live_sp = getattr(ctx, "speed_policy", None)
    # Stage-C returns the *placement* config, which has no speed_policy field.
    cfg_sp = getattr(cfg, "speed_policy", None)
    if cfg_sp is None and isinstance(cfg, dict):
        cfg_sp = cfg.get("speed_policy")
    legacy_null_lookup = getattr(getattr(ctx, "cfg", None), "speed_policy", None)
    rec = {
        "vehicle_key": vehicle_key,
        "od_id": od_id,
        "soc": soc,
        "mission_id": meta.get("mission_id"),
        "ctx_has_cfg": hasattr(ctx, "cfg"),
        "legacy_digest_lookup_is_null": legacy_null_lookup is None,
        "cfg_type": type(cfg).__name__,
        "cfg_speed_policy": cfg_sp,
        "live_speed_policy": live_sp,
        "digest_legacy_null_lookup": speed_policy_digest(legacy_null_lookup),
        "digest_from_cfg": speed_policy_digest(cfg_sp),
        "digest_from_live_policy": speed_policy_digest(live_sp),
        "expected_peak_adapt": True,
        "expected_min_adapt_kmh": 40.0,
        "adapt_peak": bool(getattr(ctx, "adapt_speed_to_peak_power", False)),
        "adapt_continuous": bool(getattr(ctx, "adapt_speed_to_continuous_power", False)),
        "min_adapt_speed_mps": float(getattr(ctx, "min_adapt_speed_mps", float("nan"))),
        "min_adapt_kmh": float(getattr(ctx, "min_adapt_speed_mps", float("nan"))) * 3.6,
        "pack": pack,
        "ctx": ctx,
        "tmpl": tmpl,
    }
    if live_sp is None:
        rec["identity_error"] = "missing_live_speed_policy"
    elif bool(live_sp.get("adapt_speed_to_peak_power")) != rec["adapt_peak"]:
        rec["identity_error"] = "contradictory_peak_flag"
    elif rec["adapt_peak"] is not True or rec["adapt_continuous"] is not False:
        rec["identity_error"] = "unexpected_adaptation_flags"
    elif abs(rec["min_adapt_kmh"] - 40.0) > 1e-6:
        rec["identity_error"] = "unexpected_adapt_floor"
    else:
        rec["identity_error"] = None
    return rec


def micro_from_replay(ctx, inst, actions: list[dict]) -> tuple[list[dict], dict]:
    crep, extras = continuous_replay_multiroute(ctx, inst, actions, emit_trace=True)
    micros = list(getattr(extras, "micro_trace", []) or [])
    return micros, {
        "ok": bool(crep.ok),
        "reason": crep.reason,
        "trace_complete": bool(getattr(extras, "trace_complete", False)),
        "min_soc": getattr(extras, "min_soc", None),
        "arrival_soc": getattr(extras, "arrival_soc", None),
        "E_refrig_drive_kwh": getattr(extras, "E_refrig_drive_kwh", None),
        "E_refrig_stationary_kwh": getattr(extras, "E_refrig_stationary_kwh", None),
        "E_refrig_total_kwh": (
            None
            if getattr(extras, "E_refrig_drive_kwh", None) is None
            else float(extras.E_refrig_drive_kwh) + float(extras.E_refrig_stationary_kwh)
        ),
        "n_micro": len(micros),
        "n_actions": len(getattr(extras, "action_trace", []) or []),
    }


def main() -> int:
    out = ART / "phase1"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    summaries = []
    for vehicle in ("eactros_600", "volvo_475"):
        for od in ("casa_agadir", "agadir_casa"):
            rec = audit_one(vehicle, od, 0.8)
            pack = rec.pop("pack")
            ctx = rec.pop("ctx")
            tmpl = rec.pop("tmpl")
            summaries.append(rec)
            if vehicle == "eactros_600" and od == "casa_agadir":
                u2 = _unlock_u2()
                schema = schema_pair_ok(u2["solver"], u2["physical"])
                # Operational clone for authorization: I1 includes benguerir_ca
                from morocco_etruck.optimization.multiroute_adapter import (
                    clone_physics_instance_for_subset,
                )
                from morocco_etruck.optimization.multiroute_placement_evaluation import (
                    active_keys_for_installed,
                )

                installed = {"y_benguerir_ca"}
                permitted = set(active_keys_for_installed(list(pack["cfg"].sites), installed, tmpl))
                inst = clone_physics_instance_for_subset(
                    tmpl, active_stations=permitted, name="u2_pilot"
                )
                inst.hos_in_search = True
                inst.apply_charge_taper = True
                drep = replay_solution(inst, u2["solver"])
                micros, replay = micro_from_replay(ctx, inst, u2["solver"])
                (out / "u2_replay_flags.json").write_text(
                    json.dumps(
                        {
                            "schema": schema,
                            "discrete_ok": bool(drep.ok),
                            "discrete_reason": getattr(drep, "reason", None),
                            "continuous": replay,
                            "permitted": sorted(permitted),
                        },
                        indent=2,
                        default=str,
                    ),
                    encoding="utf-8",
                )
                slowed = 0
                for m in micros:
                    if m.get("speed_adapted"):
                        slowed += 1
                    rows.append(
                        {
                            "vehicle_key": vehicle,
                            "od_id": od,
                            "arc_id": m.get("arc_id"),
                            "micro_index": m.get("micro_index"),
                            "length_m": m.get("length_m"),
                            "dz_m": m.get("dz_m"),
                            "speed_kmh": m.get("speed_kmh"),
                            "speed_adapted": m.get("speed_adapted"),
                            "P_wheel_kw": m.get("P_wheel_kw"),
                            "watch_arc": m.get("arc_id") in WATCH_ARCS,
                        }
                    )
                rec_slow = {
                    "vehicle_key": vehicle,
                    "od_id": od,
                    "n_micro": len(micros),
                    "n_slowed": slowed,
                    "n_watch_micro": sum(1 for r in rows if r["watch_arc"]),
                    "n_watch_slowed": sum(
                        1 for r in rows if r["watch_arc"] and r["speed_adapted"]
                    ),
                    "speed_patch_boolean": True,
                    "adapt_peak_observed": rec["adapt_peak"],
                    "replay_ok": replay["ok"],
                    "min_soc": replay["min_soc"],
                }
                (out / "u2_speed_summary.json").write_text(
                    json.dumps(rec_slow, indent=2), encoding="utf-8"
                )

    (out / "speed_policy_identity.json").write_text(
        json.dumps(summaries, indent=2, default=str), encoding="utf-8"
    )
    if rows:
        with (out / "speed_policy_audit.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(
        json.dumps(
            {
                "n_identity": len(summaries),
                "n_micro_rows": len(rows),
                "first": {k: summaries[0][k] for k in summaries[0] if k != "cfg_speed_policy"},
            },
            indent=2,
            default=str,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
