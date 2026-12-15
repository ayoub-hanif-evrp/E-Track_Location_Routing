# Provenance and QA

**Git HEAD:** `bda73a34adb188731c5e06b581b619a8e656f203`

## Figure registry

| ID | output | dpi | width_mm | pixels | visual decision |
| --- | --- | --- | --- | --- | --- |
| F01_study_area_charging | figures/F01_study_area_charging.png | 600 | 180 | 4095x2808 | ACCEPT — separate Benguerir CA/AC coords; entrance/exit edge sequences in tight insets; retained candidates neutral |
| F02_dataset_decision_graph | figures/F02_dataset_decision_graph.png | 600 | 180 | 4004x2063 | ACCEPT — verified counts + local contraction example (not triplicate national maps) |
| F03_vehicle_architecture | figures/F03_vehicle_architecture.png | 600 | 180 | 4183x1939 | ACCEPT — config-A schematic + research taper envelopes; parameters in methodology tables |
| F04_infrastructure_coverage | figures/F04_infrastructure_coverage.png | 600 | 180 | 4147x1819 | ACCEPT — ladders match regression (11–14 / 9–13 / 9–11 / 7–8) |
| F05_first_served_matrix | figures/F05_first_served_matrix.png | 600 | 180 | 4146x2987 | ACCEPT — nesting-verified compression; mixed stressed ≠ universal 50% |
| F06_geographic_unlocks | figures/F06_geographic_unlocks.png | 600 | 180 | 3548x2484 | ACCEPT — schematic offset OD arrows for seven unlocks; not edge-feasibility coloring |
| F07_operational_trajectories | figures/F07_operational_trajectories.png | 600 | 180 | 4143x4218 | ACCEPT — B3-certified traces; distance for elev/SOC; time for schedule; min SOC not forced to destination |
| F08_reserve_margins | figures/F08_reserve_margins.png | 600 | 180 | 4147x1935 | ACCEPT — 97-key ECDF; unlocks starred; bins 10/11/76 |
| F09_terrain_mechanism | figures/F09_terrain_mechanism.png | 600 | 180 | 3666x3058 | ACCEPT — peak-power first failure on Agadir corridor; MA30/MA90 elevation; separate 20/16/18 denominators |
| F10_refrigeration_thermal | figures/F10_refrigeration_thermal.png | 600 | 180 | 4157x1997 | ACCEPT — matched cool energies + hot 58→60 / 46→48; no feasibility reversal |
| S01_od_characterization | figures/S01_od_characterization.png | 600 | 180 | 4143x2783 | ACCEPT — 18 ODs with Oujda muted |
| S02_environmental_characterization | figures/S02_environmental_characterization.png | 600 | 180 | 4146x1814 | ACCEPT — DEM profile + grade histogram (extreme grades retained) |
| S03_payload_soc_matrix | figures/S03_payload_soc_matrix.png | 600 | 180 | 4150x2787 | ACCEPT — discrete 64-cell R-T28c matrix; no interpolated frontier |

## File integrity log

- OPENED F01_study_area_charging.png 4095x2808 mode=RGBA
- OPENED F02_dataset_decision_graph.png 4004x2063 mode=RGBA
- OPENED F03_vehicle_architecture.png 4183x1939 mode=RGBA
- OPENED F04_infrastructure_coverage.png 4147x1819 mode=RGBA
- OPENED F05_first_served_matrix.png 4146x2987 mode=RGBA
- OPENED F06_geographic_unlocks.png 3548x2484 mode=RGBA
- OPENED F07_operational_trajectories.png 4143x4218 mode=RGBA
- OPENED F08_reserve_margins.png 4147x1935 mode=RGBA
- OPENED F09_terrain_mechanism.png 3666x3058 mode=RGBA
- OPENED F10_refrigeration_thermal.png 4157x1997 mode=RGBA
- OPENED S01_od_characterization.png 4143x2783 mode=RGBA
- OPENED S02_environmental_characterization.png 4146x1814 mode=RGBA
- OPENED S03_payload_soc_matrix.png 4150x2787 mode=RGBA

## Scientific QA notes

- Inspect each PNG at intended column width; OPENED below is file integrity only, not scientific acceptance.
- F01 Benguerir CA/AC use separate D-T04 lon/lat; entrance/exit geometries from edge ID lists.
- F05 compressed matrix requires nesting verification (implemented in generator).
- F07 traces resolved via B3_SERVED_KEY_CERTIFICATION (exact rows), not filename globs.
- F08 uses 97 unique physical keys; unlocks marked from STRICT_INFRA_UNLOCKS.
- Limitations: DEM ≠ pavement; topological access ≠ HGV legality; hypothetical chargers; restricted-model feasibility ≠ field feasibility.

## Verification issues from numeric checks

- none

## Render command

`python scripts/final_evidence/publication_viz/build_all.py`

## Superseded outputs removed

Legacy D01–D06, M01–M02, R01–R09 publication PNGs deleted after F/S package validation.
