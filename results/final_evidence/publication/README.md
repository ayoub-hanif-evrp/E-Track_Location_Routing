# E-Track Morocco — author-facing publication package

**Generated:** 2026-12-15 20:20 UTC · **commit** `e9b030b2fb398a59fbb01269abaaf31120b630d3`

Author-facing scientific figure package (≤2 panels each) plus grouped Markdown tables.
Captions are external to PNG panels. Numerics are frozen — no new optimization solves.
Map basemap: Esri WorldStreetMap via contextily. Attribution and caveats live here, not under panels.

Recommended main-paper figures emphasize energy accounting, charging–scheduling interaction,
reserve robustness and the seven strict infrastructure unlocks. Supplementary figures hold
controlled battery/physics sensitivities that support interpretation without claiming OEM ranking.

## Tables

- [DATASET_TABLES.md](DATASET_TABLES.md)
- [METHODOLOGY_TABLES.md](METHODOLOGY_TABLES.md)
- [RESULTS_TABLES.md](RESULTS_TABLES.md) — includes RT04 energy balance and RT09 sensitivity findings
- [VERIFICATION_TABLES.md](VERIFICATION_TABLES.md)
- [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md)
- [FIGURE_PLAN_25.md](FIGURE_PLAN_25.md)

## Recommended main-paper figures

### F01_study_area_map

![F01_study_area_map](figures/F01_study_area_map.png)

*Morocco study corridors (14 headline ODs) on Esri WorldStreetMap with retained candidates and Benguerir CA/AC + Larache.*

### F02_directional_candidates

![F02_directional_candidates](figures/F02_directional_candidates.png)

*Candidate sites colored by directed access status (entrance/exit topology).*

### F03_benguerir_ca_access

![F03_benguerir_ca_access](figures/F03_benguerir_ca_access.png)

*Benguerir CA local access: motorway, entrance (solid) and exit (dashed) edges from D-T04.*

### F04_benguerir_ac_access

![F04_benguerir_ac_access](figures/F04_benguerir_ac_access.png)

*Benguerir AC local access on the opposite carriageway.*

### F05_od_portfolio

![F05_od_portfolio](figures/F05_od_portfolio.png)

*Eighteen constructed ODs: shortest vs longest alternative length; Oujda rows muted.*

### F06_network_reduction_counts

![F06_network_reduction_counts](figures/F06_network_reduction_counts.png)

*Motorway → expanded → decision-graph node/arc counts (log scale).*

### F07_elevation_profiles

![F07_elevation_profiles](figures/F07_elevation_profiles.png)

*DEM elevation for Casablanca–Agadir and Rabat–Fès (not pavement survey).*

### F08_charging_taper

![F08_charging_taper](figures/F08_charging_taper.png)

*Research CCS taper vs constant-power duration on identical SOC intervals (R-T23b); modeled envelope, not a measured OEM curve.*

### F09_infrastructure_ladder

![F09_infrastructure_ladder](figures/F09_infrastructure_ladder.png)

*I0–I3 site ladder used in the 224-row panel.*

### F10_coverage_ladders

![F10_coverage_ladders](figures/F10_coverage_ladders.png)

*Served ODs / 14 under common 80% and mixed stressed dispatch.*

### F11_first_served_common80

![F11_first_served_common80](figures/F11_first_served_common80.png)

*First infrastructure rung serving each OD×vehicle (common 80%; nesting-verified).*

### F12_first_served_stressed

![F12_first_served_stressed](figures/F12_first_served_stressed.png)

*First infrastructure rung under mixed stressed SOC policy.*

### F13_geographic_unlocks

![F13_geographic_unlocks](figures/F13_geographic_unlocks.png)

*Continuous OD geometries for the seven strict common-protocol infrastructure unlocks.*

### F14_unlock_mechanism

![F14_unlock_mechanism](figures/F14_unlock_mechanism.png)

*Predecessor infeasible → successor feasible with charged site and reserve margin.*

### F15_coverage_gains

