"""Step 2 supplementary check: is the one-charge-burst-per-visit restriction
outcome-binding? Compares the independent oracle under the implemented
single-burst policy vs a fuller repeat-burst policy on all 142 benchmark
instances (17 targeted + 125 seeded random). Oracle-only, exhaustive.
"""

from __future__ import annotations

import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.optimization.independent_oracle import solve_oracle, spec_from_instance  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/REPEAT_BURST_CHECK.json"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bench = _load("step2_bench", Path(__file__).with_name("stepwise_step2_hos_benchmark.py"))
fixtures = _load("step2_fixtures", ROOT / "tests/unit/test_stepwise_step2_hos_reference.py")


def main() -> int:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    instances = []
    for name, builder, _s, _o, _a in fixtures.TARGETED:
        instances.append((f"targeted:{name}", builder()))
    instances.append(("targeted:diamond_hosoff", fixtures.diamond_continuous(True, hos=False)))
    for i in range(100):
        seed = 20261203 + i
        instances.append((f"rand_hos_{i:03d}", bench.gen_instance(random.Random(seed), True, i)))
    for i in range(25):
        seed = 20261300 + i
        instances.append((f"rand_nohos_{i:03d}", bench.gen_instance(random.Random(seed), False, i)))

    divergent = []
    unresolved = 0
    for case_id, inst in instances:
        spec = spec_from_instance(inst)
        single = solve_oracle(spec, wait_policy="full", repeat_charge=False, max_states=300_000)
        repeat = solve_oracle(spec, wait_policy="full", repeat_charge=True, max_states=300_000)
        if "UNRESOLVED_LIMIT" in (single["status"], repeat["status"]):
            unresolved += 1
            continue
        if (single["status"], single["objective"], single["arrival_t"]) != (
            repeat["status"],
            repeat["objective"],
            repeat["arrival_t"],
        ):
            divergent.append(
                {
                    "case_id": case_id,
                    "single_burst": [single["status"], single["objective"], single["arrival_t"]],
                    "repeat_burst": [repeat["status"], repeat["objective"], repeat["arrival_t"]],
                }
            )
    payload = {
        "git_head": head,
        "n_instances": len(instances),
        "n_unresolved": unresolved,
        "n_divergent": len(divergent),
        "divergent": divergent,
    }
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
