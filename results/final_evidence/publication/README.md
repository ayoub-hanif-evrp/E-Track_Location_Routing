# E-Track Morocco — author-facing publication package

**Generated:** 2026-12-15 17:36 UTC · **commit** `7b0410f691def896f7f91967d0d8284f202318a2`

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

*Moroccan study corridors with retained directional charging candidates; Benguerir CA/AC insets show inventory coordinates and entrance/exit edge sequences.*

### F02_dataset_decision_graph

![F02_dataset_decision_graph](figures/F02_dataset_decision_graph.png)

*Verified network-stage counts and a local contraction example from OSM nodes to retained decision endpoints.*

### F04_infrastructure_coverage

![F04_infrastructure_coverage](figures/F04_infrastructure_coverage.png)

*Served directional ODs out of 14 under common 80% SOC and mixed stressed dispatch (I0–I3).*

### F05_first_served_matrix

![F05_first_served_matrix](figures/F05_first_served_matrix.png)

*Nesting-verified first infrastructure configuration serving each OD×vehicle (— = not served through I3).*

### F06_geographic_unlocks

![F06_geographic_unlocks](figures/F06_geographic_unlocks.png)

*Three added directional sites and schematic offset OD arrows for the seven strict infrastructure unlocks.*

### F07_operational_trajectories

![F07_operational_trajectories](figures/F07_operational_trajectories.png)

*Two B3-certified traces: elevation context, action-boundary SOC, and driving/charging time schedule.*

### F08_reserve_margins

![F08_reserve_margins](figures/F08_reserve_margins.png)

*Empirical CDF and vehicle strip of reserve margin (pp) for 97 unique certified feasible keys; unlocks highlighted.*

### F09_terrain_mechanism

![F09_terrain_mechanism](figures/F09_terrain_mechanism.png)

*Agadir-corridor context, DEM elevation profile, first-failure/power summary, and C4 matched robustness counts.*

### F10_refrigeration_thermal

![F10_refrigeration_thermal](figures/F10_refrigeration_thermal.png)

*Matched cool refrigeration off→on energies and hot charge-duration off→on pairs (no feasibility reversal).*

## Supplementary figures

### S01_od_characterization

![S01_od_characterization](figures/S01_od_characterization.png)

*All 18 constructed directional ODs: shortest vs longest alternative lengths; Oujda-related rows muted.*

### S02_environmental_characterization

![S02_environmental_characterization](figures/S02_environmental_characterization.png)

*Representative elevation profile and segment grade histogram (DEM-derived, not pavement survey).*

### S03_payload_soc_matrix

![S03_payload_soc_matrix](figures/S03_payload_soc_matrix.png)

*Discrete R-T28c tested payload/SOC/infrastructure outcomes (no interpolated frontier).*

## Reproduce

```bash
python scripts/final_evidence/publication_viz/build_all.py
```

## Handover notes

- Main paper: see FIGURE_PLAN_25.md (recommended spine ~10–12; no AI architecture schemas).
- Supplement: S01–S03 and additional SI ideas in the plan.
- Legacy presentation PNGs live under archive/historical_results/.
