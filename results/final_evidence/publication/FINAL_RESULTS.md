# E-Track Morocco e-truck routing — final publication results

**Scope:** Restricted finite-model operational scenario study (constructed ODs, hypothetical chargers).  
**Evidence era:** Frozen `results/final_evidence/` panel R-T37 and focused-closure supplements.  
**Generated:** 2026-12-14 15:33 UTC — commit `516d9250b7a3c55b7d490054f1ddec0b7f1b705a` (placeholder if unknown).

---

## 1. Experimental design

### Table T01 — Study scope

| quantity | value | note |
| --- | --- | --- |
| Directed headline ODs | 14 (see D-T03) | results\final_evidence\tables\dataset\D-T03_od_inventory_headline14.csv |
| Panel policy rows | 224 | R-T37 |
| Distinct physical keys | 136 | vehicle×OD×SOC×payload×I |
| Payload (t) | 5.3 | matched |
| Reserve SOC | 0.1 | 10% of usable |
| Energy quantum q (kWh) | 2 |  |
| Time step (min) | 2 |  |
| Weather (primary panel) | cool |  |
| Terrain | stored pilot profiles | not surveyed pavement |
| Stressed SOC policy | 50% on ODs: casa_agadir, casa_marrakech, marrakech_agadir | soc_scenario=stressed_mixed |
| Infrastructure ladder | I0 (none) → I1 (y_benguerir_ca) → I2 (y_benguerir_ca,y_larache_rt) → I3 (y_benguerir_ac,y_benguerir_ca,y_larache_rt) | I0–I3 |
| Motorway graph nodes | 58002 | D-T02 |
| Expanded graph nodes | 391653 | D-T02 |
| Decision graph | 198 nodes / 293 arcs | D-T02 |

*Source: R-T37, D-T02, D-T03; policy row = vehicle×OD×soc_scenario×infra; physical key adds numeric SOC and payload.*

![F01 Study area and OD context](figures/F01_study_area_od_map.png)

*Figure F01 — Validated study-area graphic (hypothetical charger sites not field installations).*

## 2. Vehicles

### Table T02 — Parameter packs

| vehicle_key | nominal_installed_kwh | usable_kwh | effective_discrete_kwh | continuous_power_kw | peak_power_kw | config_path |
| --- | --- | --- | --- | --- | --- | --- |
| eactros_600 | 621 | 600 | 600 | 400 | 600 | configs\vehicles\eactros_600.yaml |
| volvo_475 | 540 | 475 | 474 | 400 | 400 | configs\vehicles\volvo_fh_electric_4x2_540kwh.yaml |

*Nominal installed = manufacturer declared pack (YAML). Usable = declared usable energy. Effective discrete = panel `E_truck_cap_kwh` in the restricted model (eActros 621/600/600; Volvo 540/475/474). Parameter-pack comparison, not brand ranking.*

## 3. Coverage

### Table T03 — Infrastructure ladder (I0–I3)

| infra_tag | n_policy_rows_served | denom_policy_rows | n_distinct_keys_served | denom_distinct_keys | installed_ids | policy_pct | key_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| I0 | 36 | 56 | 20 | 34 |  | 64.3 | 58.8 |
| I1 | 40 | 56 | 24 | 34 | y_benguerir_ca | 71.4 | 70.6 |
| I2 | 44 | 56 | 26 | 34 | y_benguerir_ca,y_larache_rt | 78.6 | 76.5 |
| I3 | 46 | 56 | 27 | 34 | y_benguerir_ac,y_benguerir_ca,y_larache_rt | 82.1 | 79.4 |

Aggregate served: **166** / 224 policy rows and **97** / 136 distinct physical keys (panel-wide). I0→I3 gains: **17.9 pp** (policy rows) and **20.6 pp** (distinct keys).

![F02 Coverage ladder](figures/F02_coverage_ladder.png)

### Table T04 — Vehicle × SOC policy × infrastructure (ODs served of 14)

