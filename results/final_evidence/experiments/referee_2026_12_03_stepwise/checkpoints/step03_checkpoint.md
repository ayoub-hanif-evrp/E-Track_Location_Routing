# Step 3 — Verify production solver dominance, action restrictions, HOS policy and LIMIT witnesses

State: PASSED
Baseline and current commit: baseline `254b430` (Step 2); Step 3 committed separately (see git log).
Requirements completed (IDs): S3-01, S3-02, S3-03, S3-04, S3-05, S3-06, S3-07 (all PASSED).
Implementation changes and changed files:
  - `src/morocco_etruck/optimization/dominance.py`: conservative default (energy equality); `compare_energy` opt-in; exact state+cost dedup under dominance-on.
  - `src/morocco_etruck/optimization/label_setting.py`: strict terminal prune `cost > best_total`; LIMIT incumbent reconstruction + replay flags; `compare_energy` kwarg.
  - `src/morocco_etruck/optimization/reference_solver.py`: matching strict prune + LIMIT witness reconstruction.
  - `tests/unit/test_dominance.py`, `test_stepwise_step2_hos_reference.py` (anomaly pins resolved), `test_stepwise_step3_solver_verification.py` (new).
  - Scripts: `stepwise_step3_carryover_reverify.py`, `stepwise_step3_stratified_trace_replay.py`.
  - Evidence under `results/.../step3/`. `paper/` untouched.
Tests actually executed (commands, passed/failed/skipped):
  - `pytest tests/unit/test_dominance.py tests/unit/test_stepwise_step3_solver_verification.py tests/unit/test_stepwise_step2_hos_reference.py` → 69 passed.
  - `pytest tests/` → **411 passed**, 8 skipped, 0 failed.
  - Scientific validators → ALL_PASSED 24; manifest VERIFIED ok n=838 (after restoring validator-rewritten files).
Experiments actually executed (inventory, budgets, outcomes):
  - EXP-S3-02 carryover re-verify: 31 fixtures; 30 agree at budget; 0 MRLS-on LIMIT; `rand_nohos_016` MRLS-off escalated (5M/600s) → INFEASIBLE agreeing with oracle/reference/MRLS-on.
  - EXP-S3-01 stratified sample: 5 served traces, both vehicles; all panel discrete/physical OK; traces exist.
  - EXP-S3-03 unit counterexamples: headroom/quantum, terminal tie, LIMIT flags.
Key numerical findings, with units and source paths:
  - Headroom counterexample: unsafe energy-monotone MRLS → INFEASIBLE; conservative/default → OPTIMAL objective **6** (matches oracle/reference).
  - Carryover: MRLS-on LIMIT **0/31** (was 29/31 in Step 2).
  - Terminal-tie fixture: objective 10, arrival **t=4** (not 10).
  - Volvo MA physical **265.615779 min**; discrete-5 **285 min**; Casa–Tangier physical **266.15 min**.
Independent checks and treatment assertions:
  - Oracle cross-check on headroom and carryover fixtures.
  - LIMIT witness independently replayed before `feasible_incumbent_verified=True`.
  - Placement UB vs full subset enumeration on a 3-site toy.
Changed/withdrawn historical claims:
  - Production default no longer uses energy-monotone dominance; prior INFEASIBLE/OPTIMAL certificates that relied on it are **not trusted** pending Step 8 re-certification. Served feasible traces remain valid witnesses.
  - Secondary arrival-time exactness under terminal mode is now supported (strict prune).
Remaining issues, limitations and why:
  - Full matched-panel re-solve under conservative dominance deferred to Step 8 (stopping rule).
  - MRLS-off without dominance can still explode labels on some HOS-off toys (escalation resolves; not a wrong optimum).
  - Art. 19 split breaks and physical-second search clock not adopted; contiguous ceil-break policy remains conservative.
Artifacts (CSV/JSON/traces/figures/reports):
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step3/*
  - checkpoints/step03_checkpoint.md
Next step and prerequisites: Step 4 — numerical semantics, provenance, experiment integrity (status/units/fingerprints). Awaiting researcher instruction.
