#!/usr/bin/env python3
"""P2.4 — replacement refrigeration family (≤12) after thermal freeze.

2 eActros near-boundary + 1 Volvo boundary × (off / nominal tx / enhanced).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"

CASES = [
    ("eactros_600", "casa_agadir", 5300.0, 0.5, {"y_benguerir_ca"}),
    ("eactros_600", "casa_marrakech", 5300.0, 0.5, {"y_benguerir_ca"}),
    ("volvo_475", "casa_agadir", 5300.0, 0.8, {"y_benguerir_ca"}),
]

# off / nominal on / warm weather on (adverse ambient) — max 9
TREATMENTS = [
    ("off", False, "cool"),
    ("nominal_tx_on", True, "cool"),
    ("warm_adverse_on", True, "warm"),
]



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "refrigeration_replacement_family.csv"
    rows = []
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {
            (r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["thermal_tag"])
            for _, r in old.iterrows()
        }
    for vk, od, payload, soc, invest in CASES:
        for tag, on, weather in TREATMENTS:
            key = (vk, od, soc, tag)
            if key in done:
                continue
            print(f"[P2.4 refrig] {vk} {od} {tag} weather={weather}", flush=True)
            pack = prepare_mission(
                vehicle_key=vk,
                od_id=od,
                payload=payload,
                soc=soc,
                refrigeration_on=on,
                weather_id=weather,
            )
            row = evaluate_prepared(
                pack,
                installed=invest,
                max_seconds=300.0,
                max_expansions=1_000_000,
                include_energy_only=False,
            )
            row.pop("action_trace_json", None)
            row["thermal_tag"] = tag
            row["weather_scenario"] = weather
            row["refrigeration_on"] = on
            row["family"] = "refrigeration_replacement_p24_ts2"
            row["note"] = "Off is counterfactual; not valid refrigerated transport"
            print(
                f"  -> {row.get('status')} E_refrig={row.get('E_refrig_kwh')} served={row.get('operationally_served')}",
                flush=True,
            )
            rows.append(row)
            done.add(key)
            pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    df = pd.DataFrame(rows)
    _guarded_to_csv(df, TAB / "R-T35_refrigeration_replacement_family.csv", index=False, lineterminator="\n")
    print("Wrote", len(df), "rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
