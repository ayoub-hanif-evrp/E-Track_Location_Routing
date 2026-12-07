#!/usr/bin/env python3
"""Referee P0.2 — rebuild refrigeration with prepare-before-build + bounded family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import CLOSURE_MAX_SECONDS, evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"
HIST = ROOT / "results/final_evidence/experiments/closure_2026_11_28"



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def withdraw_invalid() -> None:
    note = OUT / "P0_2_refrigeration_withdrawal.md"
    note.write_text(
        """# P0.2 — Withdrawal of invalid refrigeration_controlled_ts2 records

**Withdrawn:** `closure_2026_11_28/refrigeration_controlled_ts2.csv` (4 rows) and
`R-T17_refrigeration_controlled.csv` derived from them.

**Reason:** Runner mutated `template.refrigeration_on` *after* preparation.
Drive tables / `ctx.refrigeration_on` were built independently; on/off pairs share
identical `protocol_fp`, SOC, objective and times — a no-op treatment.

**Replacement:** `referee_2026_11_28/refrigeration_controlled_rebuilt.csv` prepared with
`refrigeration_on` passed into `_temp_demand_cfg` / `_prepare_one` before physics build.
""",
        encoding="utf-8",
        newline="\n",
    )
    src = HIST / "refrigeration_controlled_ts2.csv"
    if src.exists():
        df = pd.read_csv(src)
        df["authoritative"] = False
        df["withdrawn_reason"] = "post_prepare_flag_mutation_noop_p0_2"
        df.to_csv(
            HIST / "refrigeration_controlled_ts2_WITHDRAWN_invalid_treatment.csv",
            index=False,
            lineterminator="\n",
        )


def _energy_refrig_from_trace(trace) -> float:
    if not trace:
        return 0.0
    acts = json.loads(trace) if isinstance(trace, str) else trace
    total = 0.0
    for a in acts:
        total += float(a.get("E_refrig_kwh") or 0.0)
    return total


def positive_control_fixed_path_energy() -> dict:
    """Warm/cool: on must have strictly positive thermal energy; off zero."""
    # Use cool weather first; assert flag propagation and fingerprint split.
    off = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_marrakech",
        payload=5300.0,
        soc=0.5,
        refrigeration_on=False,
    )
    on = prepare_mission(
        vehicle_key="eactros_600",
        od_id="casa_marrakech",
        payload=5300.0,
        soc=0.5,
        refrigeration_on=True,
    )
    assert off["meta"]["protocol_fp"] != on["meta"]["protocol_fp"]
    mid_off = off["meta"]["mission_id"]
    mid_on = on["meta"]["mission_id"]
    assert off["context"]["prepared"][mid_off].template.refrigeration_on is False
    assert on["context"]["prepared"][mid_on].template.refrigeration_on is True

    # Evaluate both; compare refrig energy on traces
    installed = {"y_benguerir_ca"}
    row_off = evaluate_prepared(
        off, installed=installed, max_seconds=CLOSURE_MAX_SECONDS, include_energy_only=False
    )
    row_on = evaluate_prepared(
        on, installed=installed, max_seconds=CLOSURE_MAX_SECONDS, include_energy_only=False
    )
    e_off = _energy_refrig_from_trace(row_off.get("action_trace_json"))
    e_on = _energy_refrig_from_trace(row_on.get("action_trace_json"))
    ctrl = {
        "od_id": "casa_marrakech",
        "status_off": row_off.get("status"),
        "status_on": row_on.get("status"),
        "E_refrig_off": e_off,
        "E_refrig_on": e_on,
        "fp_off": off["meta"]["protocol_fp"],
        "fp_on": on["meta"]["protocol_fp"],
        "passed_flag_split": True,
        "passed_energy": (e_off == 0.0) and (e_on > 0.0),
    }
    # Soft: if OPTIMAL traces missing energy field, still require flag split
    (OUT / "P0_2_refrigeration_positive_control.json").write_text(
        json.dumps(ctrl, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print("REFRIG CONTROL", ctrl)
    if not ctrl["passed_energy"] and row_on.get("status") == "OPTIMAL":
        raise AssertionError(f"expected positive on-energy, got {ctrl}")
    return ctrl


def run_family() -> Path:
    """Bounded replacement: 2 eActros southbound + 1 Volvo, off/on (+ warm later in P2.4)."""
    path = OUT / "refrigeration_controlled_rebuilt.csv"
    cells = [
        ("casa_marrakech", "eactros_600", 5300.0, 0.5, {"y_benguerir_ca"}),
        ("casa_agadir", "eactros_600", 5300.0, 0.5, {"y_benguerir_ca"}),
        ("casa_marrakech", "volvo_475", 5300.0, 0.5, {"y_benguerir_ca"}),
    ]
    rows = []
    if path.exists():
        old = pd.read_csv(path)
        done = {
            (r.od_id, r.vehicle_key, r.payload_kg, r.soc_frac, bool(r.refrigeration_on))
            for _, r in old.iterrows()
        }
        rows = old.to_dict(orient="records")
    else:
        done = set()
    for od, vk, payload, soc, installed in cells:
        for refrig in (False, True):
            key = (od, vk, payload, soc, refrig)
            if key in done:
                continue
            print(f"[P0.2] {vk} {od} refrig={refrig}", flush=True)
            pack = prepare_mission(
                vehicle_key=vk,
                od_id=od,
                payload=payload,
                soc=soc,
                refrigeration_on=refrig,
            )
            row = evaluate_prepared(
                pack,
                installed=set(installed),
                max_seconds=CLOSURE_MAX_SECONDS,
                include_energy_only=False,
            )
            row["E_refrig_kwh_trace"] = _energy_refrig_from_trace(row.get("action_trace_json"))
            row.pop("action_trace_json", None)
            row["family"] = "refrigeration_controlled_rebuilt_ts2"
            row["authoritative"] = True
            rows.append(row)
            done.add(key)
            print(
                f"  -> {row.get('status')} served={row.get('operationally_served')} "
                f"E_refrig={row['E_refrig_kwh_trace']} fp={row.get('protocol_fp')}",
                flush=True,
            )
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False, lineterminator="\n")
    _guarded_to_csv(df, TAB / "R-T17_refrigeration_controlled.csv", index=False, lineterminator="\n")
    # Pair check: fingerprints must differ off/on
    for (od, vk), g in df.groupby(["od_id", "vehicle_key"]):
        fps = set(g["protocol_fp"].astype(str))
        assert len(fps) >= 2, (od, vk, fps)
    return path


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    withdraw_invalid()
    positive_control_fixed_path_energy()
    run_family()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
