# Step 2 — Correct HOS reference-state equivalence and independent mathematical verification

State: PASSED
Baseline and current commit: baseline `c28ae76` (Step 1 checkpoint commit, itself on reviewed `c89dd9a`); Step 2 local commit `890a4e9` (this report is included in that commit). Push to `origin/main` was blocked by the IDE approval UI (`ComposerDecisionsService` failed to bind the approval card after repeated retries); remote and CI status are therefore pending researcher push.
Requirements completed (IDs): S2-01, S2-02, S2-03, S2-04, S2-05 (all PASSED in REVIEW_REQUIREMENTS_MATRIX.csv).
Implementation changes and changed files:
  - `src/morocco_etruck/optimization/resource_transitions.py`: added `label_state_key()` — complete state identity (node, t, E_truck, E_trailer, can_charge, drive_since_break_steps, daily_drive_steps, stationary_accum_steps) with the previous-action-class equivalence argument in the docstring.
  - `src/morocco_etruck/optimization/reference_solver.py`: start-label key, stale-label check and successor insertion now use `label_state_key`; docstring rewritten to scope exactness (exhaustive over the implemented action set; en-route cost is the distance payload, not identity).
  - `src/morocco_etruck/optimization/independent_oracle.py` (new): independent finite-state oracle over plain spec dicts; imports no production transition/solver code; full/restricted WAIT universes and repeat-burst variant; constant-power charging and synthetic arcs only (declared scope).
  - `tests/unit/test_stepwise_step2_hos_reference.py` (new, 46 tests).
  - `scripts/final_evidence/stepwise_step2_defect_demo.py`, `stepwise_step2_hos_benchmark.py`, `stepwise_step2_escalation.py`, `stepwise_step2_repeat_burst_check.py` (new).
  - No `paper/` changes; no historical evidence modified (validator-run file mutations were detected via manifest verify and restored byte-identical).
Tests actually executed (commands, passed/failed/skipped):
  - `python -m pytest tests/unit/test_stepwise_step2_hos_reference.py -q` → 46 passed (26 s).
  - `python -m pytest tests/ -q` → 393 passed, 8 skipped, 0 failed (560 s; reviewed-commit baseline was 345 passed/7 skipped, increase is the new Step-2 file plus net new tests).
  - `python scripts/final_evidence/referee_2026_11_29_scientific_validators.py` → ALL_PASSED 24.
  - `python scripts/final_evidence/verify_release_manifest.py` → VERIFIED ok n=838 (after restoring the three files the validator run rewrites; manifest itself untouched).
Experiments actually executed (inventory, budgets, outcomes):
  - EXP-S2-02 defect reproduction (`stepwise_step2_defect_demo.py`), pre-fix and post-fix on identical fixtures (budgets 2M expansions/120 s): pre-fix reference INFEASIBLE on continuous-diamond bad-first and both daily-diamond orders vs hand-derived OPTIMAL; post-fix reference matches hand-derived optima on all 5 cases.
  - EXP-S2-01 benchmark (`stepwise_step2_hos_benchmark.py`, 322 s): 17 targeted + 100 seeded HOS-aware (seeds 20261203+i) + 25 HOS-off controls (seeds 20261300+i); budgets: reference 1M expansions/10 s, MRLS-off 400k/12 s, MRLS-on 60k/6 s, oracle 300k states. Outcome: 111 AGREE; 29 MRLS_ON_LIMIT_CARRYOVER; 1 REFERENCE_LIMIT_UNRESOLVED; 1 MRLS_OFF_LIMIT_UNRESOLVED; 0 REFERENCE_MISMATCH; 0 MRLS_OFF_MISMATCH; 0 ORACLE_UNRESOLVED; 0 witness replay failures.
  - EXP-S2-03 escalations (≤5M expansions/600 s, frozen policy): rand_hos_022 reference INFEASIBLE (184,230 expansions, 11.2 s) and rand_nohos_016 MRLS-off INFEASIBLE (575,137 expansions, 5,639,164 labels, 392 s) — both agree with the oracle.
  - EXP-S2-04 repeat-burst check (oracle-only, 142 instances): 0 divergences vs single-burst.