| vehicle_key | soc_scenario | infra_config_id | infra_tag | n_ods_served | n_od_denominator |
| --- | --- | --- | --- | --- | --- |
| eactros_600 | common_soc_80 | I0_none | I0 | 11 | 14 |
| eactros_600 | common_soc_80 | I1_benguerir_ca | I1 | 12 | 14 |
| eactros_600 | common_soc_80 | I2_benguerir_larache | I2 | 13 | 14 |
| eactros_600 | common_soc_80 | I3_benguerir_ca_larache_benguerir_ac | I3 | 14 | 14 |
| eactros_600 | stressed_mixed | I0_none | I0 | 9 | 14 |
| eactros_600 | stressed_mixed | I1_benguerir_ca | I1 | 11 | 14 |
| eactros_600 | stressed_mixed | I2_benguerir_larache | I2 | 12 | 14 |
| eactros_600 | stressed_mixed | I3_benguerir_ca_larache_benguerir_ac | I3 | 13 | 14 |
| volvo_475 | common_soc_80 | I0_none | I0 | 9 | 14 |
| volvo_475 | common_soc_80 | I1_benguerir_ca | I1 | 10 | 14 |
| volvo_475 | common_soc_80 | I2_benguerir_larache | I2 | 11 | 14 |
| volvo_475 | common_soc_80 | I3_benguerir_ca_larache_benguerir_ac | I3 | 11 | 14 |
| volvo_475 | stressed_mixed | I0_none | I0 | 7 | 14 |
| volvo_475 | stressed_mixed | I1_benguerir_ca | I1 | 7 | 14 |
| volvo_475 | stressed_mixed | I2_benguerir_larache | I2 | 8 | 14 |
| volvo_475 | stressed_mixed | I3_benguerir_ca_larache_benguerir_ac | I3 | 8 | 14 |

![F03 Vehicle dispatch coverage](figures/F03_vehicle_soc_coverage.png)

### Table T05 — Directional feasibility at 80% SOC (I3; all seven bidirectional pairs)

| vehicle_key | forward_od | reverse_od | forward_served_80 | reverse_served_80 |
| --- | --- | --- | --- | --- |
| eactros_600 | casa_agadir | agadir_casa | True | True |
| volvo_475 | casa_agadir | agadir_casa | True | False |
| eactros_600 | casa_marrakech | marrakech_casa | True | True |
| volvo_475 | casa_marrakech | marrakech_casa | True | True |
| eactros_600 | casa_rabat | rabat_casa | True | True |
| volvo_475 | casa_rabat | rabat_casa | True | True |
| eactros_600 | casa_tangier | tangier_casa | True | True |
| volvo_475 | casa_tangier | tangier_casa | False | False |
| eactros_600 | fes_rabat | rabat_fes | True | True |
| volvo_475 | fes_rabat | rabat_fes | True | True |
| eactros_600 | marrakech_agadir | agadir_marrakech | True | True |
| volvo_475 | marrakech_agadir | agadir_marrakech | True | True |
| eactros_600 | rabat_tangier | tangier_rabat | True | True |
| volvo_475 | rabat_tangier | tangier_rabat | True | True |

*Seven reciprocal OD pairs × two vehicle packs = 14 rows; panel ODs n=14.*

Paired stressed-OD dispatch (50%→80%) summary:

| estimand | unlock_by_raising_soc | both_served | neither_served | regression_raise_soc |
| --- | --- | --- | --- | --- |
| within_OD_paired_50_to_80 | 16 | 6 | 2 | 0 |

![F04 Feasibility heatmap (80% SOC)](figures/F04_feasibility_heatmap.png)

## 4. Strict infrastructure unlocks

### Table T06 — Seven strict common-protocol unlocks

| pair_id | vehicle_key | od_id | soc_frac | pred_infra | succ_infra | delta_site | claim_level | succ_replay_min_soc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U1 | eactros_600 | casa_agadir | 0.5 | I0 | I1 | y_benguerir_ca | STRICT_INFRA_UNLOCK | 0.118 |
| U2 | eactros_600 | casa_agadir | 0.8 | I0 | I1 | y_benguerir_ca | STRICT_INFRA_UNLOCK | 0.12 |
| U3 | eactros_600 | casa_marrakech | 0.5 | I0 | I1 | y_benguerir_ca | STRICT_INFRA_UNLOCK | 0.115 |
| U4 | volvo_475 | casa_agadir | 0.8 | I0 | I1 | y_benguerir_ca | STRICT_INFRA_UNLOCK | 0.127 |
| U5 | eactros_600 | casa_tangier | 0.8 | I1 | I2 | y_larache_rt | STRICT_INFRA_UNLOCK | 0.128 |
| U6 | volvo_475 | rabat_tangier | 0.8 | I1 | I2 | y_larache_rt | STRICT_INFRA_UNLOCK | 0.132 |
| U7 | eactros_600 | agadir_casa | 0.8 | I2 | I3 | y_benguerir_ac | STRICT_INFRA_UNLOCK | 0.113 |

