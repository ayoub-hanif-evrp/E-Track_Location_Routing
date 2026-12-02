# P2.2 — DEM raw vs processed sensitivity notes (partial, geometry-first)

**Date:** 2026-11-29  
**Protocol (predeclared):** `P2_2_dem_processing_protocol.md`  
**Tables:** `P2_2_dem_route_elevation_compare.csv`, `tables/dataset/P2_2_dem_raw_vs_processed_stats.csv`, `P2_2_arc_343a5225681579e5_investigation.csv`, `tables/dataset/D-T_P2_2_steep_arc_343a5225681579e5.csv`  
**Script:** `scripts/final_evidence/run_p2_2_dem_raw_processed_analysis.py`

## Scope completed in this pass

- Predeclared distance-window procedure (30 m / 90 m) **before** outcome review.
- Identical **shortest_distance** path geometry for Casa–Marrakech, Casa–Agadir, and reverse control **Marrakech–Casablanca**.
- Arc-level investigation of referee example `343a5225681579e5`.
- **No** optimization runs; **no** global grade clip; **no** manuscript edits.

## Arc `343a5225681579e5` (referee ~23% / 2.61 m)

| Quantity | Value |
|----------|-------|
| Role | Casablanca terminal `O` → `J13208408666` (~5.55 km) |
| Road class | **motorway** (62 OSM micro-edges; `decision_graph.json`) |
| DEM source | **copdem_glo30** per-arc (`dem_per_arc`) |
| Elevation range | 117.07–141.42 m; net Δz ≈ **−3.63 m** over arc |
| Fetch baseline | `step_m=150`, `smooth_window=5` (stored JSON) |
| Max \|grade\| all adjacent | **0.230** over **2.61 m**, Δz ≈ **0.60 m** at **s ≈ 5549 m** (arc terminus / junction sampling) |
| Max \|grade\| with Δs ≥ 5 m | **0.032** (QC `assess_terrain_quality` agrees: valid, max 3.2%) |
| Gravity-only work on spike (40 t) | ≈ **0.065 kWh** |
| Fixed-route traction (Casa–Rabat, dem vs flat, same geometry) | **6.65 vs 6.93 kWh** on this arc; **no** peak-motor flags in primary traces |

**Interpretation:** Short sub-resolution DSM wiggle at the motorway connector exit—not evidence of a sustained 23% pavement grade. Solver uses the smoothed stored profile; the spike is tiny in energy terms relative to whole-arc traction.

## Route-level raw vs processed (identical geometry)

Paths: ordered `shortest_distance` macro profiles from `elevation_profiles.py` (same arc order as graph inventory).

| OD | Length (m) | Ascent / descent (m) | Baseline max \|g\| (all / ≥5 m) | After 30 m window (≥5 m) | After 90 m window (≥5 m) |
|----|------------|----------------------|-----------------------------------|--------------------------|--------------------------|
| casa_marrakech | 236 272 | 1126 / 810 | **0.174** / 0.077 @ **1.68 m** spike | 0.077 | **0.046** |
| casa_agadir | 445 084 | 2636 / 2636 | 0.138 / 0.138 | 0.138 | 0.138 |
| marrakech_casa (control) | 222 809 | 698 / 1012 | 0.045 / 0.045 | 0.045 | 0.045 |

**Notes:**

- **Casa–Marrakech** is the only corridor here with a **sub-5 m anomalous spike** (>15% over 1.68 m) on the baseline chain; 30 m / 90 m distance smoothing removes it from reported max-grade metrics (≥5 m segments).
- **Casa–Agadir** reports one **5.1 m junction jump** (`64f3faedd8750af7`); gain/loss totals exclude junction jumps by protocol.
- **Marrakech–Casablanca** reverse control shows moderate grades (max ~4.5% over long segments) and no sub-50 m >15% spikes on this path.

### Limitation (explicit)

This pass applies **protocol 30 m / 90 m windows on the existing stored sample chain** (`baseline_fetch_ma5`). Full **independent raw** profiles at `step_m=30` without prior sample-index MA require a **re-fetch** from COP-DEM tiles (not executed here). Ascent/descent change only slightly where sub-metre spikes dominate (Casa–Marrakech).

## Existing DEM-vs-flat tooling (reuse for fixed-path energy)

Authoritative terrain mechanism evidence: `results/final_evidence/experiments/dem_vs_flat/` and `tables/results/R-T09_*`.

```text
python scripts/final_evidence/run_dem_vs_flat.py
```

- `route_mode=fixed_short`: identical path union; **terrain_mode** `dem` vs `flat` only.
- `route_mode=reoptimized_multi`: routing may confound terrain (labeled in R-T09).
- Cells: `casa_agadir`, `casa_marrakech`, `rabat_fes`, `casa_rabat` (eActros, cool, 5.3 t).
- Rebuild tables only: `python scripts/final_evidence/rebuild_dem_vs_flat_tables.py`

**Casa–Marrakech fixed_short @ 50% SOC:** historical **DEM INFEASIBLE / flat OPTIMAL** (see `dem_vs_flat_missions.csv`); feasibility gap is a candidate for processed-DEM sensitivity, not surveyed grade.

There is **no** checked-in script for **raw vs processed DEM** energy on identical paths (only dem vs flat). Injecting alternate profiles requires typed `terrain_profile_version` at **pre-prepare** (P0.2 API extension).

## Mission reoptimization — still needed?

| Question | Disposition |
|----------|-------------|
| Geometry / spike documentation | **Done** for this partial |
| Fixed-path **DEM vs flat** energy | **Already exists** (R-T09); reuse, do not rerun unless protocol changes |
| Fixed-path **raw vs processed DEM** energy | **Not implemented**; needs preparation hook + ≤12 cells |
| Full **reoptimize** under alternate DEM processing | **Deferred** until raw 30 m profiles are materialized and fingerprinted; not required to close *this* partial artifact |

**Recommendation:** Treat bounded mission reoptimization as **still needed for full P2.2 closure**, but **not** for this geometry-first partial. Prioritize alternate-profile injection on the Casa–Marrakech fixed_short infeasibility pair only if re-fetched raw/30 m windows materially change ascent or max grade (here: spike removal is plausible; net ascent change ≈ 0.15 m on 30 m window).

## Related evidence (unchanged baseline)

- R-T09 / R-Fig9: DEM vs flat mechanism (fixed route + reoptimized_multi).
- P1 steep-grade note: `executed_route_geometry/P1_steep_gradient_343a5225681579e5.md`.
- D-T03 / D-T05 elevation inventory for headline 14 ODs.