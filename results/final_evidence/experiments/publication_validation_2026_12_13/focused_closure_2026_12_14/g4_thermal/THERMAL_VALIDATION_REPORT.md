# Thermal validation (FC4)

**Git:** `9eeb55c761e0a9943356f127f7db5f0df186961c`  
**New solves this package:** 0 (reuse R-T17 / R-T43b)

## Findings
- Cool R-T17 matched off/on pairs: 3; feasibility reversals: **0**.
- Hot / respiration treatments inventoried from R-T43b for the three predeclared cases.
- Combined adverse rows include charge-power derating (0.85) — **not** isolatable as refrigeration-only.
- Primary panel respiration = 0 W; 234.8415 W in corrected treatments is thermal heat load, not electrical TRU input.
- Off is a counterfactual, not acceptable cold-chain policy.
- No refrigeration-driven feasibility reversal claimed.
- Finer-grid (ts=1) not forced in this pass; reserved if remaining budget after higher-priority gates.

## Referee answer (R08)
Modeled cool TRU energy is small (e.g. ~0.3 / ~0.8 kWh on eActros cool controls). Hot schedule
shows ~2 min charge increments under inventory — on the order of one 2-min quantum — without
binary feasibility flips on the audited served records. Dynamic cargo-temperature / ATP
compliance is **not** claimed.