![F05 Strict unlocks](figures/F05_strict_unlocks.png)

## 5. Certification

### Table T07 — Witness, oracle and negative strata

| stratum | n | denominator | interpretation |
| --- | --- | --- | --- |
| B3 verified_feasible_witness | 97 | 97 | physical witnesses; not optimality proofs |
| B3 hos_audit_ok_current | 97 | 97 | independent HOS clocks on served witnesses |
| B2 nonlinear-charging oracle AGREE | 38 | 38 | oracle agreement on taper/constant benchmark cases |
| Residual G1 admitted negatives | 39 | 39 | restricted-model INFEASIBLE; not road impossibility |
| optimality_proven_current (panel) | 0 | n/a | no fresh primary-panel optimum proofs |
| Descriptive panel served keys | 97 | 136 | coverage description; mixed-era with residual N |

*Feasible witnesses ≠ optimality proofs. B3 verifies physical/HOS replay of served keys; B2 is the nonlinear-charging oracle agreement stratum; residual G1 negatives are restricted-model INFEASIBLE certificates (not road impossibility). Fresh primary-panel optimum proofs remain 0.*

## 6. Reserve margins

### Table T08 — Unique served-key reserve margins

| bin | n_unique_keys |
| --- | --- |
| <2 pp | 10 |
| [2,5) pp | 11 |
| >=5 pp | 76 |
| total unique served | 97 |

![F06 Reserve margin distribution](figures/F06_reserve_margins.png)

## 7. Terrain

### Table T09 — Matched terrain reoptimization vs fixed replay

| outcome_cell | n_cells |
| --- | --- |
| both_served | 3 |
| ma90_only | 2 |
| neither | 15 |

Fixed-itinerary replay: 8 pass / 18 cells (10 fail).

![F07 Terrain sensitivity](figures/F07_terrain_sensitivity.png)

## 8. Refrigeration and thermal

### Table T10 — Refrigeration and adverse treatments

