# Results tables

## RT01 — Infrastructure coverage

| infra_tag | n_policy_rows_served | denom_policy_rows | n_distinct_keys_served | denom_distinct_keys | installed_ids | policy_pct | key_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| I0 | 36 | 56 | 20 | 34 |  | 64.2857 | 58.8235 |
| I1 | 40 | 56 | 24 | 34 | y_benguerir_ca | 71.4286 | 70.5882 |
| I2 | 44 | 56 | 26 | 34 | y_benguerir_ca,y_larache_rt | 78.5714 | 76.4706 |
| I3 | 46 | 56 | 27 | 34 | y_benguerir_ac,y_benguerir_ca,y_larache_rt | 82.1429 | 79.4118 |

## RT02 — Directional feasibility (long matrix)

| od_id | vehicle_key | soc_scenario | infra_tag | operationally_served | status |
| --- | --- | --- | --- | --- | --- |
| agadir_casa | eactros_600 | stressed_mixed | I0 | no | INFEASIBLE |
| agadir_casa | eactros_600 | common_soc_80 | I0 | no | INFEASIBLE |
| agadir_casa | eactros_600 | stressed_mixed | I1 | no | INFEASIBLE |
| agadir_casa | eactros_600 | common_soc_80 | I1 | no | INFEASIBLE |
| agadir_casa | eactros_600 | stressed_mixed | I2 | no | INFEASIBLE |
| agadir_casa | eactros_600 | common_soc_80 | I2 | no | INFEASIBLE |
| agadir_casa | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| agadir_casa | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| agadir_casa | volvo_475 | stressed_mixed | I0 | no | INFEASIBLE |
| agadir_casa | volvo_475 | common_soc_80 | I0 | no | INFEASIBLE |
| agadir_casa | volvo_475 | stressed_mixed | I1 | no | INFEASIBLE |
| agadir_casa | volvo_475 | common_soc_80 | I1 | no | INFEASIBLE |
| agadir_casa | volvo_475 | stressed_mixed | I2 | no | INFEASIBLE |
| agadir_casa | volvo_475 | common_soc_80 | I2 | no | INFEASIBLE |
| agadir_casa | volvo_475 | stressed_mixed | I3 | no | INFEASIBLE |
| agadir_casa | volvo_475 | common_soc_80 | I3 | no | INFEASIBLE |
| agadir_marrakech | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| agadir_marrakech | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| agadir_marrakech | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| agadir_marrakech | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| agadir_marrakech | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| agadir_marrakech | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| agadir_marrakech | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| agadir_marrakech | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | stressed_mixed | I0 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | stressed_mixed | I1 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| agadir_marrakech | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_agadir | eactros_600 | stressed_mixed | I0 | no | INFEASIBLE |
| casa_agadir | eactros_600 | common_soc_80 | I0 | no | INFEASIBLE |
| casa_agadir | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| casa_agadir | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| casa_agadir | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| casa_agadir | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| casa_agadir | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| casa_agadir | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_agadir | volvo_475 | stressed_mixed | I0 | no | INFEASIBLE |
| casa_agadir | volvo_475 | common_soc_80 | I0 | no | INFEASIBLE |
| casa_agadir | volvo_475 | stressed_mixed | I1 | no | INFEASIBLE |
| casa_agadir | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| casa_agadir | volvo_475 | stressed_mixed | I2 | no | INFEASIBLE |
| casa_agadir | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| casa_agadir | volvo_475 | stressed_mixed | I3 | no | INFEASIBLE |
| casa_agadir | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_marrakech | eactros_600 | stressed_mixed | I0 | no | INFEASIBLE |
| casa_marrakech | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| casa_marrakech | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| casa_marrakech | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| casa_marrakech | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| casa_marrakech | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| casa_marrakech | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| casa_marrakech | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_marrakech | volvo_475 | stressed_mixed | I0 | no | INFEASIBLE |
| casa_marrakech | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| casa_marrakech | volvo_475 | stressed_mixed | I1 | no | INFEASIBLE |
| casa_marrakech | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| casa_marrakech | volvo_475 | stressed_mixed | I2 | no | INFEASIBLE |
| casa_marrakech | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| casa_marrakech | volvo_475 | stressed_mixed | I3 | no | INFEASIBLE |
| casa_marrakech | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_rabat | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| casa_rabat | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| casa_rabat | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| casa_rabat | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| casa_rabat | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| casa_rabat | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| casa_rabat | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| casa_rabat | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_rabat | volvo_475 | stressed_mixed | I0 | yes | OPTIMAL |
| casa_rabat | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| casa_rabat | volvo_475 | stressed_mixed | I1 | yes | OPTIMAL |
| casa_rabat | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| casa_rabat | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| casa_rabat | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| casa_rabat | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| casa_rabat | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_tangier | eactros_600 | stressed_mixed | I0 | no | INFEASIBLE |
| casa_tangier | eactros_600 | common_soc_80 | I0 | no | INFEASIBLE |
| casa_tangier | eactros_600 | stressed_mixed | I1 | no | INFEASIBLE |
| casa_tangier | eactros_600 | common_soc_80 | I1 | no | INFEASIBLE |
| casa_tangier | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| casa_tangier | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| casa_tangier | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| casa_tangier | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| casa_tangier | volvo_475 | stressed_mixed | I0 | no | INFEASIBLE |
| casa_tangier | volvo_475 | common_soc_80 | I0 | no | INFEASIBLE |
| casa_tangier | volvo_475 | stressed_mixed | I1 | no | INFEASIBLE |
| casa_tangier | volvo_475 | common_soc_80 | I1 | no | INFEASIBLE |
| casa_tangier | volvo_475 | stressed_mixed | I2 | no | INFEASIBLE |
| casa_tangier | volvo_475 | common_soc_80 | I2 | no | INFEASIBLE |
| casa_tangier | volvo_475 | stressed_mixed | I3 | no | INFEASIBLE |
| casa_tangier | volvo_475 | common_soc_80 | I3 | no | INFEASIBLE |
| fes_rabat | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| fes_rabat | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| fes_rabat | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| fes_rabat | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| fes_rabat | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| fes_rabat | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| fes_rabat | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| fes_rabat | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| fes_rabat | volvo_475 | stressed_mixed | I0 | yes | OPTIMAL |
| fes_rabat | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| fes_rabat | volvo_475 | stressed_mixed | I1 | yes | OPTIMAL |
| fes_rabat | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| fes_rabat | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| fes_rabat | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| fes_rabat | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| fes_rabat | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| marrakech_agadir | eactros_600 | stressed_mixed | I0 | no | INFEASIBLE |
| marrakech_agadir | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| marrakech_agadir | eactros_600 | stressed_mixed | I1 | no | INFEASIBLE |
| marrakech_agadir | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| marrakech_agadir | eactros_600 | stressed_mixed | I2 | no | INFEASIBLE |
| marrakech_agadir | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| marrakech_agadir | eactros_600 | stressed_mixed | I3 | no | INFEASIBLE |
| marrakech_agadir | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| marrakech_agadir | volvo_475 | stressed_mixed | I0 | no | INFEASIBLE |
| marrakech_agadir | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| marrakech_agadir | volvo_475 | stressed_mixed | I1 | no | INFEASIBLE |
| marrakech_agadir | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| marrakech_agadir | volvo_475 | stressed_mixed | I2 | no | INFEASIBLE |
| marrakech_agadir | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| marrakech_agadir | volvo_475 | stressed_mixed | I3 | no | INFEASIBLE |
| marrakech_agadir | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| marrakech_casa | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | stressed_mixed | I0 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | stressed_mixed | I1 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| marrakech_casa | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| rabat_casa | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| rabat_casa | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| rabat_casa | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| rabat_casa | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| rabat_casa | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| rabat_casa | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| rabat_casa | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| rabat_casa | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| rabat_casa | volvo_475 | stressed_mixed | I0 | yes | OPTIMAL |
| rabat_casa | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| rabat_casa | volvo_475 | stressed_mixed | I1 | yes | OPTIMAL |
| rabat_casa | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| rabat_casa | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| rabat_casa | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| rabat_casa | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| rabat_casa | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| rabat_fes | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| rabat_fes | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| rabat_fes | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| rabat_fes | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| rabat_fes | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| rabat_fes | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| rabat_fes | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| rabat_fes | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| rabat_fes | volvo_475 | stressed_mixed | I0 | yes | OPTIMAL |
| rabat_fes | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| rabat_fes | volvo_475 | stressed_mixed | I1 | yes | OPTIMAL |
| rabat_fes | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| rabat_fes | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| rabat_fes | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| rabat_fes | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| rabat_fes | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| rabat_tangier | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| rabat_tangier | volvo_475 | stressed_mixed | I0 | no | INFEASIBLE |
| rabat_tangier | volvo_475 | common_soc_80 | I0 | no | INFEASIBLE |
| rabat_tangier | volvo_475 | stressed_mixed | I1 | no | INFEASIBLE |
| rabat_tangier | volvo_475 | common_soc_80 | I1 | no | INFEASIBLE |
| rabat_tangier | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| rabat_tangier | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| rabat_tangier | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| rabat_tangier | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |
| tangier_casa | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| tangier_casa | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| tangier_casa | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| tangier_casa | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| tangier_casa | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| tangier_casa | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| tangier_casa | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| tangier_casa | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| tangier_casa | volvo_475 | stressed_mixed | I0 | no | INFEASIBLE |
| tangier_casa | volvo_475 | common_soc_80 | I0 | no | INFEASIBLE |
| tangier_casa | volvo_475 | stressed_mixed | I1 | no | INFEASIBLE |
| tangier_casa | volvo_475 | common_soc_80 | I1 | no | INFEASIBLE |
| tangier_casa | volvo_475 | stressed_mixed | I2 | no | INFEASIBLE |
| tangier_casa | volvo_475 | common_soc_80 | I2 | no | INFEASIBLE |
| tangier_casa | volvo_475 | stressed_mixed | I3 | no | INFEASIBLE |
| tangier_casa | volvo_475 | common_soc_80 | I3 | no | INFEASIBLE |
| tangier_rabat | eactros_600 | stressed_mixed | I0 | yes | OPTIMAL |
| tangier_rabat | eactros_600 | common_soc_80 | I0 | yes | OPTIMAL |
| tangier_rabat | eactros_600 | stressed_mixed | I1 | yes | OPTIMAL |
| tangier_rabat | eactros_600 | common_soc_80 | I1 | yes | OPTIMAL |
| tangier_rabat | eactros_600 | stressed_mixed | I2 | yes | OPTIMAL |
| tangier_rabat | eactros_600 | common_soc_80 | I2 | yes | OPTIMAL |
| tangier_rabat | eactros_600 | stressed_mixed | I3 | yes | OPTIMAL |
| tangier_rabat | eactros_600 | common_soc_80 | I3 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | stressed_mixed | I0 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | common_soc_80 | I0 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | stressed_mixed | I1 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | common_soc_80 | I1 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | stressed_mixed | I2 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | common_soc_80 | I2 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | stressed_mixed | I3 | yes | OPTIMAL |
| tangier_rabat | volvo_475 | common_soc_80 | I3 | yes | OPTIMAL |

