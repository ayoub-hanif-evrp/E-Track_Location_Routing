# Phase B checkpoint — Mathematical verification and witness certification

State: **PASSED** (pending exact-commit CI fill-in after push)  
Phase B content commit: `50bf294b1d69ac32020e260bee773e0f72f6e041`  
Parent Phase A HEAD: `e70998418c752d652fd4e0223ebdd67fc6fdfb87`

## B1 Production solver safety — PASSED

- `solve_mrls(..., compare_energy=True)` now requires `diagnostic_mode=True` or raises `ValueError`.
- Default remains conservative equal-energy dominance.
- Headroom/quantum counterexample preserved (unsafe → INFEASIBLE; safe/ref/oracle → OPTIMAL 6).
- Scope note: `phase_b/B1_DOMINANCE_SCOPE.md`.

## B2 Independent nonlinear oracle — PASSED

- Module: `independent_oracle_nonlinear.py` (no production transition imports).
- Frozen inventory: 12 targeted + 24 seeded under `phase_b/b2_fixtures/`.
- Results: **36/36 AGREE** (`B2_BENCHMARK_SUMMARY.json`); T12 unsafe diagnostic differs as required.
- Unit tests: `test_closeout_b2_nonlinear_oracle.py`.

## B3 Declared-infra witness certification — PASSED

- Circular auth removed from `phase_certify` and `smoke_reproduce`.
- Verifier: `witness_certify_declared_infra.py` (`I_MAP` → `active_keys_for_installed`).
- Recertified **97/97** served keys (`B3_SERVED_KEY_CERTIFICATION.csv`):
  - station_authorization_ok: 97
  - continuous_replay_ok: 97
  - discrete_replay_ok_current: 97
  - verified_feasible_witness: 97
  - optimality_proven_current: **0**
- Infeasible review: **39/39** remain `restricted_discrete_infeasible` (energy SKIPPED); preserved, no 136-key campaign.
- Negative controls: `test_closeout_b3_station_authorization.py`.

## B4 Certificate semantics — PASSED

- Independent fields emitted on B3 rows; unavailable booleans null; no stale optimality.
- Decision ledger: `phase_b/certification/B4_CERTIFICATE_DECISION.json`.
- Impact ledger: `inventories/PHASE_B_IMPACT_LEDGER.csv`.

## Remote CI

- Exact commit SHA: _filled after push_
- Full reproducibility URL: _pending_
- Lightweight URL: _pending_

## Phase C

Not started. Waiting for researcher authorization.
