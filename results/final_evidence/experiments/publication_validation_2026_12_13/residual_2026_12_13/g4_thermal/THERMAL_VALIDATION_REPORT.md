# Thermal residual analysis

Reuse-first. **No new thermal solves.**

## Cool (R-T17)
Matched refrigeration off vs on under cool weather. eActros pairs remain OPTIMAL both ways;
TRU energy ~0.297 kWh (casa_marrakech) and ~0.819 kWh (casa_agadir). **No feasibility reversal.**
`off` is a counterfactual, not a valid refrigerated transport policy.

## Hot / respiration (R-T43b)
Authoritative merged hot/adverse family retained. Treatments inventoried in
`THERMAL_R43B_TREATMENT_INVENTORY.csv`. Do not merge stale pre-fingerprint cells as current.
Combined-adverse eActros cells remain OPTIMAL under declared treatments — refrigeration stress
does not produce a forced reversal in these records.

## Limitation
Not a calibrated TRU model; Bank et al. (2025) is a literature starting point only.
