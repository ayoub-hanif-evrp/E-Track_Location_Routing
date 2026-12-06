# Step 7 — Strengthen physical and geographical evidence (bounded)
State: PASSED
Baseline and current commit:
  - Prior Step-5 HEAD `5fb6681` (Step-6 artifacts still uncommitted at write time).
  - Step-7 script/artifacts produced under that working tree.
Requirements completed (IDs):
  - S7-01: PASSED
  - S7-02: PASSED
  - S7-03: PASSED
  - S7-04: PASSED
  - S7-05: PASSED
  - S7-06: PASSED (hourly = input sensitivity; no time-dependent reopt)
  - S7-07: PASSED
  - S7-08: PASSED
  - S7-09: PASSED (10/30 new opt cells)
Implementation changes and changed files:
  - Added `scripts/final_evidence/stepwise_step7_physical_geo.py`
    - phases: inventory, provenance, benchmarks, charging, thermal, weather, access, cf, speed
    - speed treatment: segment-policy cruise cap + peak-power adapt (not cruise_mps alone)
  - Artifacts under `results/.../referee_2026_12_03_stepwise/step7/`
  - Successor table: `tables/results/R-T30b_parameter_provenance_step7.csv`
Tests actually executed (commands):
  - `python scripts/final_evidence/stepwise_step7_physical_geo.py analytical`
  - `... cf`
  - `... speed` (re-run after non-binding cruise_mps diagnosis)
Experiments actually executed:
  - Predeclared inventory: **10 new optimization cells** (budget cap 30).
  - EXP-S7-02 CF equal controls: 6/6 OPTIMAL served.
  - EXP-S7-03 speed 70/90: 4/4 OPTIMAL served.
  - Analytical reuse: R-T15/16/21/23/23b/36/39/41/43, M1 weather assignment, D-T graph/HGV audits, Step-5 power diagnostics.
Key numerical findings:
  1. Provenance (S7-01): R-T30 successor distinguishes manufacturer / literature / assumed / unverified; confirms installed≠usable (621/600; 540/475); Volvo peak=continuous 400 kW assumed; eActros regen 600 kW assumed; 5.3 t scenario ~25 t GCM class ≠ 40 t tour vehicle.
  2. Benchmarks (S7-02): No matched field telemetry/TRU logs; Daimler 1.03 kWh/km @40 t retained as order-of-magnitude only; no calibration claim.
  3. Battery CF (S7-03): On both `casa_marrakech` and `casa_agadir`, equal absolute init 380 kWh ⇒ CF dispatchable 320 kWh vs Volvo 332.5 kWh at 10% reserve (equal init ≠ equal dispatchable). All six controls served. Non-OEM pack labeled.
  4. Power envelope: reused Step-5 bounded peak-power / speed-adapt diagnostics (no new motor-cap cells).
  5. Charging (S7-04): R-T23b continuous minutes + avg power reconciled; 20–80% envelope not labeled measured OEM curve; R-T36 0.85 derate preserved; queue/dwell not required.
  6. Thermal (S7-05): UC Davis recompute midpoint 7.5 → **234.8415 W** @5.3 t; 443.10 W @10 t; 664.65 W @15 t. Heat≠electric (÷COP). R-T43 hot_tx pairs reused; Bank et al. = benchmark not validation; off=0 counterfactual.
  7. Weather (S7-06): Expanded ERA5 hashes + segment assignment audit preserved; hourly ToD input sensitivity for predeclared hot afternoon (15 Jul 12–15 UTC) and cool morning (15 Jan 06–09 UTC). Hourly mission reopt not executed (needs time-dependent energy tables). Baseline remains cool pilot + stored terrain.
  8. Speed (S7-07): Segment-policy caps binding. `casa_agadir` eActros s80: 70 km/h drive 385.6 min / obj 46722 vs 90 km/h drive 339.7 min / obj 47902; both served. `casa_marrakech` mostly power-limited (231.9 vs 229.0 min).
  9. Access/dataset (S7-08): Stage counts reconciled; HGV audit 58,157 edges / ~3964 directed km; unknown≠legally confirmed; no verified candidate → confirmed-only sensitivity not run; 5.3 t not national typical traffic.
Independent checks:
  - Negatives/limitations retained (no matched calibration; hourly reopt deferred; no ADM confirmation).
  - Budget 10 ≤ 30; deferred optional stress/charging/hourly-reopt documented in reuse ledger.
Changed/withdrawn claims:
  - None withdrawn. Physical claims remain conditional on engineering assumptions and restricted model.
Remaining issues / limitations:
  - Time-dependent hourly mission tables not in production solver.
  - Thermal isolation from R-T43 is reoptimized pairs, not identical fixed-trace geometry for every vehicle/OD.
  - Step-6 artifacts may still be uncommitted alongside Step-7.
Artifacts:
  - `step7/STEP7_NEW_OPT_INVENTORY.csv`, `STEP7_REUSE_LEDGER.json`, `STEP7_INVENTORY_SUMMARY.json`
  - `step7/STEP7_PARAMETER_PROVENANCE.csv` (+ `R-T30b_...`)
  - `step7/STEP7_EXTERNAL_SEARCH_LOG.csv`, `STEP7_BENCHMARK_PLAUSIBILITY.csv`
  - `step7/STEP7_CHARGING_RECONCILIATION.csv`, `STEP7_CHARGING_REPORT.json`
  - `step7/STEP7_RESPIRATION_RECHECK.csv`, `STEP7_THERMAL_ISOLATION.csv`, `STEP7_THERMAL_REPORT.json`
  - `step7/STEP7_WEATHER_*`, `STEP7_HOURLY_WEATHER_INPUT_SENSITIVITY.csv`
  - `step7/STEP7_DATASET_*`, `STEP7_ADM_OPERATOR_SEARCH.csv`, `STEP7_OD_CARGO_CONTEXT.csv`
  - `step7/STEP7_BATTERY_CF_EQUAL_CONTROLS.csv`, `STEP7_SPEED_POLICY.csv`, `step7/traces/`
Next step and prerequisites:
  - **STOP.** Do not start Step 8 until explicitly requested.
  - Step 8 needs Steps 1–7 findings frozen; distinguish historical vs corrected protocol.
