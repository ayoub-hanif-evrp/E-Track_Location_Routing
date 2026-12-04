# Step 5 — Diagnose Agadir terrain reversals at the physical and discrete levels
State: PARTIAL
Baseline and current commit:
  - Baseline `01fe928` (Step 3); current code `edd7026` (Step 4 committed separately).
Requirements completed (IDs):
  - S5-03 (PARTIAL-PASSED: fixed-itinerary replay + first-failure classification for blocked arcs)
  - Partial evidence for S5-02 (diagnostic mechanism anchors `64f3faedd8750af7`, `343a5225681579e5` and partial arc stats for `de460fd517a844be`)
Implementation changes and changed files:
  - `scripts/final_evidence/stepwise_step5_agadir_terrain_reversal_diagnose.py`: replay fixed itineraries under `glo30_ma30`/`glo30_ma90` and emit `AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json`.
  - `scripts/final_evidence/stepwise_step5_failing_arc_macro_terrain_stats.py`: helper added to extract macro-terrain arrays for failing arcs (NOT executed to completion; no additional artifact produced).
Tests actually executed (commands, passed/failed/skipped):
  - Linter diagnostics (IDE): no errors for the helper script.
Experiments actually executed (inventory, budgets, outcomes):
  - Executed controlled replay comparisons using fixed stored solver action sequences (no re-optimization during replay).
  - Test set (negative-outcome preservation only):
    - OD `casa_agadir` (SOC 0.5), `agadir_casa` (SOC 0.8)
    - Terrain inputs: `glo30_ma30`, `glo30_ma90` (with `stored` used only as a reference for profile stats where available)
  - Replays fail (as required) in all tested variants with:
    - `replay_reason = "peak_motor_power_exceeded"`
Key numerical findings, with units and source paths:
  1. First-failing arc is stable across MA30 and MA90 (peak motor power block):
     - `casa_agadir` SOC=0.5:
       - Failing arc: `4cdd8ccfa29a6839` (DRIVE)
       - Arc length: `175,568.56 m`
       - MA30: SOC `0.5193 -> 0.2900`; `P_wheel_max = 1088.98 kW`, `P_wheel_p95 = 250.53 kW`
       - MA90: SOC `0.5251 -> 0.2967`; `P_wheel_max = 998.43 kW`, `P_wheel_p95 = 224.39 kW`
     - `agadir_casa` SOC=0.8:
       - Failing arc: `de460fd517a844be` (DRIVE)
       - Arc length: `220,791.24 m`
       - MA30: SOC `0.8000 -> 0.6821`; `P_wheel_max = 954.11 kW`, `P_wheel_p95 = 503.73 kW`
       - MA90: SOC `0.8000 -> 0.6836`; `P_wheel_max = 684.25 kW`, `P_wheel_p95 = 446.63 kW`
     - Source: `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json`

  2. MA30 introduces micro-spikes / under-smoothed grade excursions (mechanism anchors used for diagnosis):
     - Diagnostic arc `64f3faedd8750af7` (~48.6 km):
       - Stored: `max_abs_grade_pct = 3.20%`
       - MA30: `max_abs_grade_pct = 23.72%`, `max_elev_jump_m = 6.71m`, and MA30 window audit (half-width 15m) is effectively unsmoothed:
         - `window_counts_summary (MA30, 15m): min=1, median=1, max=2`
       - MA90: `max_abs_grade_pct = 7.67%`
     - Diagnostic arc `343a5225681579e5` (~5.55 km):
       - MA30: `max_abs_grade_pct = 13.00%`, `max_elev_jump_m = 3.92m`, window audit (half-width 15m):
         - `window_counts_summary (MA30, 15m): min=1, median=1, max=2`
       - MA90: `max_abs_grade_pct = 5.30%`, `max_elev_jump_m = 1.60m`
     - Source: same JSON as above.

  3. Profile-file availability issue for arc `4cdd...` blocks arc-level grade/seam recomputation from processed DEM directories:
     - In the replay diagnosis JSON, `arc_4cdd8ccfa29a6839.json` is reported missing under:
       - `data/processed/multiroute/elevation/`
       - `data/processed/multiroute/elevation_glo30_ma30/`
       - `data/processed/multiroute/elevation_glo30_ma90/`
     - Therefore, S5.2/S5.1 arc-level grade-seam recomputation from processed profiles is incomplete for this failing arc.

Independent checks and treatment assertions:
  - Controlled comparison protocol used fixed stored solver action traces for each negative OD and replayed under `glo30_ma30`/`glo30_ma90`; first failing arc IDs and `replay_reason` match across both MA30 and MA90 (suggesting a geometry/sampling-related traction power peak mechanism rather than an energy reserve depletion mechanism).
  - Diagnostic arcs `343a...` and `64f3...` show larger max grades and MA30 “mostly 1-sample per window” behavior, consistent with MA30 effectively becoming near-unsmoothed at many positions (micro-spike amplification candidate mechanism).

Changed/withdrawn historical claims:
  - None. This step only adds replay evidence and diagnostic profile statistics anchored to the existing artifacts.
Remaining issues, limitations and why:
  - S5.1 (same-geometry/profile audit): incomplete.
    - Arc `4cdd8ccfa29a6839` fails processed DEM profile availability (missing `arc_*.json`), so we did not complete the required same-geometry/profile endpoint alignment audit for that failing arc.
  - S5.2 (full arc/segment mechanism diagnosis):
    - Completed partially: diagnostic anchors (`343a...`, `64f3...`) and partial arc stats for `de460...`.
    - Not completed for failing arc `4cdd...` because processed profile files are missing.
  - S5.4/S5.5 (energy decomposition + raw-vs-smoothed processing vs sampling audit):
    - Not executed in this step.
  - S5.6 (bounded speed-policy sensitivity on affected segments):
    - Not executed in this step.
Artifacts (CSV/JSON/traces/figures/reports):
  - `results/final_evidence/experiments/referee_2026_12_03_stepwise/step5/AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json`
  - `scripts/final_evidence/stepwise_step5_agadir_terrain_reversal_diagnose.py`
  - (helper, no outputs) `scripts/final_evidence/stepwise_step5_failing_arc_macro_terrain_stats.py`
Next step and prerequisites:
  - Step 5 must be completed for prerequisites in S5.1/S5.4/S5.5/S5.6 before Step 6 matched-terrain robustness can be certified.
  - Recommended next prerequisites:
    1. Complete S5.1/S5.2 for failing arc `4cdd...` by extracting the actual macro-terrain elevation arrays used in physics (bypassing missing processed `arc_*.json` files) and re-running the same-geometry/profile audit.
    2. Run S5.6 bounded speed-policy sensitivity (keep same fixed itineraries; toggle `adapt_speed_to_peak_power` bounded min operable speed only on affected segments).
