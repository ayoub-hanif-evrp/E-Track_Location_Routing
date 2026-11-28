# Geometry QA — closure 2026-11-28 new witnesses

## Scope
- New P2/P3 main plots (R-Fig13/14) are **coverage aggregates**, not route polylines.
- Casa–Tangier HOS witness is a **frozen itinerary replay**, not a new DEM route draw.
- Geometry QA therefore reuses the authoritative executed-route audit and documents
  endpoints / parent-slice / length outliers for related corridors.

- executed_route_summary rows: **45**
- min geometry_coverage_frac: **1.000000**
- total n_dem_parent_slice: **95**
- length quartiles (route_length_m): {0.5: 246799.589550382, 0.95: 442323.5432902761, 0.99: 445616.1383569876}
- `casa_tangier` audit rows: 2
- `casa_agadir` audit rows: 3
- `casa_marrakech` audit rows: 3
- `agadir_casa` audit rows: 1
- Steep-gradient context retained: raw **23% / 2.61 m** (see P1 steep note).

## Casa–Tangier witness
- rows: 8
- columns: ['od_id', 'vehicle_key', 'soc_frac', 'infra_label', 'installed', 'protocol_fp', 'hos_rounding', 'experiment', 'time_step_min', 'status', 'objective', 'discrete_replay_ok']
- drive_min_phys: [266.15170965510487, 266.15170965510487, 266.15170965510487, nan, 266.15170965510487, 266.15170965510487, 266.15170965510487, nan]
- status: ['OPTIMAL', 'OPTIMAL', 'OPTIMAL', 'LIMIT_REACHED', 'OPTIMAL', 'OPTIMAL', 'OPTIMAL', 'LIMIT_REACHED']
- schedule_ok: [True, True, nan, nan, True, True, nan, nan]
