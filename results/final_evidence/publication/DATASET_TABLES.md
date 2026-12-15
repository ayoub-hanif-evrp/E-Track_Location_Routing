# Dataset tables

## DT01 — Data provenance

| name | url | access_date | data_date_or_snapshot | licence | intended_use | limitations |
| --- | --- | --- | --- | --- | --- | --- |
| ADM_aires_de_services | https://www.adm.co.ma/fr/gares-de-peage-et-aires-de-services | 2026-11-18 | live_html | ADM website content; cite ADM for official names/partners; do not treat as open geospatial DB | Official service-area names, fuel partners, and travel-direction labels for candidate sites | Public HTML lists names/partners only; no latitude/longitude published on this page |
| ADM_A3_Casablanca_Agadir | https://www.adm.co.ma/fr/nos-autoroutes/a3-casablanca-agadir | 2026-11-18 | live_html | ADM website content; cite ADM | Corridor context, section openings, interchange PK values | No service-area coordinates; some section length fields appear inconsistent on the page |
| Geofabrik_Morocco_OSM_PBF | https://download.geofabrik.de/africa/morocco-261106.osm.pbf | 2026-11-18 | morocco-261106 | ODbL 1.0 (OpenStreetMap contributors via Geofabrik) | Directed motorway geometry, attributes, and OSM facility matching | HGV/access tags incomplete; public extracts strip user/changeset metadata; snapshot may lag ground truth |
| OpenStreetMap_copyright | https://www.openstreetmap.org/copyright | 2026-11-18 | — | ODbL 1.0 | Licence and attribution obligations for OSM-derived databases | Share-alike applies to derivative databases; attribution required |
| Osmium_extract_documentation | https://docs.osmcode.org/osmium/latest/osmium-extract.html | 2026-11-18 | docs_live | Documentation (Osmium project) | Document reproducible geographic extraction procedure | Windows binary may require conda-forge or WSL; fallback Python filter differs from complete_ways |
| Geofabrik_Morocco_download_page | https://download.geofabrik.de/africa/morocco.html | 2026-11-18 | 2026-11-07 | ODbL 1.0 | Locate dated Morocco PBF snapshots and file sizes | latest vs dated filenames differ; always pin a dated file for papers |

## DT02 — Network and decision graph statistics

| network | n_nodes | n_edges | directed_length_km | unique_physical_length_km_approx | undirected_components |
| --- | --- | --- | --- | --- | --- |
| motorway_only | 58002 | 58157 | 3964.25 | 3964.25 | 3 |
| expanded_motorway_trunk_primary | 391653 | 397255 | 17496.5 | 17496.5 | 7 |
| decision_graph | 198 | 293 | 3738.46 | — | — |

## DT03 — Full directional OD inventory (18 rows)

| od_id | headline_panel | is_oujda_related | n_path_alts | max_jaccard_vs_shortest | cum_gain_m | cum_loss_m | max_abs_grade | continuity_ok | shortest_km | longest_km |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agadir_casa | yes | no | 2 | 0.267116 | 2503.23 | 2505.06 | 0.139917 | no | 429.2 | 468.5 |
| agadir_marrakech | yes | no | 2 | 0.366457 | 1913.32 | 1608.72 | 0.174138 | no | 249.1 | 268.8 |
| casa_agadir | yes | no | 2 | 0.921302 | 2627.77 | 2633.35 | 0.137732 | no | 445.6 | 488.5 |
| casa_marrakech | yes | no | 2 | 0.981167 | 1119.25 | 809.692 | 0.174138 | yes | 236.8 | 258.9 |
| casa_oujda | no | yes | 2 | 0.562798 | 3855.41 | 3434.76 | 0.229534 | no | 625.5 | 648.6 |
| casa_rabat | yes | no | 2 | 0.854262 | 249.86 | 374.81 | 0.229534 | no | 103.1 | 113.1 |
| casa_tangier | yes | no | 2 | 0.596694 | 1300.93 | 1433.75 | 0.229534 | no | 348.1 | 372.4 |
| fes_oujda | no | yes | 2 | 0.271659 | 2363.24 | 2219.49 | 0.110476 | no | 333.5 | 351.8 |
| fes_rabat | yes | no | 2 | 0.550978 | 958.677 | 1357.63 | 0.0584682 | yes | 204 | 235.7 |
| marrakech_agadir | yes | no | 2 | 0.833878 | 1787.59 | 2102.73 | 0.137732 | yes | 268.2 | 290.4 |
| marrakech_casa | yes | no | 2 | 0.402501 | 694.458 | 1010.13 | 0.0449256 | yes | 223 | 242.7 |
| oujda_casa | no | yes | 2 | 0.419252 | 3478.84 | 3894.71 | 0.104344 | no | 648.6 | 680.4 |
| oujda_fes | no | yes | 2 | 0.275375 | 2271.39 | 2421.01 | 0.111263 | no | 343.2 | 368 |
| rabat_casa | yes | no | 2 | 0.892703 | 351.892 | 242.852 | 0.0243062 | no | 116.4 | 136.7 |
| rabat_fes | yes | no | 2 | 0.87387 | 1373.87 | 966.629 | 0.0604247 | no | 206.4 | 234 |
| rabat_tangier | yes | no | 2 | 0.488971 | 990.481 | 994.671 | 0.116127 | yes | 247.2 | 273.9 |
| tangier_casa | yes | no | 2 | 0.639264 | 1304.46 | 1176.44 | 0.0498815 | no | 361.5 | 386.2 |
| tangier_rabat | yes | no | 2 | 0.432916 | 968.634 | 958.387 | 0.0498815 | no | 246.8 | 252.6 |

