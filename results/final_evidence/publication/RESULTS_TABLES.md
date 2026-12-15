# Results tables

## RT01 — Infrastructure coverage (aggregate + vehicle OD / 14)

| block | vehicle_or_scope | soc_scenario | infra_tag | served | denominator | pct | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| aggregate | all | — | I0 | 36 | 56 | 64.3 | distinct keys 20/34 |
| aggregate | all | — | I1 | 40 | 56 | 71.4 | distinct keys 24/34 |
| aggregate | all | — | I2 | 44 | 56 | 78.6 | distinct keys 26/34 |
| aggregate | all | — | I3 | 46 | 56 | 82.1 | distinct keys 27/34 |
| vehicle_od | eactros_600 | common_soc_80 | I0 | 11 | 14 | 78.6 | served directional ODs / 14 |
| vehicle_od | eactros_600 | common_soc_80 | I1 | 12 | 14 | 85.7 | served directional ODs / 14 |
| vehicle_od | eactros_600 | common_soc_80 | I2 | 13 | 14 | 92.9 | served directional ODs / 14 |
| vehicle_od | eactros_600 | common_soc_80 | I3 | 14 | 14 | 100 | served directional ODs / 14 |
| vehicle_od | eactros_600 | stressed_mixed | I0 | 9 | 14 | 64.3 | served directional ODs / 14 |
| vehicle_od | eactros_600 | stressed_mixed | I1 | 11 | 14 | 78.6 | served directional ODs / 14 |
| vehicle_od | eactros_600 | stressed_mixed | I2 | 12 | 14 | 85.7 | served directional ODs / 14 |
| vehicle_od | eactros_600 | stressed_mixed | I3 | 13 | 14 | 92.9 | served directional ODs / 14 |
| vehicle_od | volvo_475 | common_soc_80 | I0 | 9 | 14 | 64.3 | served directional ODs / 14 |
| vehicle_od | volvo_475 | common_soc_80 | I1 | 10 | 14 | 71.4 | served directional ODs / 14 |
| vehicle_od | volvo_475 | common_soc_80 | I2 | 11 | 14 | 78.6 | served directional ODs / 14 |
| vehicle_od | volvo_475 | common_soc_80 | I3 | 11 | 14 | 78.6 | served directional ODs / 14 |
| vehicle_od | volvo_475 | stressed_mixed | I0 | 7 | 14 | 50 | served directional ODs / 14 |
| vehicle_od | volvo_475 | stressed_mixed | I1 | 7 | 14 | 50 | served directional ODs / 14 |
| vehicle_od | volvo_475 | stressed_mixed | I2 | 8 | 14 | 57.1 | served directional ODs / 14 |
| vehicle_od | volvo_475 | stressed_mixed | I3 | 8 | 14 | 57.1 | served directional ODs / 14 |

*Em dash (—) marks unavailable quantities. Aggregate uses policy-row and distinct-key denominators; vehicle block uses 14 headline ODs.*

## RT02 — Directional feasibility and first-served infrastructure

