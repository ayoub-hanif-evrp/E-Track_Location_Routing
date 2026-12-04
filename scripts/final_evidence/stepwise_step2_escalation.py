"""Step 2 escalation diagnostics: rerun the two budget-unresolved benchmark
cases once at the frozen escalation budget (<=5,000,000 expansions / 600 s).

  rand_hos_022   : corrected reference hit 1,000,000 expansions / 10 s (LIMIT)
                   while the oracle and MRLS-off both prove INFEASIBLE.
  rand_nohos_016 : MRLS without dominance hit 400,000 expansions / 12 s (LIMIT)
                   while the oracle and the corrected reference prove INFEASIBLE.
"""

from __future__ import annotations

import importlib.util
import json
import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.optimization.label_setting import solve_mrls  # noqa: E402
from morocco_etruck.optimization.reference_solver import solve_reference  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/ESCALATION_DIAGNOSTICS.json"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bench = _load("step2_bench", Path(__file__).with_name("stepwise_step2_hos_benchmark.py"))


def main() -> int:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    results = []

    inst = bench.gen_instance(random.Random(20261203 + 22), True, 22)
    t0 = time.perf_counter()
    ref = solve_reference(inst, max_expansions=5_000_000, max_seconds=600.0)
    results.append(
        {
            "case_id": "rand_hos_022",
            "solver": "reference (corrected key)",
            "budget": "5,000,000 expansions / 600 s (frozen escalation)",
            "status": ref.status.value,
            "objective": ref.objective,
            "runtime_s": round(time.perf_counter() - t0, 2),
            "stats": {k: v for k, v in ref.stats.items() if k != "solver"},
            "expected_from_oracle": "INFEASIBLE",
        }
    )
    print(results[-1], flush=True)

    inst2 = bench.gen_instance(random.Random(20261300 + 16), False, 16)
    t0 = time.perf_counter()
    m = solve_mrls(inst2, use_dominance=False, max_expansions=5_000_000, max_seconds=600.0)
    results.append(
        {
            "case_id": "rand_nohos_016",
            "solver": "MRLS dominance off",
            "budget": "5,000,000 expansions / 600 s (frozen escalation)",
            "status": m.status.value,
            "objective": m.objective,
            "runtime_s": round(time.perf_counter() - t0, 2),
            "stats": m.stats,
            "expected_from_oracle": "INFEASIBLE",
        }
    )
    print(results[-1], flush=True)

    OUT.write_text(json.dumps({"git_head": head, "results": results}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