## DT04 — Directional candidate inventory

| official_name | travel_direction | name_token | lat | lon | location_match_status | directed_access_status | hgv_access_status | entrance_path_m | exit_path_m | retained_in_headline_candidate_pool | inclusion_exclusion_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ADS AMSKROUD de Casablanca --> Agadir | Casablanca→Agadir | amskroud | 30.4552 | -9.36034 | matched_osm | entrance_and_exit | unknown | 34.35 | 42.75 | yes | retained_matched_entrance_exit_core_corridor |
| ADS ASSILAH de Tanger Med --> Rabat | Tanger Med→Rabat | assilah | 35.4685 | -6.00299 | matched_osm | entrance_and_exit | unknown | 130.42 | 365.69 | yes | retained_matched_entrance_exit_core_corridor |
| ADS BENGUERIR de Agadir --> Casablanca | Agadir→Casablanca | benguerir | 32.2723 | -7.96857 | matched_osm | entrance_and_exit | unknown | 21.5 | 35.66 | yes | retained_matched_entrance_exit_core_corridor |
| ADS BENGUERIR de Casablanca --> Agadir | Casablanca→Agadir | benguerir | 32.2732 | -7.96959 | matched_osm | entrance_and_exit | unknown | 14.89 | 67.49 | yes | retained_matched_entrance_exit_core_corridor |
| ADS BERRCHID de Agadir --> Casablanca | Agadir→Casablanca | berrchid | 33.2225 | -7.57304 | matched_osm | opposite_carriageway_only | unknown | — | — | no | excluded_or_caution_opposite_carriageway_only |
| ADS BIR JDID de Casablanca --> Safi | Casablanca→Safi | bir jdid | 33.3528 | -7.97969 | matched_osm | entrance_and_exit | unknown | 43.09 | 32.87 | no | excluded_not_on_headline_longhaul_unions |
| ADS BIR JDID de Safi --> Casablanca | Safi→Casablanca | bir jdid | 33.3538 | -7.97882 | matched_osm | entrance_and_exit | unknown | 30.19 | 46.36 | no | excluded_not_on_headline_longhaul_unions |
| ADS BOUZNIKA de Casablanca --> Rabat | Casablanca→Rabat | bouznika | 33.7775 | -7.23343 | matched_osm | entrance_and_exit | unknown | 130.84 | 141.48 | yes | retained_matched_entrance_exit_core_corridor |
| ADS BOUZNIKA de Rabat --> Casablanca | Rabat→Casablanca | bouznika | 33.7796 | -7.23272 | matched_osm | entrance_and_exit | unknown | 83.08 | 330.71 | yes | retained_matched_entrance_exit_core_corridor |
| ADS LARACHE de Rabat --> Tanger Med | Rabat→Tanger Med | larache | 35.1692 | -6.12127 | matched_osm | entrance_and_exit | unknown | 62.84 | 43.33 | yes | retained_matched_entrance_exit_core_corridor |
| ADS MARRAKECH de Agadir --> Casablanca | Agadir→Casablanca | marrakech | — | — | unmatched | unresolved | unknown | — | — | no | excluded_unmatched_osm |
| ADS MARRAKECH de Casablanca --> Agadir | Casablanca→Agadir | marrakech | — | — | unmatched | unresolved | unknown | — | — | no | excluded_unmatched_osm |
| ADS OUM RBII de Agadir --> Casablanca | Agadir→Casablanca | oum rbii | — | — | unmatched | unresolved | unknown | — | — | no | excluded_unmatched_osm |
| ADS OUM RBII de Casablanca --> Agadir | Casablanca→Agadir | oum rbii | — | — | unmatched | unresolved | unknown | — | — | no | excluded_unmatched_osm |
| ADS SETTAT  de Agadir --> Casablanca | Agadir→Casablanca | settat | 32.8952 | -7.66841 | matched_osm | entrance_and_exit | unknown | 29.75 | 75.33 | yes | retained_matched_entrance_exit_core_corridor |
| ADS SETTAT  de Casablanca --> Agadir | Casablanca→Agadir | settat | 32.8966 | -7.6691 | matched_osm | entrance_and_exit | unknown | 39.05 | 50.79 | yes | retained_matched_entrance_exit_core_corridor |
| ADS LAAYOUNE de Oujda --> Rabat | Oujda→Rabat | laayoune | — | — | unmatched | unresolved | unknown | — | — | no | excluded_unmatched_osm |
| ADS LAAYOUNE de Rabat --> Oujda | Rabat→Oujda | laayoune | — | — | unmatched | unresolved | unknown | — | — | no | excluded_unmatched_osm |
| ADS MSOUN de Oujda --> Rabat | Oujda→Rabat | msoun | — | — | unmatched | unresolved | unknown | — | — | no | excluded_unmatched_osm |

