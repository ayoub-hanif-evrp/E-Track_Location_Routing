# E-Track Morocco e-truck routing — final publication results

**Scope:** Restricted finite-model operational scenario study (constructed ODs, hypothetical chargers).  
**Evidence era:** Frozen `results/final_evidence/` panel R-T37 and focused-closure supplements.  
**Generated:** 2026-12-14 14:41 UTC — commit `cc0adaa10ac715adb61861e5ada5496efff475fa` (placeholder if unknown).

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

| vehicle_key | usable_kwh_panel | installed_kwh_panel | usable_kwh_yaml | continuous_power_kw | peak_power_kw | config_path | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| eactros_600 | 600 | 600 | 600 | 400 | 600 | configs\vehicles\eactros_600.yaml | Parameter-pack comparison; not brand ranking |
| volvo_475 | 475 | 474 | 475 | 400 | 400 | configs\vehicles\volvo_fh_electric_4x2_540kwh.yaml | Parameter-pack comparison; not brand ranking |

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

### Table T05 — Directional feasibility at 80% SOC (I3; panel ODs only)

| vehicle_key | forward_od | reverse_od | forward_served_80 | reverse_served_80 |
| --- | --- | --- | --- | --- |
| eactros_600 | casa_agadir | agadir_casa | True | True |
| volvo_475 | casa_agadir | agadir_casa | True | False |
| eactros_600 | casa_marrakech | marrakech_casa | True | True |
| volvo_475 | casa_marrakech | marrakech_casa | True | True |
| eactros_600 | casa_tangier | tangier_casa | True | True |
| volvo_475 | casa_tangier | tangier_casa | False | False |
| eactros_600 | marrakech_agadir | agadir_marrakech | True | True |
| volvo_475 | marrakech_agadir | agadir_marrakech | True | True |
| eactros_600 | rabat_tangier | tangier_rabat | True | True |
| volvo_475 | rabat_tangier | tangier_rabat | True | True |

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

### Table T07 — Witness and negative strata

| stratum | n | denominator |
| --- | --- | --- |
| B3 verified_feasible_witness | 97 | 97 |
| Residual G1 admitted negatives | 39 | 39 |
| optimality_proven_current (panel) | 0 | n/a |
| Descriptive panel served keys | 97 | 136 |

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

### Table T10 — Primary thermal inventories (excerpt)

| vehicle_key | od_id | soc_frac | refrigeration_on | charge_min_phys | E_refrig_kwh_trace | operationally_served | weather_id | respiration_w | charge_power_derate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| eactros_600 | casa_marrakech | 0.5 | False | 16 | 0 | True |  |  |  |
| eactros_600 | casa_marrakech | 0.5 | True | 16 | 0.297 | True |  |  |  |
| eactros_600 | casa_agadir | 0.5 | False | 64 | 0 | True |  |  |  |
| eactros_600 | casa_agadir | 0.5 | True | 64 | 0.819 | True |  |  |  |
| volvo_475 | casa_marrakech | 0.5 | False |  | 0 | False |  |  |  |
| volvo_475 | casa_marrakech | 0.5 | True |  | 0 | False |  |  |  |
| eactros_600 | casa_agadir | 0.5 | True | 70 |  | True | hot | 235 | 0.85 |
| eactros_600 | casa_marrakech | 0.5 | True | 20 |  | True | hot | 235 | 0.85 |
| volvo_475 | casa_agadir | 0.8 | True | 48 |  | True | hot | 0 |  |
| volvo_475 | casa_agadir | 0.8 | True | 48 |  | True | hot | 235 |  |
| eactros_600 | casa_marrakech | 0.5 | True | 18 |  | True | hot | 235 |  |
| eactros_600 | casa_agadir | 0.5 | True | 60 |  | True | hot | 235 |  |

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

## 10. Claims and limitations

### Table T13 — Claim readiness (excerpt)

| claim_id | classification | scenario_denominator | requirement_id | final_status | residual_limitation_or_note |
| --- | --- | --- | --- | --- | --- |
| C01 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 14 ODs x 2 vehicles x 2 SOC scenarios x 4 configs; 224 rows / 136 keys |  |  |  |
| C02 | VERIFIED_PHYSICAL_WITNESS | 97 served keys of 136 |  |  |  |
| C03 | SUPPORTED_WITHIN_RESTRICTED_MODEL | 39 infeasible keys of 136 |  |  |  |
| C04 | CONDITIONAL_SENSITIVITY | 40 matched cells: 8 OPTIMAL / 32 INFEASIBLE (all 8 optima on casa_marrakech) |  |  |  |
| C05 | CONDITIONAL_SENSITIVITY | 14 ODs; D1 18 conservative keys; 2 hypothetical sites |  |  |  |
| C06 | CONDITIONAL_SENSITIVITY | 2 unlocks |  |  |  |
| C07 | CONDITIONAL_SENSITIVITY | 2 directions x 2 terrain variants |  |  |  |
| C08 | CONDITIONAL_SENSITIVITY | 20 physical keys (40-cell MA30/MA90 inventory); separate three-profile stored alignment |  |  |  |
|  |  |  | S1-01 | PASSED |  |
|  |  |  | S1-02 | PASSED |  |
|  |  |  | S1-03 | PASSED |  |
|  |  |  | S1-04 | PASSED |  |
|  |  |  | S1-05 | PASSED |  |
|  |  |  | S1-06 | PASSED | Implementation in tables is Step 4 |
|  |  |  | S1-07 | PASSED |  |
|  |  |  | S1-08 | PASSED |  |

---

## Provenance

Machine-readable source map: [TABLE_FIGURE_SOURCES.csv](TABLE_FIGURE_SOURCES.csv).  
Central ledgers: `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FINAL_REFEREE_RESOLUTION_MATRIX.csv`.


_All key regression expectations matched derived values._
