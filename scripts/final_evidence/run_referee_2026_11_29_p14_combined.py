#!/usr/bin/env python3
"""P1.4 — Combined uncertainty (≤4 adverse + reusable nominal controls).

Near-boundary keys frozen BEFORE viewing adverse outcomes:
  1) eactros casa_agadir 50% I1
  2) eactros casa_marrakech 50% I1
  3) volvo casa_agadir 80% I1
  4) volvo marrakech_agadir 80% I0

Adverse vector (deterministic, literature-grounded ranges already in configs):
  - weather=hot (valid historical July fixture)
  - refrigeration on + respiration midpoint 7.5 ml/kg/h
  - charge_power_derate=0.85
  - reserve soc_min=0.10 (reserve-only already tested in P1.1; not re-labeled joint)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.refrigeration import respiration_heat_w  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
TAB = ROOT / "results/final_evidence/tables/results"
TRACES = OUT / "traces"

CASES = [
    ("eactros_600", "casa_agadir", 0.5, {"y_benguerir_ca"}),
    ("eactros_600", "casa_marrakech", 0.5, {"y_benguerir_ca"}),
    ("volvo_475", "casa_agadir", 0.8, {"y_benguerir_ca"}),
    ("volvo_475", "marrakech_agadir", 0.8, set()),
]
RESP = respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=5.3)



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def _save(row, stem):
    TRACES.mkdir(parents=True, exist_ok=True)
    blob = {k: row.get(k) for k in (
        "solver_action_trace_json", "action_trace_json", "status",
        "certification_status", "preparation_fingerprint_sha256", "min_soc",
    )}
    raw = json.dumps(blob, allow_nan=False, sort_keys=True).encode()
    h = hashlib.sha256(raw).hexdigest()[:12]
    p = TRACES / f"{stem}_{h}.json"
    p.write_bytes(raw + b"\n")
    return str(p.relative_to(ROOT)).replace("\\", "/")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "p14_combined_adverse.csv"
    rows = []
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {(r["vehicle_key"], r["od_id"], r["stress_tag"]) for _, r in old.iterrows()}

    for vk, od, soc, invest in CASES:
        for tag, kwargs in (
            ("nominal_cool_tx", dict(weather_id="cool", refrigeration_on=True, respiration_w=0.0, charge_power_derate=None, soc_min=0.10)),
            ("adverse_hot_tx_resp_derate085", dict(weather_id="hot", refrigeration_on=True, respiration_w=RESP, charge_power_derate=0.85, soc_min=0.10)),
        ):
            key = (vk, od, tag)
            if key in done:
                continue
            # Reuse nominal from P1 when identical — still re-evaluate for fingerprint proof
            print(f"[P1.4] {vk} {od} {tag}", flush=True)
            pack = prepare_mission(vehicle_key=vk, od_id=od, payload=5300.0, soc=soc, **kwargs)
            row = evaluate_prepared(pack, installed=invest, max_seconds=300.0, max_expansions=1_000_000)
            row["trace_path"] = _save(row, f"p14_{vk}_{od}_{tag}")
            for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
                row.pop(k, None)
            row["family"] = "p14_combined_adverse"
            row["stress_tag"] = tag
            row["adverse_factors"] = (
                "none" if tag.startswith("nominal") else "hot+respiration+charge_derate_0.85"
            )
            print(
                f"  -> {row.get('status')} cert={row.get('certification_status')} "
                f"served={row.get('operationally_served')}",
                flush=True,
            )
            rows.append(row)
            done.add(key)
            pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")

    df = pd.DataFrame(rows)
    _guarded_to_csv(df, TAB / "R-T38_combined_adverse.csv", index=False, lineterminator="\n")
    (OUT / "P1_4_combined_predeclaration.md").write_text(
        "\n".join(
            [
                "# P1.4 predeclaration (before adverse outcomes)",
                "",
                "Keys: eActros CA/CM 50% I1; Volvo CA 80% I1; Volvo MA 80% I0.",
                "Adverse: hot + respiration 7.5 ml/kg/h + charge derate 0.85; reserve held at 10%.",
                "Reserve-only effects are reported in P1.1, not called joint here.",
                f"Respiration W @5.3 t: {RESP:.2f}",
            ]
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("DONE", len(df))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