| od_id | vehicle | soc_scenario | first_served | I0 | I1 | I2 | I3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| casa_agadir | eactros_600 | common_soc_80 | I1 | no | served | served | served |
| casa_agadir | eactros_600 | stressed_mixed | I1 | no | served | served | served |
| casa_agadir | volvo_475 | common_soc_80 | I1 | no | served | served | served |
| casa_agadir | volvo_475 | stressed_mixed | — | no | no | no | no |
| agadir_casa | eactros_600 | common_soc_80 | I3 | no | no | no | served |
| agadir_casa | eactros_600 | stressed_mixed | I3 | no | no | no | served |
| agadir_casa | volvo_475 | common_soc_80 | — | no | no | no | no |
| agadir_casa | volvo_475 | stressed_mixed | — | no | no | no | no |
| casa_marrakech | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| casa_marrakech | eactros_600 | stressed_mixed | I1 | no | served | served | served |
| casa_marrakech | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| casa_marrakech | volvo_475 | stressed_mixed | — | no | no | no | no |
| marrakech_casa | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| marrakech_casa | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| marrakech_casa | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| marrakech_casa | volvo_475 | stressed_mixed | I0 | served | served | served | served |
| casa_tangier | eactros_600 | common_soc_80 | I2 | no | no | served | served |
| casa_tangier | eactros_600 | stressed_mixed | I2 | no | no | served | served |
| casa_tangier | volvo_475 | common_soc_80 | — | no | no | no | no |
| casa_tangier | volvo_475 | stressed_mixed | — | no | no | no | no |
| tangier_casa | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| tangier_casa | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| tangier_casa | volvo_475 | common_soc_80 | — | no | no | no | no |
| tangier_casa | volvo_475 | stressed_mixed | — | no | no | no | no |
| marrakech_agadir | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| marrakech_agadir | eactros_600 | stressed_mixed | — | no | no | no | no |
| marrakech_agadir | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| marrakech_agadir | volvo_475 | stressed_mixed | — | no | no | no | no |
| agadir_marrakech | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| agadir_marrakech | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| agadir_marrakech | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| agadir_marrakech | volvo_475 | stressed_mixed | I0 | served | served | served | served |
| rabat_tangier | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| rabat_tangier | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| rabat_tangier | volvo_475 | common_soc_80 | I2 | no | no | served | served |
| rabat_tangier | volvo_475 | stressed_mixed | I2 | no | no | served | served |
| tangier_rabat | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| tangier_rabat | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| tangier_rabat | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| tangier_rabat | volvo_475 | stressed_mixed | I0 | served | served | served | served |
| casa_rabat | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| casa_rabat | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| casa_rabat | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| casa_rabat | volvo_475 | stressed_mixed | I0 | served | served | served | served |
| rabat_casa | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| rabat_casa | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| rabat_casa | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| rabat_casa | volvo_475 | stressed_mixed | I0 | served | served | served | served |
| fes_rabat | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| fes_rabat | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| fes_rabat | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| fes_rabat | volvo_475 | stressed_mixed | I0 | served | served | served | served |
| rabat_fes | eactros_600 | common_soc_80 | I0 | served | served | served | served |
| rabat_fes | eactros_600 | stressed_mixed | I0 | served | served | served | served |
| rabat_fes | volvo_475 | common_soc_80 | I0 | served | served | served | served |
| rabat_fes | volvo_475 | stressed_mixed | I0 | served | served | served | served |

## RT03 — Seven strict infrastructure unlocks

| pair_id | vehicle_key | od_id | soc_frac | pred_infra | succ_infra | delta_site | succ_replay_min_soc | reserve_margin_pp | succ_replay_arrival_soc | claim_level |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U1 | eactros_600 | casa_agadir | 0.5 | I0 | I1 | y_benguerir_ca | 0.118226 | 1.82263 | 0.118226 | STRICT_INFRA_UNLOCK |
| U2 | eactros_600 | casa_agadir | 0.8 | I0 | I1 | y_benguerir_ca | 0.119562 | 1.95615 | 0.119562 | STRICT_INFRA_UNLOCK |
| U3 | eactros_600 | casa_marrakech | 0.5 | I0 | I1 | y_benguerir_ca | 0.114646 | 1.46457 | 0.114646 | STRICT_INFRA_UNLOCK |
| U4 | volvo_475 | casa_agadir | 0.8 | I0 | I1 | y_benguerir_ca | 0.126849 | 2.68489 | 0.127035 | STRICT_INFRA_UNLOCK |
| U5 | eactros_600 | casa_tangier | 0.8 | I1 | I2 | y_larache_rt | 0.128175 | 2.81751 | 0.128175 | STRICT_INFRA_UNLOCK |
| U6 | volvo_475 | rabat_tangier | 0.8 | I1 | I2 | y_larache_rt | 0.131889 | 3.1889 | 0.131889 | STRICT_INFRA_UNLOCK |
| U7 | eactros_600 | agadir_casa | 0.8 | I2 | I3 | y_benguerir_ac | 0.11313 | 1.31299 | 0.11313 | STRICT_INFRA_UNLOCK |

## RT04 — Operational itinerary metrics (selected unlock witnesses)

