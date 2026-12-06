# Step 8 — Reconcile authoritative numerical evidence and infrastructure alternatives
State: PASSED
Baseline and current commit:
  - Prior Step-5 HEAD `5fb6681` (Steps 6–8 artifacts uncommitted at write time).
Requirements completed (IDs):
  - S8-01: PASSED
  - S8-02: PASSED
  - S8-03: PASSED
  - S8-04: PASSED
  - S8-05: PASSED
  - S8-06: PASSED
Implementation changes and changed files:
  - Added `scripts/final_evidence/stepwise_step8_reconcile_evidence.py`
  - Artifacts under `results/.../referee_2026_12_03_stepwise/step8/`
  - Successor tables: `R-T02b_*`, `R-T43b_merged_thermal_adverse_step8.csv`, `R-T27e_*_step8.csv`
Tests / experiments executed:
  - `python .../stepwise_step8_reconcile_evidence.py analytical` (decision, claims, merge)
  - `... certify` — 97 distinct served keys
  - `... infeas` — 39 distinct INFEASIBLE keys
  - `... volvo` — 56 labeled / 34 distinct (28 I2 reuse + 28 Settat reopt)
Key numerical findings:
  1. Certificate decision (S8-01): Pin R-T37 (224/136). Full 136 rerun NOT triggered. Served witnesses revalidated; INFEASIBLE keys re-solved under conservative dominance.
  2. Served certification (S8-02): **97/97** `cert_pass` / `replay_ok`; **0** nesting regressions I_k→I_{k+1}.
  3. Infeasible recert (S8-01b): **39/39** remain `INFEASIBLE` / `restricted_discrete_infeasible` (0 flips). Volvo common-80 I3 exclusions: `agadir_casa`, `casa_tangier`, `tangier_casa` — mechanism `restricted_discrete_infeasible`; energy_status SKIPPED (not energy-only claims).
  4. Volvo Settat vs Benguerir matched ts=2 (S8-03):
     - stressed_mixed: Benguerir **8/14** vs Settat **9/14**
     - common_soc_80: Benguerir **11/14** vs Settat **10/14**
     - SOC-dependent preference pattern persists under corrected 2-min protocol (not predetermined).
     - Jointly served pairs: 18; unlocked_by_settat: 1; lost_by_settat: 1; paired deltas only on joint serves.
     - eActros singleton Settat escalate kept **separate** (R-T04).
  5. Claims (S8-04): Withdrawn unsupported global cardinality / investment-selection claims; 512-subset campaign not launched; CAPEX vs per-trip separated.
  6. Merges (S8-05/06): Thermal/adverse merged (27 canonical rows); LIMIT/payload-SOC merged (11); direction-blind unlocks regenerated with national-effect caveat (2 unlocks).
Independent checks:
  - Negatives retained (all 39 infeasibles; Volvo exclusions).
  - No mixing of 5-min / terrain / weather into 14-OD primary coverage denominators.
Changed/withdrawn claims:
  - Global best-at-cardinality and cost-effective investment selection withdrawn as unsupported.
  - eActros Settat escalate ≠ Volvo two-site reversal (separated).
Remaining issues / limitations:
  - Steps 6–8 working-tree artifacts may still be uncommitted.
  - Historical 5-min Volvo summary (10 vs 9 common80) differs slightly from corrected 2-min (11 vs 10); both documented.
Artifacts:
  - `step8/STEP8_CERTIFICATE_DECISION.json`
  - `step8/STEP8_SERVED_KEY_CERTIFICATION.csv`, `STEP8_CERTIFY_SUMMARY.json`, `STEP8_NESTING_REGRESSIONS.csv`
  - `step8/STEP8_INFEASIBLE_REOPT_INVENTORY.csv`, `STEP8_INFEASIBLE_RECERT.csv`
  - `step8/STEP8_VOLVO_I3_EXCLUSION_MECHANISMS.json`
  - `step8/STEP8_VOLVO_SETTAT_BENGUERIR_MATCHED.csv`, `STEP8_VOLVO_MATCHED_PAIRED_DELTAS.csv`, `STEP8_VOLVO_MATCHED_REPORT.json`
  - `step8/STEP8_CLAIM_CORRECTIONS.csv`, `STEP8_MERGED_THERMAL_ADVERSE.csv`, `STEP8_MERGED_LIMIT_PAYLOAD_SOC.csv`, `STEP8_DIRECTION_BLIND_UNLOCKS.csv`
Next step and prerequisites:
  - **STOP.** Do not start Step 9 until explicitly requested.