| source | vehicle_key | od_id | soc_frac | weather_id | treatment_label | refrigeration_on | respiration_w_thermal | charge_power_derate | charge_min_phys | E_refrig_kwh | energy_note | operationally_served | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-T17 | eactros_600 | casa_agadir | 0.5 | cool | cool_off | False | 0 |  | 64 | 0 | off_explicit_zero | True | OPTIMAL |
| R-T17 | eactros_600 | casa_agadir | 0.5 | cool | cool_on | True | 0 |  | 64 | 0.819 | trace_reported | True | OPTIMAL |
| R-T17 | eactros_600 | casa_marrakech | 0.5 | cool | cool_off | False | 0 |  | 16 | 0 | off_explicit_zero | True | OPTIMAL |
| R-T17 | eactros_600 | casa_marrakech | 0.5 | cool | cool_on | True | 0 |  | 16 | 0.297 | trace_reported | True | OPTIMAL |
| R-T17 | volvo_475 | casa_marrakech | 0.5 | cool | cool_off | False | 0 |  |  | 0 | off_explicit_zero | False | INFEASIBLE |
| R-T17 | volvo_475 | casa_marrakech | 0.5 | cool | cool_on | True | 0 |  |  | 0 | trace_reported | False | INFEASIBLE |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | combined_adverse | True | 235 | 0.85 | 70 |  | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | True | OPTIMAL |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | hot_off | False | 0 |  | 58 | 0 | off_explicit_zero | True | OPTIMAL |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | hot_tx_on | True | 0 |  | 60 |  | NA_NOT_PERSISTED_total_TRU | True | OPTIMAL |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | hot_tx_resp | True | 235 |  | 60 |  | NA_NOT_PERSISTED_total_TRU | True | OPTIMAL |
| R-T43b | eactros_600 | casa_agadir | 0.5 | warm | warm_adverse_on | True |  |  | 0 |  | NA_NOT_PERSISTED_total_TRU | False | OPTIMAL |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | combined_adverse | True | 235 | 0.85 | 20 |  | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | True | OPTIMAL |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_off | False | 0 |  | 16 | 0 | off_explicit_zero | True | OPTIMAL |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_tx_on | True | 0 |  | 18 |  | NA_NOT_PERSISTED_total_TRU | True | OPTIMAL |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_tx_resp | True | 235 |  | 18 |  | NA_NOT_PERSISTED_total_TRU | True | OPTIMAL |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_tx_resp | True | 235 |  | 18 |  | NA_NOT_PERSISTED_total_TRU | True | OPTIMAL |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | warm | warm_adverse_on | True |  |  | 0 |  | NA_NOT_PERSISTED_total_TRU | False | OPTIMAL |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | combined_adverse | True | 235 | 0.85 | 58 |  | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | True | OPTIMAL |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | hot_off | False | 0 |  | 46 | 0 | off_explicit_zero | True | OPTIMAL |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | hot_tx_on | True | 0 |  | 48 |  | NA_NOT_PERSISTED_total_TRU | True | OPTIMAL |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | hot_tx_resp | True | 235 |  | 48 |  | NA_NOT_PERSISTED_total_TRU | True | OPTIMAL |
| R-T43b | volvo_475 | casa_agadir | 0.8 | warm | warm_adverse_on | True |  |  | 0 |  | NA_NOT_PERSISTED_total_TRU | False | OPTIMAL |
| R-T43b | volvo_475 | marrakech_agadir | 0.8 | hot | combined_adverse | True | 235 | 0.85 | 0 |  | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | True | OPTIMAL |

*Cool rows from R-T17 (trace E_refrig where present). Hot off/on/respiration and combined-adverse from R-T43b. Respiration is thermal W (234.8415 W when active), not electrical kWh. `charge_power_derate=0.85` is a separate charging-power treatment, not TRU energy. `NA_NOT_PERSISTED` means total mission TRU kWh was not stored — do not read as zero demand. No temperature/ATP claim.*

### Table T11 — Finer grid and HOS diagnostic

| case | vehicle_key | od_id | delta_min | persists_vs_ts2 | status | n_expansions | full_model_replay_verified | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ts1_hot_delta_charge_min | eactros_600 | casa_agadir | 2 | True |  |  |  |  |
| ts1_hot_delta_charge_min | volvo_475 | casa_agadir | 2 | True |  |  |  |  |
| HOS_off_search_counterfactual | eactros_600 | casa_marrakech |  |  | LIMIT_REACHED |  |  | Documented escalation procedure; not re-executed in freeze. See HOS_OFF_ESCALATION_PROCEDURE.md |
| HOS_off_search_counterfactual_escalation | eactros_600 | casa_marrakech |  |  | OPTIMAL | 4.43e+05 | 0 | Documented escalation procedure; not re-executed in freeze. See HOS_OFF_ESCALATION_PROCEDURE.md |

![F08 Thermal charge durations](figures/F08_thermal_charge.png)

## 9. Energy verification

### Table T12 — Independent analytical checks

| vehicle_key | case | kwh | kwh_per_km | ok | note |
| --- | --- | --- | --- | --- | --- |
| eactros_600 | flat_no_wind_1km | 1.16762 | 1.16762 | True | positive draw expected |
| eactros_600 | uphill_3pct_1km | 3.18262 | 3.18262 | True | uphill > flat |
| eactros_600 | downhill_3pct_1km | -0.839807 | -0.839807 | True | downhill less draw than flat (regen may apply) |
| eactros_600 | zero_speed | 0 |  | True | dt=0 at v=0; aux handled separately in stationary model |
| volvo_475 | flat_no_wind_1km | 1.17397 | 1.17397 | True | positive draw expected |
| volvo_475 | uphill_3pct_1km | 3.21622 | 3.21622 | True | uphill > flat |
| volvo_475 | downhill_3pct_1km | -0.852966 | -0.852966 | True | downhill less draw than flat (regen may apply) |
| volvo_475 | zero_speed | 0 |  | True | dt=0 at v=0; aux handled separately in stationary model |

