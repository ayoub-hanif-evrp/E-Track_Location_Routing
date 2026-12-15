# E-Track Morocco — author-facing publication package

**Generated:** 2026-12-15 17:42 UTC · **commit** `b371249b1445c3dd0abbc9b90dd4c72f1b743a1f`

Principal and supplementary figures for the manuscript, plus grouped Markdown tables.
Captions are external to PNG panels. Numerics are frozen — no new optimization solves.

## Tables

- [DATASET_TABLES.md](DATASET_TABLES.md)
- [METHODOLOGY_TABLES.md](METHODOLOGY_TABLES.md)
- [RESULTS_TABLES.md](RESULTS_TABLES.md)
- [VERIFICATION_TABLES.md](VERIFICATION_TABLES.md)
- [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md)

## Principal figures

### F01_study_area_charging

![F01_study_area_charging](figures/F01_study_area_charging.png)

*National study corridors (14 headline ODs), retained directional candidates, and Benguerir CA/AC + Larache; local access topology is S04.*

### F02_dataset_decision_graph

![F02_dataset_decision_graph](figures/F02_dataset_decision_graph.png)

*Verified motorway → expanded → decision-graph node/arc counts on a log scale (absolute annotations).*

### F04_infrastructure_coverage

![F04_infrastructure_coverage](figures/F04_infrastructure_coverage.png)

*Served directional ODs out of 14 under common 80% SOC and mixed stressed dispatch (I0–I3).*

### F05_first_served_matrix

![F05_first_served_matrix](figures/F05_first_served_matrix.png)

*Nesting-verified first infrastructure configuration serving each OD×vehicle (— = not served through I3).*

### F06_geographic_unlocks

![F06_geographic_unlocks](figures/F06_geographic_unlocks.png)

*Continuous shortest-OD geometries for the seven strict infrastructure unlocks with Benguerir CA/AC and Larache markers.*

### F07_operational_trajectories

![F07_operational_trajectories](figures/F07_operational_trajectories.png)

*Two B3-certified missions: action-boundary SOC vs distance (thin DEM context) and driving/charging schedules.*

### F08_reserve_margins

![F08_reserve_margins](figures/F08_reserve_margins.png)

*Empirical CDF and vehicle strip of reserve margin (pp) for 97 unique certified feasible keys; unlocks highlighted.*

### F09_terrain_mechanism

![F09_terrain_mechanism](figures/F09_terrain_mechanism.png)

*Casablanca–Agadir first peak-power failure pin, DEM elevation near failure, and required vs peak/continuous motor power.*

### F10_refrigeration_thermal

![F10_refrigeration_thermal](figures/F10_refrigeration_thermal.png)

*Matched cool refrigeration off→on energies and hot charge-duration off→on pairs (no feasibility reversal).*

## Supplementary figures

### S01_od_characterization

![S01_od_characterization](figures/S01_od_characterization.png)

*All 18 constructed directional ODs: shortest vs longest alternative lengths; Oujda-related rows muted.*

### S02_environmental_characterization

![S02_environmental_characterization](figures/S02_environmental_characterization.png)

*DEM elevation profiles for Casa–Agadir and Rabat–Fès plus combined segment grade histogram (not pavement survey).*

### S03_payload_soc_matrix

![S03_payload_soc_matrix](figures/S03_payload_soc_matrix.png)

*Discrete R-T28c tested payload/SOC/infrastructure outcomes (no interpolated frontier).*

### S04_benguerir_access_topology

![S04_benguerir_access_topology](figures/S04_benguerir_access_topology.png)

*Benguerir CA and AC entrance/exit edge sequences from D-T04 at local readable scale.*

## Reproduce

```bash
python scripts/final_evidence/publication_viz/build_all.py
```

## Handover notes

- Main paper: see FIGURE_PLAN_25.md (recommended spine ~10–12; no AI architecture schemas).
- Supplement: S01–S04 and additional SI ideas in FIGURE_PLAN_25.md.
- Legacy presentation PNGs live under archive/historical_results/.
