# P2.2 — Predeclared DEM distance-based resampling protocol

**Status:** Frozen **before** P2.2 feasibility / energy outcomes (referee corrective campaign 2026-11-29).  
**Product:** Copernicus **GLO-30** DSM (~30 m posting), [COP-DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).  
**Claim boundary:** Elevation along **ordered graph geometry** is a model input sensitivity; not surveyed pavement grade.

## 1. Definitions

| Term | Meaning |
|------|---------|
| **Raw sample** | Bilinear (or nearest) DSM height at each densified `(lon, lat)` along the macro/micro polyline; **no** grade clip; NaNs retained. |
| **Along-route distance** | Cumulative WGS84 geodesic metres from arc origin (`s=0` at macro start). |
| **Junction rule** | Per-arc profiles are stitched in path order; elevation jumps at macro boundaries are **diagnosed** but excluded from route-level gain/loss totals (same as `elevation_profiles.py`). Endpoints of each macro are **not** duplicated when stitching (drop first sample of continuation arcs). |
| **Missing segment** | If no `arc_{id}.json` exists, advance distance by graph `length_m` only; do **not** invent heights. |

## 2. Densification (shared)

1. Build `LineString` from ordered path nodes (executed trace or frozen shortest-path union cell).
2. Densify at **`step_m = 30`** (one nominal GLO-30 pixel scale along the route).
3. Sample COP-DEM GLO-30 tiles already cached under `data/raw/dem/glo30/` (no new global clip).

## 3. Nominal processed profile (30 m window)

**Window:** centred **distance-based** moving average of elevation with full width **30 m** along-route (`w_nom = 30`).

- For each sample index `i` at distance `s_i`, average all raw elevations with `|s_j - s_i| ≤ 15 m` (inclusive), ignoring NaNs.
- If no finite neighbours, keep raw value at `i`.
- **Grade for QC:** `|Δz|/Δs` on consecutive processed samples; segments with `Δs < 5 m` are ignored for **max-grade reporting** only (numeric stability), not for energy tables.

## 4. Sensitivity processed profile (90 m window)

Same procedure as §3 with **`w_sens = 90`** (`|s_j - s_i| ≤ 45 m`).

**Rationale:** 3× native posting; tests stronger low-pass without tying the window to solver feasibility.

## 5. Historical baseline (unchanged in this campaign)

The frozen multiroute physics baseline remains **`step_m = 150`**, **`smooth_window = 5` samples** (sample-index moving average at fetch time; see `fetch_corridor_dem.sample_route` and stored `meta.smooth_window` in `arc_*.json`). P2.2 comparisons label this **`baseline_fetch_ma5`**; it is **not** silently rewritten.

## 6. Explicit exclusions

- **No** global or per-route grade clipping to restore feasibility.
- **No** invented surveyed grades or pavement offsets.
- **No** modification of historical R-T09 DEM-vs-flat runs without a separate disposition.

## 7. Analysis outputs (geometry-first)

For each frozen path (identical arc sequence):

1. Route length, ascent, descent, net Δz.
2. Max \|grade\| with `Δs ≥ 5 m` and with all adjacent samples (raw spike diagnostic).
3. Longest anomalous segment with \|grade\| > 15 % and length < 50 m (DSM artefact flag).
4. Optional fixed-trace energy: only via existing `scripts/final_evidence/run_dem_vs_flat.py` (`route_mode=fixed_short`); separate **raw/processed terrain injection** is future work requiring typed `terrain_profile_version` in preparation.

## 8. Paired mission budget (full P2.2 completion)

Up to **12** paired optimizations (raw vs processed **or** baseline vs 30 m vs 90 m) on Casa–Marrakech, Casa–Agadir, and one reverse/mountainous control **after** geometry tables. Reoptimization is **not** part of this predeclaration.