## RT03 — Strict infrastructure unlocks (full margin precision)

| pair_id | vehicle_key | od_id | soc_frac | pred_infra | succ_infra | delta_site | succ_replay_min_soc | reserve_margin_pp | succ_replay_arrival_soc | claim_level |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U1 | eactros_600 | casa_agadir | 0.5 | I0 | I1 | y_benguerir_ca | 0.118226345997 | 1.8226345997 | 0.118226345997 | STRICT_INFRA_UNLOCK |
| U2 | eactros_600 | casa_agadir | 0.8 | I0 | I1 | y_benguerir_ca | 0.119561539909 | 1.95615399089 | 0.119561539909 | STRICT_INFRA_UNLOCK |
| U3 | eactros_600 | casa_marrakech | 0.5 | I0 | I1 | y_benguerir_ca | 0.114645699104 | 1.46456991041 | 0.114645699104 | STRICT_INFRA_UNLOCK |
| U4 | volvo_475 | casa_agadir | 0.8 | I0 | I1 | y_benguerir_ca | 0.126848909943 | 2.68489099433 | 0.12703458522 | STRICT_INFRA_UNLOCK |
| U5 | eactros_600 | casa_tangier | 0.8 | I1 | I2 | y_larache_rt | 0.128175077213 | 2.81750772135 | 0.128175077213 | STRICT_INFRA_UNLOCK |
| U6 | volvo_475 | rabat_tangier | 0.8 | I1 | I2 | y_larache_rt | 0.131889023837 | 3.18890238374 | 0.131889023837 | STRICT_INFRA_UNLOCK |
| U7 | eactros_600 | agadir_casa | 0.8 | I2 | I3 | y_benguerir_ac | 0.113129930506 | 1.31299305059 | 0.113129930506 | STRICT_INFRA_UNLOCK |

