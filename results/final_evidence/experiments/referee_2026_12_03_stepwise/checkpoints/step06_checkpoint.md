# Step 6 — Matched terrain robustness + reserve/q-grid diagnosis
State: PASSED
Baseline and current commit:
  - Baseline Step-5 commit `5fb6681`.
  - Current HEAD before this checkpoint update: `5fb6681` (Step-6 artifacts uncommitted at write time).
Requirements completed (IDs):
  - S6-01: PASSED
  - S6-02: PASSED
  - S6-03: PASSED
Implementation changes and changed files:
  - Added: `scripts/final_evidence/stepwise_step6_matched_terrain_and_reserve.py`
    - phases: `screen` → `replay` → `reopt` → `reserve` → `bounds`
    - resume-safe CSV writers; NaN-safe `installed_label` for trace stems
  - Artifacts under `results/final_evidence/experiments/referee_2026_12_03_stepwise/step6/`
Tests actually executed (commands, passed/failed/skipped):
  - No new unit-test suite for Step 6 (computational experiment step).
  - Phases executed via:
    - `python scripts/final_evidence/stepwise_step6_matched_terrain_and_reserve.py screen`
    - `... replay`
    - `... reopt` (resumed after NaN stem fix)
    - `... reserve` (resumed after partial 6/16 interrupt)
    - `... bounds`
Experiments actually executed (inventory, budgets, outcomes):
  - EXP-S6-04 screen: 136 infra-tagged baseline keys; 50 installed-deduped physical keys; expansion ODs `marrakech_agadir`/`agadir_marrakech` triggered by Step-5 arc exposure.
  - Predeclared inventory: 40 primary matched reopt cells + 12 optional expansion (expansion not executed this step) + 18 fixed-itinerary replays + ≤4 reserve keys.
  - EXP-S6-03 fixed-itinerary cross-profile replay: 18 cells.
  - EXP-S6-01 matched reopt: 40/40 primary cells @ standard 300s/1e6 (no escalation required).
  - EXP-S6-02 reserve/q-grid: 4 keys × {q=2,q=1} × {reopt_15pct, fixed_replay_15pct} = 16 diagnostic cells.
Key numerical findings, with units and source paths:
  1. Screening / freeze (`STEP6_SCREENING_SUMMARY.json`, `STEP6_MATCHED_PANEL_INVENTORY.csv`):
     - 136 infra-tagged baseline keys → 50 installed-deduped physical keys.
     - Primary ladder frozen at 40 cells (3 ODs × 2 vehicles × ≤2 SOC × installed-deduped × MA30/MA90).
     - Exposed ODs include Agadir pair + expansion Marrakech–Agadir pair.
  2. Fixed-itinerary cross-profile replay (`STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv`):
     - 18 cells: 8 ok / 10 fail.
     - All 10 failures: `peak_motor_power_exceeded` (Agadir-direction itineraries under MA30/MA90), consistent with Step 5.
  3. Matched terrain reopt (`STEP6_MATCHED_TERRAIN_REOPT.csv`):
     - 40 cells: 8 OPTIMAL / 32 INFEASIBLE (`restricted_discrete_infeasible`).
     - All 8 optima on `casa_marrakech` (eActros 0.5 with Benguerir both MA30/MA90; eActros 0.8 all four cells; Volvo 0.8 MA90 only).
     - Agadir directions remain fully infeasible under matched MA30/MA90 reopt at 10% reserve.
  4. Intersection/union bounds (`STEP6_ROBUSTNESS_BOUNDS.csv` / `.json`):
     - Semantics: restricted discrete model + verified physical witnesses; no national extrapolation.
     - 23 physical keys scored (primary ODs; historical M2 + Step-6 reopt).
     - robust intersection verified: 1; union ≥1 verified: 8.
     - Transitions: `1→0` = 2 (stored-served Agadir keys becoming MA30/MA90 infeasible); `no_change_feasible` = 1; `partial_or_unresolved` = 20.
  5. Reserve first-failure / q-grid (`STEP6_RESERVE_FIRST_FAILURE.csv`, `STEP6_RESERVE_DIAGNOSIS_INVENTORY.json`):
     - eActros `casa_agadir`/`casa_marrakech` @ SOC 0.5 + Benguerir: reopt @ 15% reserve INFEASIBLE for q=2 and q=1; fixed 10% itinerary replay fails with `tractor_soc_floor` (Agadir fail arc `4cdd8ccfa29a6839`).
     - Volvo `casa_agadir` @ SOC 0.8 + Benguerir: reopt @ 15% OPTIMAL/served for both q=2 (min_soc≈0.177) and q=1 (min_soc≈0.164); fixed itinerary still fails `tractor_soc_floor` on `4cdd...` — reopt path required.
     - Volvo `marrakech_agadir` @ SOC 0.8 I0: reopt @ 15% INFEASIBLE for q=2 and q=1; fixed replay `tractor_soc_floor`.
     - Historical R-T34 “only Volvo success at 15%” pattern preserved under this 5.3t q-grid; q=1 does not rescue eActros stressed keys.
Independent checks and treatment assertions:
  - Inventory frozen before solving; expansion optional and not required for S6 acceptance.
  - Fixed-itinerary replay is a distinct witness from reoptimization.
  - Negatives retained (32/40 reopt infeasible; 10/18 replay fails; 6/8 reserve reopts infeasible; all fixed 15% replays fail).
  - No coverage-based terrain choice; MA30/MA90 are matched processing variants only.
Changed/withdrawn historical claims:
  - None withdrawn. Terrain robustness remains conditional on tested profiles and restricted model.
Remaining issues, limitations and why:
  - Optional expansion 12-cell Marrakech–Agadir ladder not executed (predeclared optional; primary panel sufficient for S6-01/02).
  - Many bounds keys are `partial_or_unresolved` because historical multi-site installed labels do not perfectly align with installed-deduped Step-6 cells, and not every physical key has all three terrains in one concatenated series.
  - No national extrapolation claimed.
Artifacts (CSV/JSON/traces/figures/reports):
  - `step6/STEP6_SCREENING_136KEYS.csv`
  - `step6/STEP6_SCREENING_SUMMARY.json`
  - `step6/STEP6_MATCHED_PANEL_INVENTORY.csv`
  - `step6/STEP6_FIXED_ITINERARY_REPLAY_INVENTORY.csv`
  - `step6/STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv`
  - `step6/STEP6_MATCHED_TERRAIN_REOPT.csv`
  - `step6/STEP6_RESERVE_DIAGNOSIS_INVENTORY.json`
  - `step6/STEP6_RESERVE_FIRST_FAILURE.csv`
  - `step6/STEP6_ROBUSTNESS_BOUNDS.csv`
  - `step6/STEP6_ROBUSTNESS_BOUNDS.json`
  - `step6/traces/` (matched reopt + reserve traces)
  - `scripts/final_evidence/stepwise_step6_matched_terrain_and_reserve.py`
Next step and prerequisites:
  - STOP. Do not start Step 7 until explicitly requested.
  - Step 7 prerequisites: Step-6 checkpoint PASSED; freeze matched-terrain/reserve artifacts above.
