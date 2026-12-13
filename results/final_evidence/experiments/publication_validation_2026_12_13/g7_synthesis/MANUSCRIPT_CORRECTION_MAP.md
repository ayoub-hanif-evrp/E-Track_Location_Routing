# Manuscript correction map (paper/ untouched)

Read-only inspection of `paper/manuscript.tex`. Do not treat the draft as current evidence.

| Anchor | Stale or risky claim | Corrected evidence level | PV exhibit |
|---|---|---|---|
| RQ1 payload/SOC thresholds as primary question | Primary Path A evidence is directional charging accessibility + departure energy + model uncertainty, not a payload-threshold paper | Recast RQs per spec §8.1; payload envelope is sensitivity (`R-T28c`) | PV_Fig_infra_ladder; R-T28c |
| Any 36/36 B2 language if present | Current B2 is **38/38** | Software verification, not physical validation | B2_BENCHMARK_SUMMARY |
| Pooled 224-row coverage as a sample | 88 duplicated scenario rows; 136 keys; 3 stressed ODs only at 50% | Report both 56-row and 34-key I-ladders | COVERAGE_RECOUNT.csv |
| Historical infeasible as current proof | R4 lacked terrain/weather identity | Now 39 current_restricted_infeasible (frozen protocol) plus B3 97 witnesses | NEGATIVE_CERTIFICATION; COVERAGE_BOUNDS |
| Necessary charger without pair | Unlock needs current negative + verified positive | 7/7 pairs at declared-model level | INFRA_UNLOCKS_CURRENT_PAIRED |
| Agadir as real-road impossibility | DEM peak-power sensitivity | UNRESOLVED_PAVEMENT_GRADE | ROAD_GRADE_VALIDATION_REPORT |
| Refrigeration as novelty without effect | Cool TRU 0.297/0.819 kWh, no reversal; respiration 0 W on primary panel | Approximate electrical load; off is counterfactual | THERMAL_MATCHED_PAIRS |
| Field validation / FASTSim | Not obtained / not run | Levels A/B unavailable; C plausibility only | EXTERNAL_VALIDITY_REPORT |
| Global placement / CAPEX / national coverage | Withdrawn / out of scope | Keep withdrawn | C19 C26 |

Author writes the manuscript. This map is not submission.
