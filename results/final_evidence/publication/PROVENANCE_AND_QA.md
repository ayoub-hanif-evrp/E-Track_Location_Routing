# Provenance and QA

**Git HEAD:** `ec5849bc14b79fc22e7615235d76ce7a515b5e88`

## Figure registry

| ID | output | dpi | width_mm | pixels | visual QA |
| --- | --- | --- | --- | --- | --- |

## Visual inspection log

- OK D01_study_area.png 3826x2941 mode=RGBA
- OK D02_dataset_construction.png 4146x1934 mode=RGBA
- OK D03_network_construction.png 4132x1308 mode=RGBA
- OK D04_od_characteristics.png 4146x2904 mode=RGBA
- OK D05_charging_candidates.png 3991x2647 mode=RGBA
- OK D06_environmental_characterization.png 4146x1875 mode=RGBA
- OK M01_vehicle_energy_architecture.png 4179x1666 mode=RGBA
- OK M02_experimental_design.png 4145x3084 mode=RGBA
- OK R01_infrastructure_coverage.png 3535x1634 mode=RGBA
- OK R02_directional_feasibility.png 3838x3535 mode=RGBA
- OK R03_geographic_feasibility.png 3547x3435 mode=RGBA
- OK R04_infrastructure_unlocks.png 3608x1981 mode=RGBA
- OK R05_operational_trajectories.png 3750x3563 mode=RGBA
- OK R06_reserve_margins.png 3610x1739 mode=RGBA
- OK R07_terrain_mechanism_and_robustness.png 3666x2172 mode=RGBA
- OK R08_payload_soc_tested_points.png 3760x2976 mode=RGBA
- OK R09_refrigeration_effects.png 3610x1739 mode=RGBA

## Visual QA notes (2026-12-14 pass)

- **D01** — Projected Morocco CRS; Natural Earth 50m land/ocean; motorway casing hierarchy; north arrow + metric scale; Oujda muted.
- **D02** — Quantitative D-T02 counts only (no flowchart schema).
- **D03** — Aligned basemaps; path-union from node sequences; decision arcs overlaid.
- **D05** — Candidate classes + Benguerir/Larache insets with entrance/exit probes.
- **M01/M02** — Parameter bars and scenario matrix from configs/panel (schemas deferred to author).
- **R03** — Served vs not-served OD overlays on full motorway basemap at I0/I3.
- **Limitations** — Admin coastline (not hydro); DEM grades ≠ pavement survey; hypothetical chargers; HGV access unverified.

## Render command

`python scripts/final_evidence/publication_viz/build_all.py [--out PATH]`
