# Step 4 — Numerical semantics, provenance and experiment integrity

Baseline: Step 3 commit `01fe928`.

## S4-01 Energy-only status

- Producer `evaluate_mission_operational` now writes `energy_evaluated`, nullable
  `energy_feasible` / `energy_feasible_energy_only`, and `energy_status=SKIPPED`
  when energy-only is not run.
- Aggregators (`coverage_from_mission_rows`, `run_primary_comparison`,
  `build_primary_i0_i3_panel`) use `energy_served_mask` so SKIPPED/null never
  count as energy-served or infeasible False.
- Migrated overlay `R-T37_energy_semantics_migrated.csv`: 224/224
  `energy_evaluated=False`, `energy_served_mask` true count **0** (was previously
  224 False booleans misreadable as “all energy-infeasible”).

## S4-02 Certification categories

Canonical set documented in `SCHEMA_DATA_DICTIONARY.md`. Producer writes
`unresolved_limit` / `feasible_incumbent_verified` (LIMIT with replay-valid
incumbent). Alias `limit_unresolved` → `unresolved_limit`. Failed traces keep
null physical metrics (existing behavior retained).

## S4-03 Reserve margin units

R-T34 producer corrected. Migrated overlay:
example min SOC 0.118226345997 @ reserve 0.10 / 600 kWh →
fraction 0.018226345997, **pp 1.8226345997**, **kWh 10.9358075982**.
Legacy mislabeled fraction retained as
`reserve_margin_pp_legacy_mislabeled_fraction`.

## S4-04 Initial SOC / integer rounding

Diagnosed and recorded; production `int(round(...))` path **unchanged** to avoid
silent protocol drift. Volvo 475×0.50: nominal 237.5, effective 238, corrected
`floor_q` 236, undeclared vs floor_q = +2 kWh. Keys marked in
`STEP8_INIT_ROUNDING_AFFECTED_KEYS.csv`.

## S4-05 / S4-06 Fingerprint + cache

- `protocol_fingerprint` now includes a content-identity block (vehicle/fridge
  YAML bytes, weather fixture bytes when resolved, effective energies, station
  powers, HOS, mask hash, param digests, code-module hashes). Full SHA-256.
- Negative tests: YAML byte change and E_min change alter digests; unknown
  weather `warm` still fails.
- Clean/warm matrix (2 vehicles, casa_rabat): repeated prepare digests
  identical; reserve 0.10→0.15 changes digest (`CLEAN_WARM_FINGERPRINT_MATRIX.json`).
- Existing DRIVE-cache / reserve / refrigeration / speed fingerprint tests still pass.

## S4-07 Registry / trace contract

`load_physical` indexes by preparation fingerprint when present; legacy
label-only rows tagged `compatibility_uncertain`. Spec in
`FINGERPRINT_AND_RUN_IDENTITY_SPEC.md`. Frozen R-T34/R-T37 under
`tables/results/` not overwritten; corrected overlays live under `step4/`.

## Gate

Skipped energy booleans and margin units corrected across active producers and
campaign overlays; treatment/cache negatives fail as expected; no unverified
fingerprint-matched reuse for new protocol.
