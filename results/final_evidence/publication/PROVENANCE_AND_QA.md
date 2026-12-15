# Provenance and QA

**Git HEAD:** `b5cbca6f93ccb2a4f79a02f4846cfb50e14f47b7`

## Figure registry

| ID | output | dpi | width_mm | pixels | visual decision |
| --- | --- | --- | --- | --- | --- |

## File integrity log

- OPENED F01_study_area_map.png 3495x2696 mode=RGBA
- OPENED F02_directional_candidates.png 1942x2553 mode=RGBA
- OPENED F03_benguerir_ca_access.png 1531x2189 mode=RGBA
- OPENED F04_benguerir_ac_access.png 1543x2205 mode=RGBA
- OPENED F05_od_portfolio.png 4143x2775 mode=RGBA
- OPENED F06_network_reduction_counts.png 2740x1912 mode=RGBA
- OPENED F07_elevation_profiles.png 4146x1816 mode=RGBA
- OPENED F08_charging_taper.png 2552x1625 mode=RGBA
- OPENED F09_infrastructure_ladder.png 3444x1548 mode=RGBA
- OPENED F10_coverage_ladders.png 4147x1820 mode=RGBA
- OPENED F11_first_served_common80.png 2898x2889 mode=RGBA
- OPENED F12_first_served_stressed.png 2962x2907 mode=RGBA
- OPENED F13_geographic_unlocks.png 1878x2461 mode=RGBA
- OPENED F14_unlock_mechanism.png 4146x2425 mode=RGBA
- OPENED F15_coverage_gains.png 4146x1820 mode=RGBA
- OPENED F16_reciprocity.png 4150x2178 mode=RGBA
- OPENED F17_soc_trajectory_eactros.png 4148x1936 mode=RGBA
- OPENED F18_soc_trajectory_volvo.png 4148x1936 mode=RGBA
- OPENED F19_operational_schedules.png 4181x1457 mode=RGBA
- OPENED F20_reserve_margins.png 4147x1877 mode=RGBA
- OPENED F21_terrain_location_elevation.png 3834x1999 mode=RGBA
- OPENED F22_terrain_power_limit.png 2980x1882 mode=RGBA
- OPENED F23_terrain_robustness.png 4147x1816 mode=RGBA
- OPENED F24_refrigeration_thermal.png 4154x1997 mode=RGBA
- OPENED F25_negative_outcomes.png 4285x2296 mode=RGBA

## Scientific QA notes

- Inspect each PNG at intended column width; OPENED below is file integrity only.
- Max two panels per figure; real Carto/OSM basemap on maps; no north arrow; no under-map footer.
- No AI vehicle-architecture schematics (author-owned).
- F11/F12 nesting verified in generator; F17/F18 traces from B3 certification rows.
- Limitations: DEM ≠ pavement; topological access ≠ HGV legality; restricted-model ≠ field feasibility.

## Verification issues from numeric checks

- none

## Render command

`python scripts/final_evidence/publication_viz/build_all.py`

## Map credit

Basemap: Esri WorldStreetMap (via contextily). Shown in documentation, not under figure panels.