| pair_id | vehicle | od_id | dep_soc | infra | distance_km | drive_min | charge_min | wait_min | E_traction_kWh | E_regen_kWh | E_aux_kWh | E_refrig_kWh | arrival_SOC | min_SOC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U1 | eactros_600 | casa_agadir | 0.5 | I1 | 445.6 | 339.7 | 64 | 0 | 590.5 | 41.08 | 14.15 | 0.679 | 0.1182 | 0.1182 |
| U2 | eactros_600 | casa_agadir | 0.8 | I1 | 445.6 | 339.7 | 30 | 16 | 590.5 | 41.08 | 14.15 | 0.679 | 0.1196 | 0.1196 |
| U3 | eactros_600 | casa_marrakech | 0.5 | I1 | 257.8 | 199.7 | 16 | 0 | 313.56 | 5.63 | 8.32 | 0.262 | 0.1146 | 0.1146 |
| U4 | volvo_475 | casa_agadir | 0.8 | I1 | 445.6 | 339.9 | 54 | 0 | 594.3 | 41.85 | 14.16 | 0.68 | 0.127 | 0.1268 |
| U5 | eactros_600 | casa_tangier | 0.8 | I2 | 348.1 | 266.2 | 10 | 36 | 447.29 | 9.66 | 11.09 | 0.384 | 0.1282 | 0.1282 |
| U6 | volvo_475 | rabat_tangier | 0.8 | I2 | 247.2 | 189.7 | 2 | 0 | 321.6 | 6.52 | 7.9 | 0.274 | 0.1319 | 0.1319 |
| U7 | eactros_600 | agadir_casa | 0.8 | I3 | 429.2 | 322.1 | 16 | 30 | 521.42 | 37.37 | 13.42 | 0.655 | 0.1131 | 0.1131 |

## RT05 — Payload / SOC / infrastructure tested outcomes (R-T28c)

| vehicle_key | od_id | payload_kg | soc_frac | infra_tag | status | operationally_served | solver_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| eactros_600 | casa_marrakech | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_marrakech | 10000 | 0.5 | I1 | INFEASIBLE | no | — |
| eactros_600 | casa_marrakech | 10000 | 0.8 | I0 | OPTIMAL | yes | — |
| eactros_600 | casa_marrakech | 10000 | 0.8 | I1 | OPTIMAL | yes | — |
| eactros_600 | casa_marrakech | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_marrakech | 15000 | 0.5 | I1 | INFEASIBLE | no | — |
| eactros_600 | casa_marrakech | 15000 | 0.8 | I0 | OPTIMAL | yes | — |
| eactros_600 | casa_marrakech | 15000 | 0.8 | I1 | OPTIMAL | yes | — |
| volvo_475 | casa_marrakech | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_marrakech | 10000 | 0.5 | I1 | INFEASIBLE | no | — |
| volvo_475 | casa_marrakech | 10000 | 0.8 | I0 | OPTIMAL | yes | — |
| volvo_475 | casa_marrakech | 10000 | 0.8 | I1 | OPTIMAL | yes | — |
| volvo_475 | casa_marrakech | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_marrakech | 15000 | 0.5 | I1 | INFEASIBLE | no | — |
| volvo_475 | casa_marrakech | 15000 | 0.8 | I0 | OPTIMAL | yes | — |
| volvo_475 | casa_marrakech | 15000 | 0.8 | I1 | OPTIMAL | yes | — |
| eactros_600 | casa_agadir | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_agadir | 10000 | 0.5 | I1 | OPTIMAL | yes | — |
| eactros_600 | casa_agadir | 10000 | 0.8 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_agadir | 10000 | 0.8 | I1 | OPTIMAL | yes | OPTIMAL |
| eactros_600 | casa_agadir | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_agadir | 15000 | 0.5 | I1 | INFEASIBLE | no | — |
| eactros_600 | casa_agadir | 15000 | 0.8 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_agadir | 15000 | 0.8 | I1 | LIMIT_REACHED | no | — |
| volvo_475 | casa_agadir | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_agadir | 10000 | 0.5 | I1 | INFEASIBLE | no | — |
| volvo_475 | casa_agadir | 10000 | 0.8 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_agadir | 10000 | 0.8 | I1 | OPTIMAL | yes | — |
| volvo_475 | casa_agadir | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_agadir | 15000 | 0.5 | I1 | INFEASIBLE | no | — |
| volvo_475 | casa_agadir | 15000 | 0.8 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_agadir | 15000 | 0.8 | I1 | INFEASIBLE | no | — |
| eactros_600 | agadir_casa | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | agadir_casa | 10000 | 0.5 | I1_ac | INFEASIBLE | no | — |
| eactros_600 | agadir_casa | 10000 | 0.8 | I0 | INFEASIBLE | no | — |
| eactros_600 | agadir_casa | 10000 | 0.8 | I1_ac | OPTIMAL | yes | — |
| eactros_600 | agadir_casa | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | agadir_casa | 15000 | 0.5 | I1_ac | INFEASIBLE | no | — |
| eactros_600 | agadir_casa | 15000 | 0.8 | I0 | INFEASIBLE | no | — |
| eactros_600 | agadir_casa | 15000 | 0.8 | I1_ac | OPTIMAL | yes | — |
| volvo_475 | agadir_casa | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | agadir_casa | 10000 | 0.5 | I1_ac | INFEASIBLE | no | — |
| volvo_475 | agadir_casa | 10000 | 0.8 | I0 | INFEASIBLE | no | — |
| volvo_475 | agadir_casa | 10000 | 0.8 | I1_ac | INFEASIBLE | no | — |
| volvo_475 | agadir_casa | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | agadir_casa | 15000 | 0.5 | I1_ac | INFEASIBLE | no | — |
| volvo_475 | agadir_casa | 15000 | 0.8 | I0 | INFEASIBLE | no | — |
| volvo_475 | agadir_casa | 15000 | 0.8 | I1_ac | INFEASIBLE | no | — |
| eactros_600 | casa_tangier | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_tangier | 10000 | 0.5 | I2 | INFEASIBLE | no | — |
| eactros_600 | casa_tangier | 10000 | 0.8 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_tangier | 10000 | 0.8 | I2 | OPTIMAL | yes | OPTIMAL |
| eactros_600 | casa_tangier | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_tangier | 15000 | 0.5 | I2 | INFEASIBLE | no | — |
| eactros_600 | casa_tangier | 15000 | 0.8 | I0 | INFEASIBLE | no | — |
| eactros_600 | casa_tangier | 15000 | 0.8 | I2 | OPTIMAL | yes | — |
| volvo_475 | casa_tangier | 10000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_tangier | 10000 | 0.5 | I2 | INFEASIBLE | no | — |
| volvo_475 | casa_tangier | 10000 | 0.8 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_tangier | 10000 | 0.8 | I2 | INFEASIBLE | no | — |
| volvo_475 | casa_tangier | 15000 | 0.5 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_tangier | 15000 | 0.5 | I2 | INFEASIBLE | no | — |
| volvo_475 | casa_tangier | 15000 | 0.8 | I0 | INFEASIBLE | no | — |
| volvo_475 | casa_tangier | 15000 | 0.8 | I2 | INFEASIBLE | no | — |

