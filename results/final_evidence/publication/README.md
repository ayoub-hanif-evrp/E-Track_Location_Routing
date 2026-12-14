# E-Track Morocco — author-facing publication package

**Generated:** 2026-12-14 21:48 UTC · **commit** `ec5849bc14b79fc22e7615235d76ce7a515b5e88`

Start here for figures and Markdown tables derived from frozen `results/final_evidence/` (no solver runs). Captions are external to PNG panels.

## Tables

- [DATASET_TABLES.md](DATASET_TABLES.md) — DT01–DT07
- [METHODOLOGY_TABLES.md](METHODOLOGY_TABLES.md) — MT01–MT05
- [RESULTS_TABLES.md](RESULTS_TABLES.md) — RT01–RT09
- [VERIFICATION_TABLES.md](VERIFICATION_TABLES.md) — RT10
- [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md) — sources, render command, visual QA

## Figures (scientific order)

### D01_study_area

![D01_study_area](figures/D01_study_area.png)

*Morocco motorway study extent and headline city anchors; Oujda-related excluded ODs noted.*

### D02_dataset_construction

![D02_dataset_construction](figures/D02_dataset_construction.png)

*Verified network-stage counts (D-T02) and inventory metrics.*

### D03_network_construction

![D03_network_construction](figures/D03_network_construction.png)

*Expanded graph, path union, and decision-graph reduction (D-T02).*

### D04_od_characteristics

![D04_od_characteristics](figures/D04_od_characteristics.png)

*Eighteen directional ODs: shortest vs alternative route lengths.*

### D05_charging_candidates

![D05_charging_candidates](figures/D05_charging_candidates.png)

*Matched hypothetical charger sites (unmatched not geocoded).*

### D06_environmental_characterization

![D06_environmental_characterization](figures/D06_environmental_characterization.png)

*Representative elevation/grade inputs (not pavement survey).*

### M01_vehicle_energy_architecture

![M01_vehicle_energy_architecture](figures/M01_vehicle_energy_architecture.png)

*Configuration A vehicle pack parameters (installed/usable energy and peak power).*

### M02_experimental_design

![M02_experimental_design](figures/M02_experimental_design.png)

*Scenario matrix: mean served rate by OD × infrastructure for each vehicle pack.*

### R01_infrastructure_coverage

![R01_infrastructure_coverage](figures/R01_infrastructure_coverage.png)

*Infrastructure ladder coverage (two estimands; descriptive).*

### R02_directional_feasibility

![R02_directional_feasibility](figures/R02_directional_feasibility.png)

*Categorical 14×8 feasibility matrices by dispatch policy.*

### R03_geographic_feasibility

![R03_geographic_feasibility](figures/R03_geographic_feasibility.png)

*Geographic served vs reference geometry at 80% SOC (I0/I3).*

### R04_infrastructure_unlocks

![R04_infrastructure_unlocks](figures/R04_infrastructure_unlocks.png)

*Seven strict unlocks: site counts and reserve margins (pp).*

### R05_operational_trajectories

![R05_operational_trajectories](figures/R05_operational_trajectories.png)

*Certified B3 SOC vs distance for representative traces.*

### R06_reserve_margins

![R06_reserve_margins](figures/R06_reserve_margins.png)

*ECDF and strip plot of unique served-key margins.*

### R07_terrain_mechanism_and_robustness

![R07_terrain_mechanism_and_robustness](figures/R07_terrain_mechanism_and_robustness.png)

*Agadir mechanism profiles and matched DEM robustness counts.*

### R08_payload_soc_tested_points

![R08_payload_soc_tested_points](figures/R08_payload_soc_tested_points.png)

*R-T28c discrete payload/SOC test grid (no smoothed frontier).*

### R09_refrigeration_effects

![R09_refrigeration_effects](figures/R09_refrigeration_effects.png)

*Matched cool trace energy and hot charge-duration pairs.*

## Reproduce

```bash
python scripts/final_evidence/publication_viz/build_all.py
```
