#!/usr/bin/env python3
"""P0.3 — reconcile LIMIT vs OPTIMAL witnesses; escalate central unresolved cases."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"
FE = ROOT / "results/final_evidence"

# Escalation ladder (seconds, expansions)
LADDER = [(120.0, 500_000), (600.0, 2_000_000), (1200.0, 5_000_000)]

# Central unresolved / contradictory keys from referee prompt
CENTRAL = [
    # (od, vehicle, payload, soc, infra_set, reason)
    ("casa_agadir", "eactros_600", 10000.0, 0.5, {"y_benguerir_ca"}, "soc_bracket_50_optimal_anchor"),
    ("casa_agadir", "eactros_600", 10000.0, 0.6, {"y_benguerir_ca"}, "soc_bracket_60_was_LIMIT"),
    ("casa_agadir", "eactros_600", 10000.0, 0.7, {"y_benguerir_ca"}, "soc_bracket_70_was_LIMIT"),
    ("casa_agadir", "eactros_600", 10000.0, 0.8, {"y_benguerir_ca"}, "soc_bracket_80_was_LIMIT"),
    ("casa_tangier", "eactros_600", 10000.0, 0.8, {"y_benguerir_ca", "y_larache_rt"}, "family_status_conflict"),
]



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def inventory_limits() -> pd.DataFrame:
    rows = []
    for name, rel in [
        ("payload_envelope", FE / "experiments/closure_2026_11_28/payload_envelope_missions.csv"),
        ("soc_brackets", FE / "experiments/closure_2026_11_28/soc_bracket_missions.csv"),
        ("heavier_payload", FE / "experiments/closure_2026_11_28/heavier_payload_authoritative_ts2.csv"),
    ]:
        if not rel.exists():
            continue
        df = pd.read_csv(rel)
        df["source_family"] = name
        rows.append(df)
    if not rows:
        return pd.DataFrame()
    allp = pd.concat(rows, ignore_index=True, sort=False)
    lim = allp[allp["status"].astype(str) == "LIMIT_REACHED"].copy()
    lim.to_csv(OUT / "P0_3_limit_inventory.csv", index=False, lineterminator="\n")
    return lim


def escalate_central() -> Path:
    path = OUT / "limit_witness_escalation.csv"
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        done = {
            (r.od_id, r.vehicle_key, float(r.payload_kg), float(r.soc_frac), str(r.installed))
            for _, r in old.iterrows()
        }
        rows = old.to_dict(orient="records")
    else:
        rows = []
    for od, vk, payload, soc, installed, reason in CENTRAL:
        key = (od, vk, payload, soc, ",".join(sorted(installed)))
        if key in done:
            continue
        print(f"[P0.3] escalate {vk} {od} p={payload} soc={soc} ({reason})", flush=True)
        pack = prepare_mission(vehicle_key=vk, od_id=od, payload=payload, soc=soc)
        final = None
        for sec, exp in LADDER:
            row = evaluate_prepared(
                pack,
                installed=set(installed),
                max_seconds=sec,
                max_expansions=exp,
                include_energy_only=False,
            )
            print(
                f"  budget={sec}s/{exp} -> {row.get('status')} "
                f"served={row.get('operationally_served')}",
                flush=True,
            )
            row["escalation_seconds"] = sec
            row["escalation_expansions"] = exp
            row["central_reason"] = reason
            row["solver_status"] = row.get("status")
            row["witness_status"] = (
                "discrete_verified"
                if bool(row.get("operationally_served"))
                else (
                    "unresolved_limit"
                    if str(row.get("status")) == "LIMIT_REACHED"
                    else "discrete_infeasible_or_other"
                )
            )
            final = row
            if str(row.get("status")) != "LIMIT_REACHED":
                break
        assert final is not None
        # Do not strip traces for central cases — store separately
        trace = final.pop("action_trace_json", None)
        if trace:
            tdir = OUT / "traces"
            tdir.mkdir(parents=True, exist_ok=True)
            tid = f"p03_{od}_{vk}_p{int(payload)}_s{int(soc*100)}"
            (tdir / f"{tid}.json").write_text(
                json.dumps(json.loads(trace) if isinstance(trace, str) else trace),
                encoding="utf-8",
                newline="\n",
            )
            final["trace_file"] = f"traces/{tid}.json"
        final["family"] = "limit_witness_escalation"
        final["authoritative"] = True
        rows.append(final)
        done.add(key)
        pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    _guarded_to_csv(
        pd.DataFrame(rows),
        TAB / "R-T29_limit_witness_escalation.csv", index=False, lineterminator="\n"
    )
    return path


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lim = inventory_limits()
    print(f"LIMIT inventory n={len(lim)}")
    escalate_central()
    notes = OUT / "P0_3_limit_witness_notes.md"
    notes.write_text(
        """# P0.3 — Honest solver status and witnesses

- `LIMIT_REACHED` is **not** `INFEASIBLE`.
- `energy_status=SKIPPED` means energy-only solve not evaluated.
- Physical-only witnesses ≠ discrete feasible; discrete verified ≠ optimality proof.
- Escalation ladder for central keys only: 120s/500k → 600s/2M → 1200s/5M.
- Peripheral LIMIT rows retained unresolved.
""",
        encoding="utf-8",
        newline="\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