## DT05 — Environment (elevation / weather)

| od_id | route_method | path_length_m | cum_gain_m | cum_loss_m | max_abs_grade | dem_coverage_frac | continuity_ok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| agadir_casa | shortest_distance | 429153 | 2503.23 | 2505.06 | 0.139917 | 1 | no |
| agadir_marrakech | shortest_distance | 249062 | 1913.32 | 1608.72 | 0.174138 | 1 | no |
| casa_agadir | shortest_distance | 445616 | 2627.77 | 2633.35 | 0.137732 | 1 | no |
| casa_marrakech | shortest_distance | 236848 | 1119.25 | 809.692 | 0.174138 | 1 | yes |
| casa_oujda | shortest_distance | 625524 | 3855.41 | 3434.76 | 0.229534 | 1 | no |
| casa_rabat | shortest_distance | 103124 | 249.86 | 374.81 | 0.229534 | 1 | no |
| casa_tangier | shortest_distance | 348125 | 1300.93 | 1433.75 | 0.229534 | 1 | no |
| fes_oujda | shortest_distance | 333481 | 2363.24 | 2219.49 | 0.110476 | 1 | no |
| fes_rabat | shortest_distance | 204007 | 958.677 | 1357.63 | 0.0584682 | 1 | yes |
| marrakech_agadir | shortest_distance | 268201 | 1787.59 | 2102.73 | 0.137732 | 1 | yes |
| marrakech_casa | shortest_distance | 223002 | 694.458 | 1010.13 | 0.0449256 | 1 | yes |
| oujda_casa | shortest_distance | 648644 | 3478.84 | 3894.71 | 0.104344 | 1 | no |
| oujda_fes | shortest_distance | 343182 | 2271.39 | 2421.01 | 0.111263 | 1 | no |
| rabat_casa | shortest_distance | 116408 | 351.892 | 242.852 | 0.0243062 | 1 | no |
| rabat_fes | shortest_distance | 206373 | 1373.87 | 966.629 | 0.0604247 | 1 | no |
| rabat_tangier | shortest_distance | 247211 | 990.481 | 994.671 | 0.116127 | 1 | yes |
| tangier_casa | shortest_distance | 361483 | 1304.46 | 1176.44 | 0.0498815 | 1 | no |
| tangier_rabat | shortest_distance | 246800 | 968.634 | 958.387 | 0.0498815 | 1 | no |

## DT06 — Quality audit and grade discrepancy note

| detail | check | result |
| --- | --- | --- |
| duplicate OSM node ids | — | — |
| non-finite lon/lat | — | — |
| outside loose MA bbox | — | — |
| duplicate OSM node ids | — | — |
| non-finite lon/lat | — | — |
| outside loose MA bbox | — | — |
| duplicate u,v,key | — | — |
| length_m <= 0 | — | — |
| counts={'unknown': 58157}; unknown HGV must NOT be treated as confirmed legal access | — | — |
| duplicate u,v,key | — | — |
| length_m <= 0 | — | — |
| counts={'unknown': 397255}; unknown HGV must NOT be treated as confirmed legal access | — | — |
| arcs with |grade|>0.20 | — | — |
| {'valid': 176, 'invalid': 1} | — | — |
| files under C:\Users\AYOUB\OneDrive - EMSI\Bureau\PHD_WORK\E-Track_Location_Routing\data\raw\weather | — | — |
| match={'matched_osm': 12, 'unmatched': 7}; access={'entrance_and_exit': 11, 'unresolved': 7, 'opposite_carriageway_only': 1} | — | — |
| Arc-level audit reports 0 arcs >20% while D-T03 records max_abs_grade≈0.23 on shared Casablanca-headed arcs; retain both records. | grade_discrepancy_note | unresolved sampling/units difference |

## DT07 — Schema and identifier conventions

| id_type | definition | provenance |
| --- | --- | --- |
| policy_row | vehicle×OD×soc_scenario×infra | 224 rows R-T37 |
| physical_key | adds numeric soc_frac, payload_kg | 136 distinct keys |
| operationally_served | bool after replay/HOS | not raw solver OPTIMAL alone |
| reserve_margin_pp | 100*(min_soc - reserve) | reserve=0.10; unrounded min_soc |
| infra_tag | I0–I3 ladder | I_MAP in protocol |
| missing_TRU_kWh | — | NA not zero |
