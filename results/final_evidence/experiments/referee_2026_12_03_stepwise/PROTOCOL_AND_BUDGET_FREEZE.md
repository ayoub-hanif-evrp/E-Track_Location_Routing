# Protocol, status semantics and budget freeze — stepwise revision (Step 1)

Frozen: 2026-12-03. Baseline commit: `c89dd9ac2ccecbfcc1849adafa658a81543bb7f4` (reviewed commit
c89dd9ac2ccecbfcc1849adafa658a81543bb7f4). Working tree at freeze: clean except
the untracked instruction file `prompts/2026-12-03_referee_method_and_results_stepwise_revision.md`.

## Environment (recorded, not assumed)
- Python 3.12.10; platform Windows-11-10.0.26200-SP0
- CPU 13th Gen Intel Core i7-13700 (24 logical cores), RAM 15.7 GB, workers = 1
  (all campaign runners are single-process)
- Packages: {"numpy": "2.5.3", "pandas": "3.0.6", "shapely": "2.2.0", "networkx": "3.6.1", "pyyaml": "6.0.3", "rasterio": "1.5.2", "matplotlib": "3.11.2", "pytest": "9.1.1"}
- Release manifest verified read-only at freeze: `VERIFIED ok n=838`
  (`results/final_evidence/manifests/release_manifest_sha256.json`,
  sha256 first16 = 32ef5dea060e3ddd)

## Status semantics (defined in Step 1, implemented in tables from Step 4)
Raw solver status is never a certification. Canonical certification categories:
`verified_feasible`, `restricted_discrete_infeasible`,
`feasible_incumbent_verified` (replay-verified witness, optimality NOT proven),
`unresolved_limit`, `replay_failed`, `input_failed`, `not_evaluated`.
- `operationally_served` requires solver OPTIMAL **and** discrete replay,
  continuous replay, action audit, schedule, HOS, daily-driving and
  speed-policy checks all true, with a persisted trace.
- On LIMIT: an incumbent that passes independent replay certifies modeled
  feasibility only (`feasible_incumbent_verified`); without a valid witness
  the cell is `unresolved_limit`. Unknown objective bounds are null, never
  fabricated.
- Energy-only search is reported separately: `energy_evaluated` boolean and
  nullable `energy_feasible` (null/blank = not evaluated). `SKIPPED` must
  never be aggregated as infeasible. (Baseline observation recorded for
  Step 4: R-T37 has energy_status=SKIPPED on all 224 rows and
  energy_feasible=False everywhere, include_energy_only=False.)
- Failed/absent traces carry null physical metrics (no zero-energy or
  initial-SOC placeholders); partial diagnostics are stored separately.
- Physical-only witnesses (fixed-trace replay) are distinct from
  discrete-certified solves.

## Budget policy (frozen for the stepwise revision)
- Standard optimization budget (verified from the code that produced the
  baseline panel): **300 s and 1,000,000 expansions** per cell
  (`run_referee_2026_11_29_p3_authoritative_registry.py`), ts=2 min, q=2 kWh,
  floor-drive/ceil-break, deadline 20 h.
- Escalation: at most **one** per material unresolved key, up to **600 s**
  and at most **5,000,000 expansions**; unresolved cells are retained, never
  retried without bound.
- Tiny oracle/fixtures (Steps 2-3): explicit finite state limits, no
  real-graph solver retries.
- Deduplication only by complete compatible physical + run identity
  (Step 4 fingerprint); never by scenario label alone.
- Every run records actual runtime, hardware, workers and caps.
- Historical 5-minute results remain a separate protocol; no mixing.

## Provenance rules
- Historical evidence under `results/final_evidence/` is immutable; new runs
  go to new directories (this campaign: `referee_2026_12_03_stepwise/`).
- `paper/` is **non-authoritative for current numerical evidence** and is
  deliberately untouched by this revision (author writes the manuscript).
- Known baseline defects carried forward (recorded in Step 1, fixed in
  their owning steps): R-T34 `reserve_margin_pp` stores fraction not pp
  (Step 4); reference-solver HOS state key omits three clocks (Step 2);
  preparation/registry identity incomplete (Step 4); Agadir terrain
  reversals unexplained at mechanism level (Step 5).
