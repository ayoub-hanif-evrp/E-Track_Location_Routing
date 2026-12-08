# Phase B checkpoint — Mathematical verification and witness certification

State: **PASSED**  
Phase B content commit: `50bf294b1d69ac32020e260bee773e0f72f6e041`  
Checklist/manifest annotation commit: `3c2de6af661e68050cfd80069c60a417ee3e47e3`  
Release-manifest commit with green CI: `7ad0efc2e5f8e553ed077d0cb1fddef2a2dd671c`  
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

## Remote CI (inspected logs, not badge-only)

Exact SHA verified: `7ad0efc2e5f8e553ed077d0cb1fddef2a2dd671c`

| Workflow | Run | Conclusion | Notes |
|----------|-----|------------|-------|
| Full reproducibility (required) | [47944387606](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/47944387606) | success | Restored `multiroute-graph-v2`; unit 471 passed / 7 skipped (allowlisted) / 3 deselected; integration 3 passed; skip policy ok; adversarial 23 passed; validators `n_failed=0`; smoke passed; manifest `VERIFIED ok n=2356` |
| Lightweight offline unit tests | [47944387997](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/47944387997) | success | pytest 446 passed / 7 skipped / 28 deselected (`requires_graph`+integration); release-manifest-verify `VERIFIED ok n=2356` |

No unexpected mandatory skips in the full workflow.

## Phase C

Not started. Waiting for researcher authorization.
