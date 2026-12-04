# Step 4 — Repair numerical semantics, provenance and experiment integrity

State: PASSED
Baseline and current commit: baseline `01fe928` (Step 3); Step 4 committed separately (see git log).
Requirements completed (IDs): S4-01 … S4-07 (all PASSED).
Implementation changes and changed files:
  - `src/morocco_etruck/optimization/numerical_semantics.py` (new): energy fields, margins, init diagnosis, cert aliases, energy_served_mask.
  - `scripts/run_final_operational_correction.py`: nullable energy fields; LIMIT → feasible_incumbent_verified / unresolved_limit; aggregators use energy_served_mask.
  - Aggregators: `run_primary_comparison.py`, `build_primary_i0_i3_panel.py`.
  - `run_referee_2026_11_29_p1_families.py`: corrected reserve_margin_fraction/pp/kWh.
  - `protocol_prepare.py`: content-addressed preparation identity; init diagnosis fields in meta.
  - `run_referee_2026_11_29_p3_authoritative_registry.py`: fingerprint-keyed load_physical; legacy compatibility_uncertain.
  - Init rounding diagnosed/documented in `multiroute_placement_evaluation.py` (production path unchanged).
  - Campaign overlays under `step4/`; tests `test_stepwise_step4_numerical_semantics.py`.
  - `paper/` untouched. Frozen R-T34/R-T37 under tables/results not overwritten.
Tests actually executed (commands, passed/failed/skipped):
  - Focused Step 4 + related: 40 passed.
  - Full `pytest tests/`: **419 passed**, 8 skipped, 0 failed.
  - Scientific validators ALL_PASSED 24; manifest VERIFIED ok n=838.
Experiments actually executed:
  - EXP-S4-01 migration overlays (R-T34 corrected units; R-T37 energy nullable; Step8 init keys).
  - EXP-S4-02 clean/warm fingerprint matrix (2 vehicles): deterministic; reserve changes digest.
Key numerical findings:
  - R-T34 example: fraction 0.018226345997 → **pp 1.8226345997**, **kWh 10.9358075982**.
  - R-T37: 224/224 energy_evaluated=False; energy_served_mask true count 0.
  - Volvo 50%: effective init 238 vs corrected floor_q 236 (undeclared +2 kWh vs corrected protocol).
Independent checks:
  - Unit tests for margins, SKIPPED≠infeasible, YAML-byte fingerprint miss, unknown weather fail.
  - Existing reserve/refrigeration prepare propagation still pass.
Changed/withdrawn historical claims:
  - Do not interpret R-T37 SKIPPED energy_feasible=False as energy-infeasible.
  - Do not treat R-T34 reserve_margin_pp as percentage points without the corrected overlay.
  - Optimistic init rounding not silently corrected in production; marked for Step 8.
Remaining issues:
  - Full panel re-solve under floor_q init and content-fingerprint registry deferred to Step 8.
  - Manifest remanifest of new campaign files → Step 10.
Artifacts:
  - results/.../step4/*
  - checkpoints/step04_checkpoint.md
Next step and prerequisites: Step 5 — Agadir terrain reversals. Awaiting researcher instruction.
