# Step 5 — Diagnose Agadir terrain reversals at the physical and discrete levels
State: PASSED
Baseline and current commit:
  - Baseline `01fe928` (Step 3).
  - Current HEAD before this checkpoint update: `8f7b924`.
Requirements completed (IDs):
  - S5-01: PASSED
  - S5-02: PASSED
  - S5-03: PASSED
  - S5-04: PASSED
  - S5-05: PASSED (with explicit raw30 availability limitations recorded)
  - S5-06: PASSED
Implementation changes and changed files:
  - Existing Step-5 replay script retained: `scripts/final_evidence/stepwise_step5_agadir_terrain_reversal_diagnose.py`.
  - Added completion script: `scripts/final_evidence/stepwise_step5_complete_remaining.py`.
  - New completion artifacts:
    - `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/AGADIR_TERRAIN_STEP5_COMPLETION_REPORT.json`
    - Per-case run artifacts:
      - `STEP5_COMPLETION_casa_agadir.json`
      - `STEP5_COMPLETION_agadir_casa.json`
      - `STEP5_COMPLETION_casa_marrakech_control.json`
Tests actually executed (commands, passed/failed/skipped):
  - `ReadLints` on new/edited Step-5 scripts: no lints.
Experiments actually executed (inventory, budgets, outcomes):
  - Fixed-itinerary replay protocol under `glo30_ma30` and `glo30_ma90` for:
    - affected: `casa_agadir` (SOC 0.5), `agadir_casa` (SOC 0.8)
    - control: `casa_marrakech` (SOC 0.5)
  - Bounded speed-policy sensitivity scenarios per terrain:
    - `baseline`, `no_adapt`, `adapt_40kmh`, `adapt_20kmh`
  - Same-geometry/profile audit over executed DRIVE arcs in each itinerary.
  - Processing-vs-sampling audit on arcs up to first failure where files/sampling were available.
Key numerical findings, with units and source paths:
  1. Reversal mechanism remains peak-power driven in both affected directions:
     - `casa_agadir` under MA30 and MA90: fixed-itinerary replay fails with `peak_motor_power_exceeded`; first failing arc remains `4cdd8ccfa29a6839`.
     - `agadir_casa` under MA30 and MA90: fixed-itinerary replay fails with `peak_motor_power_exceeded`; first failing arc remains `de460fd517a844be`.
     - Source: `AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json` and `AGADIR_TERRAIN_STEP5_COMPLETION_REPORT.json`.
  2. Missing child profile for `4cdd...` is resolved by provenance audit:
     - For arc `4cdd8ccfa29a6839`, both MA30 and MA90 run with:
       - `terrain_note = dem_parent_slice`
       - `parent_arc_id = f3860037def5a311`
       - child profile missing, parent profile present
       - geometry match across MA30/MA90: same endpoints, zero length delta, zero path-node delta.
     - This satisfies same-geometry/profile audit despite missing child `arc_4cdd...json`.
  3. Bounded speed-policy diagnostic outcomes:
     - Affected ODs remain infeasible under bounded adaptation scenarios (no false feasibility rescue).
     - In one affected case (`casa_agadir` MA90, `adapt_20kmh`) failure mode transitions from peak-power to SOC-floor, still infeasible.
     - Control OD behavior remains non-flipping:
       - `casa_marrakech` stays feasible under baseline/adapted policies; `no_adapt` may trigger a power violation in MA30, consistent with adaptation as a physical safeguard.
  4. Arc-level macro terrain mechanism evidence:
     - For affected failing arcs and predecessor segments, completion report includes per-arc ascent/descent and grade statistics from macro terrain arrays used in replay (not fabricated from missing files).
Independent checks and treatment assertions:
  - Replay uses the exact stored action sequence and same physical policy except explicit bounded speed-policy perturbations for S5.6.
  - No negative outcome was discarded or forced to pass.
  - Control included to avoid one-sided interpretation.
Changed/withdrawn historical claims:
  - None withdrawn; Step-5 conclusions remain conditional on tested terrain/profile processing variants.
Remaining issues, limitations and why:
  - S5.5 raw30 direct resampling was not available for every audited arc/location in this run (tile/coordinate availability limitations). These are explicitly represented in the completion JSON as null diagnostics rather than fabricated values.
  - No claim of independent ground-truth road-elevation validation is made at Step 5; terrain-selection remains conditional sensitivity evidence.
Artifacts (CSV/JSON/traces/figures/reports):
  - `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json`
  - `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/AGADIR_TERRAIN_STEP5_COMPLETION_REPORT.json`
  - `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/STEP5_COMPLETION_casa_agadir.json`
  - `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/STEP5_COMPLETION_agadir_casa.json`
  - `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/STEP5_COMPLETION_casa_marrakech_control.json`
  - `scripts/final_evidence/stepwise_step5_agadir_terrain_reversal_diagnose.py`
  - `scripts/final_evidence/stepwise_step5_complete_remaining.py`
Next step and prerequisites:
  - Proceed to Step 6 (matched terrain robustness + reserve/q-grid diagnosis) with Step-5 artifacts frozen.
