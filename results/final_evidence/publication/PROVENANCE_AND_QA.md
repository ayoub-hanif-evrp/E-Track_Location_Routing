# Provenance and QA

**Git HEAD:** `7b0410f691def896f7f91967d0d8284f202318a2`

## Figure registry

| ID | output | dpi | width_mm | pixels | visual decision |
| --- | --- | --- | --- | --- | --- |

## File integrity log

- OPENED F01_study_area_charging.png 4095x2808 mode=RGBA
- OPENED F02_dataset_decision_graph.png 4004x2063 mode=RGBA
- OPENED F04_infrastructure_coverage.png 4147x1819 mode=RGBA
- OPENED F05_first_served_matrix.png 4146x2987 mode=RGBA
- OPENED F06_geographic_unlocks.png 3871x2581 mode=RGBA
- OPENED F07_operational_trajectories.png 4143x4218 mode=RGBA
- OPENED F08_reserve_margins.png 4147x1935 mode=RGBA
- OPENED F09_terrain_mechanism.png 3666x3132 mode=RGBA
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