## RT06 — Matched thermal comparisons

| source | vehicle_key | od_id | soc_frac | weather_id | treatment_label | refrigeration_on | respiration_w_thermal | charge_power_derate | charge_min_phys | E_refrig_kwh | energy_note | operationally_served | status | section | comparison | time_step_min | off_status | on_status | off_charge_min_phys | on_charge_min_phys | delta_charge_min | baseline_ts2_delta_charge_min | feasibility_reversal | delta_persists_vs_2min_quantum | new_solves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-T17 | eactros_600 | casa_agadir | 0.5 | cool | cool_off | no | 0 | — | 64 | 0 | off_explicit_zero | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T17 | eactros_600 | casa_agadir | 0.5 | cool | cool_on | yes | 0 | — | 64 | 0.81903 | trace_reported | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T17 | eactros_600 | casa_marrakech | 0.5 | cool | cool_off | no | 0 | — | 16 | 0 | off_explicit_zero | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T17 | eactros_600 | casa_marrakech | 0.5 | cool | cool_on | yes | 0 | — | 16 | 0.29702 | trace_reported | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T17 | volvo_475 | casa_marrakech | 0.5 | cool | cool_off | no | 0 | — | — | 0 | off_explicit_zero | no | INFEASIBLE | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T17 | volvo_475 | casa_marrakech | 0.5 | cool | cool_on | yes | 0 | — | — | 0 | trace_reported | no | INFEASIBLE | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | combined_adverse | yes | 234.842 | 0.85 | 70 | — | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | hot_off | no | 0 | — | 58 | 0 | off_explicit_zero | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | hot_tx_on | yes | 0 | — | 60 | — | NA_NOT_PERSISTED_total_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_agadir | 0.5 | hot | hot_tx_resp | yes | 234.842 | — | 60 | — | NA_NOT_PERSISTED_total_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_agadir | 0.5 | warm | warm_adverse_on | yes | — | — | 0 | — | NA_NOT_PERSISTED_total_TRU | no | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | combined_adverse | yes | 234.842 | 0.85 | 20 | — | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_off | no | 0 | — | 16 | 0 | off_explicit_zero | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_tx_on | yes | 0 | — | 18 | — | NA_NOT_PERSISTED_total_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_tx_resp | yes | 234.842 | — | 18 | — | NA_NOT_PERSISTED_total_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | hot | hot_tx_resp | yes | 234.842 | — | 18 | — | NA_NOT_PERSISTED_total_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | eactros_600 | casa_marrakech | 0.5 | warm | warm_adverse_on | yes | — | — | 0 | — | NA_NOT_PERSISTED_total_TRU | no | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | combined_adverse | yes | 234.842 | 0.85 | 58 | — | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | hot_off | no | 0 | — | 46 | 0 | off_explicit_zero | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | hot_tx_on | yes | 0 | — | 48 | — | NA_NOT_PERSISTED_total_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | volvo_475 | casa_agadir | 0.8 | hot | hot_tx_resp | yes | 234.842 | — | 48 | — | NA_NOT_PERSISTED_total_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | volvo_475 | casa_agadir | 0.8 | warm | warm_adverse_on | yes | — | — | 0 | — | NA_NOT_PERSISTED_total_TRU | no | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| R-T43b | volvo_475 | marrakech_agadir | 0.8 | hot | combined_adverse | yes | 234.842 | 0.85 | 0 | — | NA_NOT_PERSISTED_total_TRU; derate_separate_from_TRU | yes | OPTIMAL | — | — | — | — | — | — | — | — | — | — | — | — |
| — | eactros_600 | casa_agadir | 0.5 | — | — | — | — | — | — | — | — | — | — | grid_sensitivity | ts1_hot_off_vs_on | 1 | OPTIMAL | OPTIMAL | 58 | 60 | 2 | 2 | no | yes | 2 |
| — | volvo_475 | casa_agadir | 0.8 | — | — | — | — | — | — | — | — | — | — | grid_sensitivity | ts1_hot_off_vs_on | 1 | OPTIMAL | OPTIMAL | 46 | 48 | 2 | 2 | no | yes | 2 |

