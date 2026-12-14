# Provenance and QA

**Git HEAD:** `cd57873faa55153e22f790dd921211871af0615e`

## Figure registry

| ID | output | dpi | width_mm | pixels | visual QA |
| --- | --- | --- | --- | --- | --- |
| D01_study_area | figures/D01_study_area.png | 600 | 180 | 3308x1851 | see below |
| D02_dataset_construction | figures/D02_dataset_construction.png | 600 | 180 | 3895x1417 | see below |
| D03_network_construction | figures/D03_network_construction.png | 600 | 180 | 3471x1974 | see below |
| D04_od_characteristics | figures/D04_od_characteristics.png | 600 | 180 | 3824x2466 | see below |
| D05_charging_candidates | figures/D05_charging_candidates.png | 600 | 180 | 5690x2144 | see below |
| D06_environmental_characterization | figures/D06_environmental_characterization.png | 600 | 180 | 3666x1739 | see below |
| M01_vehicle_energy_architecture | figures/M01_vehicle_energy_architecture.png | 600 | 180 | 3551x1543 | see below |
| M02_experimental_design | figures/M02_experimental_design.png | 600 | 180 | 3750x1514 | see below |
| R01_infrastructure_coverage | figures/R01_infrastructure_coverage.png | 600 | 180 | 3535x1634 | see below |
| R02_directional_feasibility | figures/R02_directional_feasibility.png | 600 | 180 | 3838x3535 | see below |
| R03_geographic_feasibility | figures/R03_geographic_feasibility.png | 600 | 180 | 4261x3279 | see below |
| R04_infrastructure_unlocks | figures/R04_infrastructure_unlocks.png | 600 | 180 | 3608x1981 | see below |
| R05_operational_trajectories | figures/R05_operational_trajectories.png | 600 | 180 | 3750x3563 | see below |
| R06_reserve_margins | figures/R06_reserve_margins.png | 600 | 180 | 3610x1739 | see below |
| R07_terrain_mechanism_and_robustness | figures/R07_terrain_mechanism_and_robustness.png | 600 | 180 | 3666x2172 | see below |
| R08_payload_soc_tested_points | figures/R08_payload_soc_tested_points.png | 600 | 180 | 3760x2976 | see below |
| R09_refrigeration_effects | figures/R09_refrigeration_effects.png | 600 | 180 | 3610x1739 | see below |

## Visual inspection log

- OK D01_study_area.png 3308x1851 mode=RGBA
- OK D02_dataset_construction.png 3895x1417 mode=RGBA
- OK D03_network_construction.png 3471x1974 mode=RGBA
- OK D04_od_characteristics.png 3824x2466 mode=RGBA
- OK D05_charging_candidates.png 5690x2144 mode=RGBA
- OK D06_environmental_characterization.png 3666x1739 mode=RGBA
- OK M01_vehicle_energy_architecture.png 3551x1543 mode=RGBA
- OK M02_experimental_design.png 3750x1514 mode=RGBA
- OK R01_infrastructure_coverage.png 3535x1634 mode=RGBA
- OK R02_directional_feasibility.png 3838x3535 mode=RGBA
- OK R03_geographic_feasibility.png 4261x3279 mode=RGBA
- OK R04_infrastructure_unlocks.png 3608x1981 mode=RGBA
- OK R05_operational_trajectories.png 3750x3563 mode=RGBA
- OK R06_reserve_margins.png 3610x1739 mode=RGBA
- OK R07_terrain_mechanism_and_robustness.png 3666x2172 mode=RGBA
- OK R08_payload_soc_tested_points.png 3760x2976 mode=RGBA
- OK R09_refrigeration_effects.png 3610x1739 mode=RGBA

## Visual QA notes (2026-12-14 pass)

- **D01** — Natural Earth Morocco locator inset; regional map adds land/water context from 110m admin outline; city labels offset; Oujda exclusion note retained.
- **D05** — Candidate classes (retained/topology OK vs matched-other vs opposite-carriageway); entrance/exit probe arrows on retained sites; Benguerir CA and Larache RT zoom insets.
- **R02** — Human vehicle/infra column labels; policy titles `common 80% SOC` / `mixed stressed policy`; ✓/× glyphs with categorical legend; reciprocal OD pairing.
- **R05** — Three declared B3 traces only; axis labels Distance (km) / SOC (—); 0–1 SOC; reserve line; min SOC as percent; no raw float dumps.
- **R08** — OD×vehicle facets; discrete R-T28c points; served/infeasible/LIMIT markers; I1 open vs I1_ac filled edge encoding.
- **R03/R04/R07/R09** — Display names for vehicles/terrain; unlock margins use pred→succ infra; eActros/Volvo colors `#0072B2` / `#D55E00`.
- **Limitations** — Coastline context uses Natural Earth 110m admin polygons (not survey coastline); D05 Benguerir AC has no separate D-T04 coordinate; R02 checkmarks need DejaVu Sans (Arial lacks U+2713); R05 suppresses per-charge text when >2 events; first render may fetch Natural Earth (cached in-process).

## Render command

`python scripts/final_evidence/publication_viz/build_all.py [--out PATH]`