## RT04 — Operational itinerary traces (selected)

| pair_id | trace_path | min_soc | objective | n_actions |
| --- | --- | --- | --- | --- |
| U1 | results/final_evidence/experiments/referee_2026_11_29/traces/p3_eactros_600_casa_agadir_s50_I1_94dc827b47b8.json | 0.118226 | 51682 | 11 |
| U2 | results/final_evidence/experiments/referee_2026_11_29/traces/p3_eactros_600_casa_agadir_s80_I1_095cd8dfa787.json | 0.119562 | 47902 | 12 |
| U3 | results/final_evidence/experiments/referee_2026_11_29/traces/p3_eactros_600_casa_marrakech_s50_I1_1f08c012d72c.json | 0.114646 | 27597 | 8 |

## RT05 — Payload / SOC tested cells (R-T28c)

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

## RT06 — Thermal matched comparisons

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

## RT07 — Reserve margins (unique served keys)

| metric | value |
| --- | --- |
| n_unique_served | 97 |
| min_pp | 1.31299 |
| median_pp | 17.2119 |
| q25_pp | 5.16126 |
| q75_pp | 29.65 |
| n_lt_2pp | 10 |
| n_lt_5pp | 21 |

## RT08 — Terrain robustness

| outcome_cell | n_reopt_cells | n_fixed_cells |
| --- | --- | --- |
| both_served | 3 | — |
| ma90_only | 2 | — |
| neither | 15 | — |
| no | — | 10 |
| yes | — | 8 |

## RT09 — Sensitivity families (index)

| family | n_rows |
| --- | --- |
| R-T34_reserve_sensitivity.csv | 8 |
| R-T41_vehicle_physics_sensitivity.csv | 5 |
| R-T36_charge_envelope_derate.csv | 6 |
| R-T39_weather_expanded_comparison.csv | 4 |
