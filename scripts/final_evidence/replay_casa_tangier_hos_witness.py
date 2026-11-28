#!/usr/bin/env python3
"""P0.2 — Casa–Tangier frozen-itinerary HOS witness (WAIT removed).

Does not claim discrete optimality for the stripped schedule; reports a physical
witness under the modeled policy when the frozen DRIVE+CHARGE sequence validates.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.optimization.hos_adjustment import DUTY_NOT_EVALUATED  # noqa: E402
from morocco_etruck.optimization.label_setting import solve_mrls  # noqa: E402
from morocco_etruck.optimization.multiroute_adapter import (  # noqa: E402
    clone_physics_instance_for_subset,
)
from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute  # noqa: E402
from morocco_etruck.optimization.operational_schedule import (  # noqa: E402
    validate_schedule_from_replay_trace,
)
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402
from morocco_etruck.optimization.resource_transitions import (  # noqa: E402
    hos_step_limits_from_minutes,
)
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
import run_stage_c_hos_national as stage_c  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/closure_2026_11_28/casa_tangier_hos_witness"
TAB = ROOT / "results/final_evidence/tables/results"


def _installed_for_infra(label: str) -> set[str]:
    if label == "I2":
        return {"y_benguerir_ca", "y_larache_rt"}
    if label == "I3":
        return {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"}
    raise ValueError(label)


def _solve_discrete(prep_pack, installed: set[str]):
    context = prep_pack["context"]
    masks = prep_pack["masks"]
    cfg = prep_pack["cfg"]
    meta = prep_pack["meta"]
    mid = meta["mission_id"]
    key_of = {s.id: s.station_key for s in cfg.sites}
    present = {key_of[i] for i in installed if i in key_of} & set(
        context["prepared"][mid].template.stations
    )
    inst = clone_physics_instance_for_subset(
        context["prepared"][mid].template,
        active_stations=present,
        allowed_arc_ids=frozenset(masks[mid]["all"]),
        name=f"witness|{mid}",
    )
    inst.hos_in_search = True
    inst.apply_charge_taper = bool(meta["apply_taper"])
    _, min_b, _ = hos_step_limits_from_minutes(int(meta["time_step_min"]))
    if int(getattr(inst, "wait_max_steps", 0) or 0) < min_b:
        inst.wait_max_steps = int(min_b)
    if getattr(inst, "hos_rest_nodes", None) is None:
        inst.hos_rest_nodes = frozenset(inst.stations.keys()) | frozenset(inst.active_stations)
    res = solve_mrls(
        inst,
        max_seconds=stage_c.UNIFORM_MAX_SECONDS,
        max_expansions=stage_c.ABLATION_MAX_EXPANSIONS,
    )
    return inst, res, context["prepared"][mid]


def _strip_wait(actions: list[dict]) -> list[dict]:
    return [a for a in actions if str(a.get("type") or "").upper() != "WAIT"]


def _replay_actions(inst, prep, actions: list[dict], objective) -> dict:
    disc = replay_solution(inst, actions, expected_cost=objective)
    crep, ex = continuous_replay_multiroute(
        prep.ctx,
        inst,
        actions,
        discrete_cost=objective,
        discrete_t=None,
        discrete_E_truck=None,
        emit_trace=True,
    )
    sched = validate_schedule_from_replay_trace(
        ex.action_trace if ex is not None else [],
    )
    wait_min = sum(
        float(a.get("dt_s") or 0) / 60.0
        for a in (ex.action_trace or [])
        if (a.get("action_type") or a.get("type")) == "WAIT"
    ) if ex else None
    charge_min = sum(
        float(a.get("dt_s") or 0) / 60.0
        for a in (ex.action_trace or [])
        if (a.get("action_type") or a.get("type")) == "CHARGE"
    ) if ex else None
    drive_min = float(ex.drive_duration_s or 0) / 60.0 if ex else None
    return {
        "discrete_replay_ok": bool(disc.ok),
        "discrete_replay_reason": getattr(disc, "reason", None),
        "physical_replay_ok": bool(crep.ok),
        "physical_replay_reason": getattr(crep, "reason", None),
        "schedule_ok": bool(getattr(sched, "ok", False)),
        "schedule_reason": getattr(sched, "violation", None),
        "min_soc": getattr(crep, "min_soc", None),
        "drive_min_phys": drive_min,
        "charge_min_phys": charge_min,
        "wait_min_phys": wait_min,
        "n_actions": len(actions),
        "n_wait_removed": None,
        "action_types": ",".join(str(a.get("type")) for a in actions),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    # Historical ts=5 solve → strip WAIT witness (physical minutes for break audit)
    for infra in ("I2", "I3"):
        installed = _installed_for_infra(infra)
        print(f"[witness] solve ts=5 {infra} for frozen actions", flush=True)
        pack5 = prepare_mission(
            vehicle_key="eactros_600",
            od_id="casa_tangier",
            payload=5300.0,
            soc=0.8,
            q=2,
            time_step_min=5,
            apply_taper=True,
            speed_patch=True,
        )
        inst5, res5, prep5 = _solve_discrete(pack5, installed)
        base = {
            "od_id": "casa_tangier",
            "vehicle_key": "eactros_600",
            "soc_frac": 0.8,
            "infra_label": infra,
            "installed": ",".join(sorted(installed)),
            "protocol_fp": pack5["meta"]["protocol_fp"],
            "hos_rounding": "floor_drive_ceil_break",
        }
        row_solve = {
            **base,
            "experiment": "search_ts5_with_corrected_hos",
            "time_step_min": 5,
            "status": res5.status.value,
            "objective": res5.objective,
            "n_actions_raw": len(res5.actions or []),
        }
        if res5.status.value == "OPTIMAL" and res5.actions:
            n_wait = sum(1 for a in res5.actions if a.get("type") == "WAIT")
            stripped = _strip_wait(list(res5.actions))
            wit = _replay_actions(inst5, prep5, stripped, res5.objective)
            wit["n_wait_removed"] = n_wait
            # Physical schedule audit uses 45 wall-clock minutes (not discrete ceil).
            row_solve.update(
                {
                    "experiment": "frozen_strip_wait_replay_from_ts5",
                    **wit,
                    "witness_physically_valid": bool(
                        wit["physical_replay_ok"] and wit["schedule_ok"] and wit["discrete_replay_ok"]
                    ),
                    "note": (
                        "WAIT removed; CHARGE retained. Physical schedule uses 45-min "
                        "wall-clock break rule. Not a discrete-search optimum."
                    ),
                }
            )
            # Also report original with WAIT
            orig = _replay_actions(inst5, prep5, list(res5.actions), res5.objective)
            rows.append(
                {
                    **base,
                    "experiment": "frozen_with_wait_replay_ts5",
                    "time_step_min": 5,
                    "status": res5.status.value,
                    "objective": res5.objective,
                    **orig,
                    "n_wait_removed": 0,
                    "witness_physically_valid": bool(
                        orig["physical_replay_ok"] and orig["schedule_ok"]
                    ),
                }
            )
        rows.append(row_solve)

        # Corrected-policy search at ts=2 and ts=1
        for ts in (2, 1):
            print(f"[witness] search ts={ts} {infra}", flush=True)
            pack = prepare_mission(
                vehicle_key="eactros_600",
                od_id="casa_tangier",
                payload=5300.0,
                soc=0.8,
                q=2,
                time_step_min=ts,
                apply_taper=True,
                speed_patch=True,
            )
            row = evaluate_prepared(pack, installed=installed)
            rows.append(
                {
                    **base,
                    "experiment": f"search_corrected_hos_ts{ts}",
                    "time_step_min": ts,
                    "status": row.get("status"),
                    "objective": row.get("objective"),
                    "operationally_served": row.get("operationally_served"),
                    "drive_min_phys": row.get("drive_min_phys"),
                    "charge_min_phys": row.get("charge_min_phys"),
                    "wait_min_phys": row.get("wait_min_phys"),
                    "min_soc": row.get("min_soc"),
                    "hos_min_break_steps": pack["meta"]["hos_min_break_steps"],
                    "hos_max_continuous_steps": pack["meta"]["hos_max_continuous_steps"],
                    "note": (
                        f"Corrected ceil break steps={pack['meta']['hos_min_break_steps']} "
                        f"({pack['meta']['hos_min_break_steps']*ts} min grid)."
                    ),
                }
            )

    df = pd.DataFrame(rows)
    path = OUT / "casa_tangier_hos_witness.csv"
    df.to_csv(path, index=False, lineterminator="\n")
    df.to_csv(TAB / "R-T25_casa_tangier_hos_witness.csv", index=False, lineterminator="\n")

    # Interpretation notes
    strip = df[df.experiment == "frozen_strip_wait_replay_from_ts5"]
    notes = [
        "# P0.2 — Casablanca–Tangier HOS waiting interpretation",
        "",
        "## Corrected HOS discrete policy",
        "- Continuous/daily driving steps: `floor(minutes / ts)`.",
        "- Qualifying break steps: `ceil(45 / ts)` (ts=2 → 23 steps = 46 min).",
        "- Historical ts=2 WAIT of 34 min (17×2) under `round` was **not** a 45-min",
        "  qualifying break; prior notes that waiting was 'mostly physically required'",
        "  are **withdrawn** for that discrete claim.",
        "",
        "## Frozen itinerary witness (WAIT removed)",
        "",
    ]
    if len(strip):
        for _, r in strip.iterrows():
            notes.append(
                f"- {r['infra_label']}: physical_replay_ok={r.get('physical_replay_ok')} "
                f"schedule_ok={r.get('schedule_ok')} discrete_ok={r.get('discrete_replay_ok')} "
                f"wait_after_strip={r.get('wait_min_phys')} charge={r.get('charge_min_phys')} "
                f"drive={r.get('drive_min_phys')} min_soc={r.get('min_soc')} "
                f"witness_valid={r.get('witness_physically_valid')}"
            )
        if bool(strip["witness_physically_valid"].fillna(False).any()):
            notes += [
                "",
                "**Finding:** At least one WAIT-stripped frozen itinerary validates as a",
                "physical schedule witness (drive ≈266 min < 270; CHARGE may contribute to",
                "the 45-min wall-clock break). This is **not** a coarse-grid search optimum",
                "and does **not** prove legally mandatory waiting.",
            ]
        else:
            notes += [
                "",
                "**Finding:** WAIT-stripped replay failed schedule and/or energy checks;",
                "see mechanism fields above. Do not assert mandatory waiting from search alone.",
            ]
    notes += [
        "",
        "## Search under corrected rounding",
        "See `casa_tangier_hos_witness.csv` rows `search_corrected_hos_ts2/ts1`.",
        "Retain LIMIT_REACHED as unresolved, not model-infeasible.",
        "",
        "## Duty window note",
        "Single-duty missions assume departure immediately after daily rest.",
        "Under a 12 h daily-rest framing, available duty is not the 20 h search horizon.",
        "This study does not implement full multi-day HOS certification.",
        "",
    ]
    (OUT / "P0_2_casa_tangier_waiting_notes.md").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print("Wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