## RT07 — Reserve-margin statistics (97 unique served keys)

| metric | value |
| --- | --- |
| n_unique_served | 97 |
| min_pp | 1.31299 |
| median_pp | 17.2119 |
| q25_pp | 5.16126 |
| q75_pp | 29.65 |
| n_lt_2pp | 10 |
| n_lt_5pp | 21 |

## RT08 — Terrain robustness (separate denominators)

| outcome_cell | n_reopt_cells | n_fixed_cells |
| --- | --- | --- |
| both_served | 3 | — |
| ma90_only | 2 | — |
| neither | 15 | — |
| no | — | 10 |
| yes | — | 8 |

## RT09 — Sensitivity findings (compact index)

| family | finding | source |
| --- | --- | --- |
| Reserve margin | 10 / 11 / 76 unique served keys in <2 / [2,5) / ≥5 pp bins; all 7 unlocks <5 pp | R-T44 + STRICT_INFRA_UNLOCKS |
| Thermal grid (hot) | Charge duration +2 min (eActros 58→60; Volvo 46→48); no feasibility reversal in matched pairs | THERMAL_GRID_SENSITIVITY |
| Terrain MA30/MA90 | 20 matched reopt keys: both_served=3, ma90_only=2, neither=15; fixed itinerary 8/18 pass | TERRAIN_MATCHED_REOPT + FIXED_ITINERARY |
| Payload–SOC | 64 R-T28c tested cells; discrete outcomes only (no interpolated frontier) | R-T28c |
| Reserve sensitivity table | n=8 rows retained in canonical CSV | R-T34_reserve_sensitivity.csv |
| Vehicle physics sensitivity | n=5 rows retained in canonical CSV | R-T41_vehicle_physics_sensitivity.csv |
| Charge envelope derate | n=6 rows retained in canonical CSV | R-T36_charge_envelope_derate.csv |
| Weather expanded comparison | n=4 rows retained in canonical CSV | R-T39_weather_expanded_comparison.csv |
