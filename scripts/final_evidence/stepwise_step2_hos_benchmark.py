"""Step 2 (referee 2026-12-03) benchmark: independent oracle vs corrected
reference vs MRLS (dominance off/on) vs visited-key variants.

Suites (predeclared):
  * targeted fixtures from tests/unit/test_stepwise_step2_hos_reference.py
  * 100 seeded HOS-aware random instances, seeds 20261203+i (i=0..99)
  * 25 seeded HOS-off controls, seeds 20261300+i (i=0..24)

Comparisons are made only within identical action universes:
  reference solver  <-> oracle(wait_policy="full")       [full WAIT range]
  MRLS (both modes) <-> oracle(wait_policy="restricted") [documented MRLS
                                                           WAIT restriction]
Witnesses from every solver (including the oracle's) are independently
replayed through the production replay checker. The legacy/partial key
harness quantifies how often the pre-fix visited key changed outcomes.

Outputs: HOS_BENCHMARK_RECORDS.csv, HOS_BENCHMARK_SUMMARY.json and
STEP3_CARRYOVER_FIXTURES.json in the stepwise step2 directory.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.optimization.independent_oracle import solve_oracle, spec_from_instance  # noqa: E402
from morocco_etruck.optimization.label_setting import solve_mrls  # noqa: E402
from morocco_etruck.optimization.problem import ArcData, RoutingInstance, StationData  # noqa: E402
from morocco_etruck.optimization.reference_solver import solve_reference  # noqa: E402
from morocco_etruck.optimization.replay import replay_solution  # noqa: E402

OUT_DIR = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step2"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fixtures_mod = _load_module("step2_fixtures", ROOT / "tests/unit/test_stepwise_step2_hos_reference.py")
demo_mod = _load_module("step2_demo", Path(__file__).with_name("stepwise_step2_defect_demo.py"))


def gen_instance(rng: random.Random, hos: bool, idx: int) -> RoutingInstance:
    ts = rng.choice([5, 5, 30]) if hos else 5
    nodes = ["O", "A", "B", "C", "D"]
    q = 2 if idx % 5 == 4 else 1
    cap = rng.choice([24, 30]) * q
    emin = rng.choice([0, 4]) * q
    max_dt = 4 if ts == 30 else 8
    arcs = []
    for u in nodes:
        for v in nodes:
            if u != v and rng.random() < 0.4:
                arcs.append(
                    ArcData(
                        u, v,
                        dt_steps=rng.randint(1, max_dt),
                        dE_truck_kwh=rng.randint(0, 7) * q,
                        dE_trailer_kwh=0,
                        road_cost=rng.randint(0, 6),
                    )
                )
    stations: dict[str, StationData] = {}
    active: set[str] = set()
    if rng.random() < 0.75:
        s = rng.choice(["A", "B", "C"])
        stations[s] = StationData(
            s,
            power_kw=rng.choice([24.0, 60.0, 120.0]),
            eta=rng.choice([1.0, 0.9]),
            price_cents_per_grid_kwh=rng.choice([0, 1, 3]),
        )
        active = {s}
    rest_nodes = None
    if hos and rng.random() < 0.8:
        rest_nodes = frozenset(rng.sample(nodes, rng.randint(2, 4)))
    return RoutingInstance(
        name=f"rand_{'hos' if hos else 'nohos'}_{idx:03d}",
        nodes=nodes,
        arcs=arcs,
        origin="O",
        destination="D",
        deadline_steps=64 if ts == 5 else 36,
        E_truck_cap=cap,
        E_truck_min=emin,
        E_truck_init=cap,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations=stations,
        active_stations=active,
        power_source="A",
        refrigeration_on=False,
        aux_kwh_per_step=1 if rng.random() < 0.25 else 0,
        wait_max_steps=9 if ts == 5 else 4,
        time_step_min=ts,
        energy_quantum_kwh=q,
        hos_in_search=hos,
        hos_rest_nodes=rest_nodes,
        apply_charge_taper=False,
    )


def outcome(res) -> tuple[str, int | None, int | None]:
    return (
        res.status.value,
        res.objective,
        res.final_label.t if res.final_label is not None else None,
    )


def replay_ok(inst: RoutingInstance, actions, objective) -> str:
    if objective is None:
        return "n/a"
    rep = replay_solution(inst, actions, expected_cost=objective)
    return "ok" if rep.ok else f"FAIL:{rep.reason}"


def run_case(case_id: str, family: str, seed: int | None, inst: RoutingInstance) -> dict:
    spec = spec_from_instance(inst)
    row: dict = {
        "case_id": case_id,
        "family": family,
        "seed": seed if seed is not None else "",
        "hos": bool(inst.hos_in_search),
        "ts_min": int(inst.time_step_min),
        "n_arcs": len(inst.arcs),
        "has_station": bool(inst.active_stations),
    }
    o_full = solve_oracle(spec, wait_policy="full", max_states=300_000)
    o_restr = solve_oracle(spec, wait_policy="restricted", max_states=300_000)
    row["oracle_states_full"] = o_full["states"]
    row["oracle_states_restricted"] = o_restr["states"]
    for tag, o in (("oracle_full", o_full), ("oracle_restr", o_restr)):
        row[f"{tag}_status"] = o["status"]
        row[f"{tag}_objective"] = o["objective"] if o["objective"] is not None else ""
        row[f"{tag}_arrival"] = o["arrival_t"] if o["arrival_t"] is not None else ""

    ref = solve_reference(inst, max_expansions=1_000_000, max_seconds=10.0)
    r_status, r_obj, r_arr = outcome(ref)
    row.update({"ref_status": r_status, "ref_objective": r_obj if r_obj is not None else "",
                "ref_arrival": r_arr if r_arr is not None else ""})

    harness = {vn: demo_mod.solve_with_key(inst, fn) for vn, fn in demo_mod.KEY_VARIANTS.items()}
    for vn, (s, o, a) in harness.items():
        tag = {"legacy_no_hos": "legacy", "partial_dsb_daily": "partial", "full_with_accum": "fullkey"}[vn]
        row[f"{tag}_status"] = s
        row[f"{tag}_objective"] = o if o is not None else ""
        row[f"{tag}_arrival"] = a if a is not None else ""

    m_off = solve_mrls(inst, use_dominance=False, max_expansions=400_000, max_seconds=12.0)
    m_on = solve_mrls(inst, use_dominance=True, max_expansions=60_000, max_seconds=6.0)
    for tag, res in (("mrls_off", m_off), ("mrls_on", m_on)):
        s, o, a = outcome(res)
        row[f"{tag}_status"] = s
        row[f"{tag}_objective"] = o if o is not None else ""
        row[f"{tag}_arrival"] = a if a is not None else ""

    row["oracle_witness_replay"] = replay_ok(inst, o_full["witness"], o_full["objective"]) if o_full["status"] == "OPTIMAL" else "n/a"
    row["ref_witness_replay"] = replay_ok(inst, ref.actions, ref.objective) if r_status == "OPTIMAL" else "n/a"
    row["mrls_off_witness_replay"] = replay_ok(inst, m_off.actions, m_off.objective) if m_off.status.value == "OPTIMAL" else "n/a"
    row["mrls_on_witness_replay"] = replay_ok(inst, m_on.actions, m_on.objective) if m_on.status.value == "OPTIMAL" else "n/a"

    def eq(a_status, a_obj, a_arr, o) -> bool:
        return (
            a_status == o["status"]
            and (a_obj if a_obj != "" else None) == o["objective"]
            and (a_arr if a_arr != "" else None) == o["arrival_t"]
        )

    row["ref_agrees_oracle_full"] = eq(r_status, row["ref_objective"], row["ref_arrival"], o_full) if o_full["status"] != "UNRESOLVED_LIMIT" else "oracle_unresolved"
    row["legacy_agrees_oracle_full"] = eq(row["legacy_status"], row["legacy_objective"], row["legacy_arrival"], o_full) if o_full["status"] != "UNRESOLVED_LIMIT" else "oracle_unresolved"
    row["partial_agrees_oracle_full"] = eq(row["partial_status"], row["partial_objective"], row["partial_arrival"], o_full) if o_full["status"] != "UNRESOLVED_LIMIT" else "oracle_unresolved"
    row["mrls_off_agrees_oracle_restr"] = eq(m_off.status.value, row["mrls_off_objective"], row["mrls_off_arrival"], o_restr) if o_restr["status"] != "UNRESOLVED_LIMIT" else "oracle_unresolved"
    row["action_policy_divergence"] = (o_full["status"], o_full["objective"]) != (o_restr["status"], o_restr["objective"])

    if o_full["status"] == "UNRESOLVED_LIMIT" or o_restr["status"] == "UNRESOLVED_LIMIT":
        row["classification"] = "ORACLE_UNRESOLVED"
    elif r_status == "LIMIT_REACHED":
        row["classification"] = "REFERENCE_LIMIT_UNRESOLVED"
    elif row["ref_agrees_oracle_full"] is not True:
        row["classification"] = "REFERENCE_MISMATCH_STEP2"
    elif m_off.status.value == "LIMIT_REACHED":
        row["classification"] = "MRLS_OFF_LIMIT_UNRESOLVED"
    elif row["mrls_off_agrees_oracle_restr"] is not True:
        row["classification"] = "MRLS_OFF_MISMATCH_CARRYOVER"
    elif m_on.status.value == "LIMIT_REACHED":
        row["classification"] = "MRLS_ON_LIMIT_CARRYOVER"
    elif not eq(m_on.status.value, row["mrls_on_objective"], row["mrls_on_arrival"], o_restr):
        row["classification"] = "MRLS_ON_MISMATCH_CARRYOVER"
    else:
        row["classification"] = "AGREE"
    row["_spec"] = spec
    return row


def main() -> int:
    t0 = time.perf_counter()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    rows: list[dict] = []
    carryover: list[dict] = []

    for name, builder, _s, _o, _a in fixtures_mod.TARGETED:
        row = run_case(f"targeted:{name}", "targeted", None, builder())
        rows.append(row)
        print(row["case_id"], row["classification"], flush=True)
    hosoff = ("targeted:diamond_hosoff", "targeted", None, fixtures_mod.diamond_continuous(True, hos=False))
    row = run_case(*hosoff)
    rows.append(row)
    print(row["case_id"], row["classification"], flush=True)

    for i in range(100):
        seed = 20261203 + i
        row = run_case(f"rand_hos_{i:03d}", "random_hos", seed, gen_instance(random.Random(seed), True, i))
        rows.append(row)
        print(row["case_id"], row["classification"], flush=True)
    for i in range(25):
        seed = 20261300 + i
        row = run_case(f"rand_nohos_{i:03d}", "random_nohos", seed, gen_instance(random.Random(seed), False, i))
        rows.append(row)
        print(row["case_id"], row["classification"], flush=True)

    for row in rows:
        if row["classification"] != "AGREE":
            carryover.append(
                {
                    "case_id": row["case_id"],
                    "classification": row["classification"],
                    "seed": row["seed"],
                    "spec": row["_spec"],
                    "outcomes": {k: v for k, v in row.items() if k != "_spec"},
                }
            )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_rows = [{k: v for k, v in r.items() if k != "_spec"} for r in rows]
    with (OUT_DIR / "HOS_BENCHMARK_RECORDS.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    from collections import Counter

    summary = {
        "git_head": head,
        "runtime_s": round(time.perf_counter() - t0, 2),
        "n_cases": len(rows),
        "classification_counts": dict(Counter(r["classification"] for r in rows)),
        "legacy_key_disagreements": sum(1 for r in rows if r["legacy_agrees_oracle_full"] is False),
        "partial_key_disagreements": sum(1 for r in rows if r["partial_agrees_oracle_full"] is False),
        "reference_disagreements": sum(1 for r in rows if r["ref_agrees_oracle_full"] is False),
        "action_policy_divergences_full_vs_restricted": sum(1 for r in rows if r["action_policy_divergence"]),
        "witness_replay_failures": sum(
            1
            for r in rows
            for k in ("oracle_witness_replay", "ref_witness_replay", "mrls_off_witness_replay", "mrls_on_witness_replay")
            if str(r[k]).startswith("FAIL")
        ),
        "oracle_states_max": max(int(r["oracle_states_full"]) for r in rows),
        "budgets": {
            "reference": "1,000,000 expansions / 10 s",
            "mrls_off": "400,000 expansions / 12 s",
            "mrls_on": "60,000 expansions / 6 s",
            "oracle": "300,000 states",
        },
    }
    (OUT_DIR / "HOS_BENCHMARK_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "STEP3_CARRYOVER_FIXTURES.json").write_text(json.dumps(carryover, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