Key numerical findings, with units and source paths:
  - Defect incidence of the pre-fix key (en-route-comparable cases, `step2/HOS_BENCHMARK_RECORDS.csv`): legacy key disagreed with the independent oracle on 5/141 cases — 4 OPTIMAL→INFEASIBLE flips (objectives 18, 15, 15, 9 in solver units) and 1 equal-objective later arrival (16 vs 14 steps). Partial key (+2 clocks, no accum) disagreed on 0/141; corrected reference on 0/141.
  - Full vs restricted WAIT universes: identical (status, objective) on 142/142 cases; repeat-burst vs single-burst: 0/142 divergences.
  - Oracle state counts: max 228,285 states (median far lower); every OPTIMAL witness from oracle/reference/MRLS replayed OK through production `replay_solution` (0 failures).
  - MRLS dominance-ON failed to terminate on 29/142 tiny instances within 60k expansions/6 s (incl. a 3-node no-path case); MRLS-off needed 5,639,164 labels / 392 s to prove one 5-node HOS-off instance infeasible.
Independent checks and treatment assertions:
  - Oracle legality is independently coded from the documented specification; solver witnesses cross-checked by production replay and oracle witnesses cross-checked by production replay (two implementations, both directions).
  - `test_equal_state_keys_have_identical_successors`: BFS over a toy instance — labels sharing `label_state_key` have identical successor (key, cost-delta) signatures (key completeness), while each HOS field individually changes the key.
  - Insertion-order pairs (bad-first/good-first) prove the pre-fix failure is a merge artifact, not a transition error; instrumented legacy-key trace on the daily fixture shows every surviving merge-node label had daily_drive=108.
  - Boundary group: 44/45/46 physical minutes, split and DRIVE-interrupted breaks, 270/540 min inclusive thresholds, ts=2 ceil-break 22 steps (44 min, no reset) vs 23 steps (46 min, reset), WAIT rejected at non-rest nodes, long CHARGE at a non-rest station never resets the clock, CHARGE at a rest node counts toward the break (documented policy assumption), stationary drain floored to the q=2 lattice (40 − 4.5 kWh → 34 kWh, never rounded up), regeneration saturation at cap and charge headroom, exact SOC-floor arrival feasible.
Changed/withdrawn historical claims:
  - None of the Step-1 baseline panel claims change: the defect was in the reference (cross-check) solver only; MRLS agreed with the oracle on every production-relevant fixture. The reference solver's prior exactness claim is narrowed to the documented action-set scope with the complete HOS state key.
  - New claim limitation recorded: "MRLS with dominance enabled terminates efficiently on small HOS-off instances" is NOT VERIFIED (29 LIMIT cases) — carried to Step 3 with precise fixtures (`step2/STEP3_CARRYOVER_FIXTURES.json`, incl. full specs; 5 cases also pinned in pytest).
Remaining issues, limitations and why:
  - MRLS dominance-ON termination pathology (equal-state twins retained; quadratic bucket scan) and MRLS-off label explosion — owned by Step 3 (S3-01/S3-05), with exact fixtures preserved.
  - Terminal-mode `lab.cost >= best_total` pruning can lose an equal-total earlier arrival (objective-safe, arrival-tie only) — owned by S3-04; Step-2 terminal fixture has a unique optimum.
  - Oracle scope excludes DRIVE tables and SOC-taper charging (production physics with separate tests); randomized evidence uses small instances (≤5 nodes, ≤64-step horizons) — completeness rests on the successor-signature argument, not enumeration alone.
  - One benchmark case (rand_hos_022) needs >10 s for the corrected reference to prove infeasibility; resolved at the frozen escalation budget (11.2 s). No unresolved Step-2 items remain.
Artifacts (CSV/JSON/traces/figures/reports):
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/PREFIX_DEFECT_REPRODUCTION.json
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/POSTFIX_VERIFICATION.json
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/HOS_BENCHMARK_RECORDS.csv
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/HOS_BENCHMARK_SUMMARY.json
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/STEP3_CARRYOVER_FIXTURES.json
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/ESCALATION_DIAGNOSTICS.json
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/REPEAT_BURST_CHECK.json
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/STEP2_MATHEMATICAL_VERIFICATION_REPORT.md
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/benchmark_run.log
Next step and prerequisites: Step 3 — verify production solver dominance, action restrictions, HOS policy and LIMIT witnesses (S3-01…S3-07), starting from the carried fixtures in STEP3_CARRYOVER_FIXTURES.json. Awaiting researcher instruction.