![F09 Analytical energy](figures/F09_analytical_energy.png)

*Matched-equation analytical checks under declared inputs; not field-calibrated accuracy or FASTSim/telemetry validation.*

## 10. Payload envelope

![F10 Authoritative payload envelope](figures/F10_payload_envelope.png)

*Figure F10 — Maximum served payload (t) by OD and vehicle pack from R-T28c authoritative envelope under the restricted model. Scenario study only; not a national freight capacity forecast or warranty claim.*

## 11. Claims and limitations

### Table T13 — Current claim and reviewer dispositions

| record_type | id | classification_or_position | denominator_or_summary | note |
| --- | --- | --- | --- | --- |
| claim | C01 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 14 ODs x 2 vehicles x 2 SOC scenarios x 4 configs; 224 rows / 136 keys | Equally weighted constructed OD scenarios; not national coverage; hypothetical sites; not representa |
| claim | C02 | VERIFIED_PHYSICAL_WITNESS | 97 served keys of 136 | Certifies verified feasible witnesses under declared infra, not CURRENT_FINITE_MODEL_OPTIMUM; Step8  |
| claim | C03 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 39 infeasible keys of 136 | Restricted action set; not a physical impossibility proof; SKIPPED is not energy infeasibility |
| claim | C04 | CONDITIONAL_SENSITIVITY | 40 matched cells: 8 OPTIMAL / 32 INFEASIBLE (all 8 optima on casa_marrakech) | Terrain sensitivity is prominent; no independent road-elevation validation (C2 unresolved) |
| claim | C05 | CONDITIONAL_SENSITIVITY | 14 ODs; D1 18 conservative keys; 2 hypothetical sites | Small paired sample; hypothetical sites; not a siting recommendation; cost is feasible witness only |
| claim | C06 | CONDITIONAL_SENSITIVITY | 2 unlocks | Caveated; no national claim |
| claim | C07 | CONDITIONAL_SENSITIVITY | 2 directions x 2 terrain variants | DEM-based; child profile for 4cdd... is a parent slice (documented); not real-road impossibility |
| claim | C08 | CONDITIONAL_SENSITIVITY | 20 physical keys (40-cell MA30/MA90 inventory); separate three-profile stored alignment | Not national extrapolation; fixed-itinerary robustness distinct from reopt; C2 road-grade unresolved |
| claim | C09 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 4 keys x 2 q values | Only q=2 and q=1 tested; stressed keys not rescued by q=1 |
| claim | C10 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 97 unique served keys (166 scenario rows: 11 / 15 / 140) | Deterministic bins, not probabilities; unserved rows are null |
| claim | C11 | CONDITIONAL_SENSITIVITY | charging cases in R-T23b / R-T36 | The envelope is not a measured OEM curve; queues and dwell not modelled |
| claim | C12 | CONDITIONAL_SENSITIVITY | 2 ODs x 3 Step7 controls; D2 4 equal-dispatchable cells | Non-OEM pack; parameter packs are not universal brand rankings; solver OPTIMAL on these cells is not |
| claim | C13 | CONDITIONAL_SENSITIVITY | 4 cells | Sensitivity only; no legal speed-compliance claim |
| claim | C14 | CONDITIONAL_SENSITIVITY | single load level per payload | Bank et al. used as benchmark, not validation; no field calibration |
| claim | C15 | UNRESOLVED | 2 predeclared windows | Time-dependent mission solve not implemented; weather uncertainty limited |
| claim | C16 | SUPPORTED_WITHIN_RESTRICTED_MODEL | Step-3 counterexamples and carryover fixtures (31/31 agree); B2 nonlinear oracle 38/38 agree (T13 binding taper) | Exactness is scoped to the implemented action set; not unqualified continuous optimality |
| claim | C17 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 142 cases | Software equivalence on the oracle scope, not physical validation or universal HOS compliance |
| claim | C18 | WITHDRAWN | 224 rows | Legacy column documented, not used for claims |
| claim | C19 | WITHDRAWN | 0 campaign subsets evaluated | Would require a placement campaign not in scope |
| claim | C20 | WITHDRAWN | 3 withdrawn tables | Retained for transparency |
| claim | C21 | WITHDRAWN | R-T34 rows | Do not read the uncorrected pp column |
| claim | C22 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 224 rows | Energy-only evaluation is out of the primary claim |
| claim | C23 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 3 exclusions | Restricted model scope |
| claim | C24 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 391,653 nodes; 397,255 edges | Raw PBF absent from workspace; grade-scale harmonisation not re-audited in Step 10 |
| claim | C25 | UNRESOLVED | 0 field datasets | Plausibility checks are not calibration; engineering sensitivity ≠ matched field calibration |
| claim | C26 | WITHDRAWN | out of scope | Out of scope by design; not claimed |
| claim | C27 | UNRESOLVED | 58,157 HGV-audit edges; ~3964 directed km | Confirmed-only sensitivity not run; hypothetical installations only |
| claim | C28 | UNRESOLVED | 2 directions | Attempted acquisition recorded; not validated; no real-road physical impossibility claim |
| reviewer_objection | R01 | SUPPORTED_WITH_QUALIFICATION | Originality vs HDT routing/HOS literature | applied_conditional_contribution |
| reviewer_objection | R02 | SUPPORTED | Charger unlock confounded by input changes | 7/7 strict common-protocol |
| reviewer_objection | R03 | SUPPORTED_RESTRICTED_MODEL | Infeasible = timeout/stale | 39 INFEASIBLE no LIMIT; residual provenance complete |
| reviewer_objection | R04 | SUPPORTED_WITNESS_NOT_OPTIMUM | OPTIMAL implies proof | 97 witnesses; 0 fresh primary optima |
| reviewer_objection | R05 | SUPPORTED_DESIGN_COVERAGE | 224 not independent | 224→136 keys; strata denominators |
| reviewer_objection | R06 | SUPPORTED_WITH_QUALIFICATION | Vehicle comparison confounds packs | parameter-pack comparison; not brand superiority |
| reviewer_objection | R07 | UNRESOLVED_PHYSICAL | Terrain not measured grades | UNRESOLVED_PAVEMENT_GRADE |
| reviewer_objection | R08 | SUPPORTED_NULL_EFFECT | Refrigeration irrelevant/unrealistic | small/non-reversing under tested conditions |
| reviewer_objection | R09 | SUPPORTED_WITH_QUALIFICATION | Energy model validates itself | independent analytical vs internal vs Level C |
| reviewer_objection | R10 | DECLARED_MODEL_ONLY | Chargers/HOS fictional | hypothetical installations; modeled HOS clocks |
| reviewer_objection | R11 | SUPPORTED_SCOPE | Why 5.3 t / 14 ODs | scenario study; no national freight inference |
| reviewer_objection | R12 | SUPPORTED_WITH_QUALIFICATION | Discretization drives result | finite-grid + sensitivity; no continuous optimality |
| reviewer_objection | R13 | OUT_OF_SCOPE | Why not all subsets/costs/queues | nested ladder only; no optimal placement |
| reviewer_objection | R14 | SUPPORTED_WITH_QUALIFICATION | Robustness overstated | conditional sensitivity not robust opt |
| reviewer_objection | R15 | PENDING_AUTHOR_SYNC | Cannot reproduce / manuscript sync | computational reproducibility within scope; paper/ untouched |
| reviewer_objection | R16 | SUPPORTED_PROCESS | Hides limitations / cherry-picks | null/negative retained |

*Sources: `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv` and focused-closure `REVIEWER_OBJECTION_MATRIX.csv`. WITHDRAWN/UNRESOLVED rows are retained for audit; they are not current positive findings.*

---

## Provenance

Machine-readable source map: [TABLE_FIGURE_SOURCES.csv](TABLE_FIGURE_SOURCES.csv).  
Central ledgers: `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FINAL_REFEREE_RESOLUTION_MATRIX.csv`.  
Handover: [FINAL_HANDOVER.md](FINAL_HANDOVER.md).


_All key regression expectations matched derived values._