![F15_coverage_gains](figures/F15_coverage_gains.png)

*Stacked OD coverage gains attributed to each I-rung addition.*

### F16_reciprocity

![F16_reciprocity](figures/F16_reciprocity.png)

*First-served comparison for reciprocal OD pairs (A→B vs B→A).*

### F17_soc_trajectory_eactros

![F17_soc_trajectory_eactros](figures/F17_soc_trajectory_eactros.png)

*Matched U2: eActros Casa→Agadir · 80% · I1 · action-boundary SOC% vs executed distance.*

### F18_soc_trajectory_volvo

![F18_soc_trajectory_volvo](figures/F18_soc_trajectory_volvo.png)

*Matched U4: Volvo Casa→Agadir · 80% · I1 · action-boundary SOC% vs executed distance.*

### F19_operational_schedules

![F19_operational_schedules](figures/F19_operational_schedules.png)

*Matched U2/U4 driving / charging / waiting at common 80% departure SOC.*

### F20_reserve_margins

![F20_reserve_margins](figures/F20_reserve_margins.png)

*ECDF and vehicle strip of reserve margin (pp) for 97 unique verified feasible keys.*

### F21_terrain_location_elevation

![F21_terrain_location_elevation](figures/F21_terrain_location_elevation.png)

*First peak-power failure pin and DEM elevation near failure.*

### F22_terrain_power_limit

![F22_terrain_power_limit](figures/F22_terrain_power_limit.png)

*Required motor power vs peak/continuous limits at the first failure.*

### F23_terrain_robustness

![F23_terrain_robustness](figures/F23_terrain_robustness.png)

*MA30/MA90 reopt outcome counts and fixed-itinerary replay pass/fail.*

### F24_refrigeration_thermal

![F24_refrigeration_thermal](figures/F24_refrigeration_thermal.png)

*Cool refrigeration energy and hot charge-duration off→on pairs.*

### F25_payload_matrix

![F25_payload_matrix](figures/F25_payload_matrix.png)

*Full R-T28c categorical payload–SOC–infrastructure tested matrix (15 OPTIMAL / 48 INFEASIBLE / 1 LIMIT).*

### F26_energy_decomposition

![F26_energy_decomposition](figures/F26_energy_decomposition.png)

*Matched U2/U4 Casa→Agadir signed energy waterfall with magnified aux/refrigeration; balance residual 0.*

### F27_corridor_energy_intensity

![F27_corridor_energy_intensity](figures/F27_corridor_energy_intensity.png)

*Paired net kWh/km for jointly served I3 · 80% · 5.3 t B3-certified missions.*

### F28_charging_derate_schedule

![F28_charging_derate_schedule](figures/F28_charging_derate_schedule.png)

*85% charge-power derate durations and eActros 80% charge↔wait stationary substitution. Both treatments schedule_valid (R-T36); HOS clocks are not equated with legally qualifying breaks solely from wait minutes.*

### F31_reserve_sensitivity

![F31_reserve_sensitivity](figures/F31_reserve_sensitivity.png)

*Corrected 10%/15% reserve boundary missions and Step-6 reopt vs fixed-itinerary replay.*

## Supplementary figures

### F29_battery_capacity_controls

![F29_battery_capacity_controls](figures/F29_battery_capacity_controls.png)

*Equal-SOC vs equal-initial vs equal-dispatchable battery controls (D2; hypothetical 600 kWh).*

### F30_physics_sensitivity

![F30_physics_sensitivity](figures/F30_physics_sensitivity.png)

*eActros Casa–Marrakech 80% min-SOC deltas under unequal physical perturbations (R-T41) — not a standardized global ranking.*

## Reproduce

```bash
python scripts/final_evidence/publication_viz/build_all.py
```

## Notes

- Basemap tiles require network on first render (cached by contextily).
- Vehicle architecture drawings are author-owned — not generated here.
- Legacy presentation PNGs: archive/historical_results/.
- Do not promote historical direction-blind or withdrawn placement claims as current-protocol evidence.
