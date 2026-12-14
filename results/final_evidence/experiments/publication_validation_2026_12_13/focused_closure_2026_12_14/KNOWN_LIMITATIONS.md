# Known limitations (focused closure)

1. Pavement-validated grades unresolved.
2. Legal HGV public charging at ADM aires not confirmed.
3. FASTSim / Level A telemetry unavailable.
4. HOS-off demonstrated on one sentinel only (with one authorized escalation); not a full primary-panel sweep.
5. ts=1 thermal covers two predeclared hot off/on pairs only (not full respiration/derate factorial). Total mission TRU kWh was **not persisted** in the ts=1 export; recorded `E_refrig_kwh_trace=0.0` on hot-on rows must not be read as zero demand (see `g4_thermal/THERMAL_TS1_ENERGY_SEMANTICS.csv`).
6. Mixed-era descriptive F=97 / N=39 strata — common-protocol strictness for 7 unlocks, not all 97 positives re-prepared. Do not claim a fully identified common-protocol `U=0` universe by pooling mixed eras.
7. INFEASIBLE ≠ physical impossibility / dual certificate. Residual termination label `infeasible_frontier_exhausted` is often wrapper-derived from INFEASIBLE status.
8. HOS-off escalation exact historical CLI argv UNAVAILABLE; OPTIMAL escalation + failed full-model replay preserved. Not mission-level infeasibility.
9. paper/ not synchronized by the agent.

Updated after necessary remainder: FC solves=6, overall=84/119. Freeze housekeeping: 0 new campaign solves.
