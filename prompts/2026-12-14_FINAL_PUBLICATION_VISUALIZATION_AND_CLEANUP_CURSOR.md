# Final scientific visualization, Markdown tables and removal of superseded outputs — Cursor execution specification

**Audit basis:** E-Track_Location_Routing, `main` at `cd57873faa55153e22f790dd921211871af0615e`, 2026-12-14. Verify the actual HEAD before work. This instruction synthesizes REVIEW1(3).txt and REVIEW2(2).txt, the previous scientific freeze, independent checks of current source tables and plotting scripts, and publication-artwork guidance. It supersedes earlier presentation requirements, not the research preservation constraint.

## 0. Mission and non-negotiable boundaries

This is the **final visualization and publication asset phase**, not a new scientific campaign. The research and main numerical experiments are frozen. Execute the work, do not merely propose a plan. The researcher wants a small, coherent set of excellent scientific figures and actual Markdown tables, not a collection of software diagnostic exports. Rebuild the current presentation from authoritative numerical/geographical data. Remove old publication outputs after replacement and verification.

- **Only `.png` figures and `.md` documents/tables in the author-facing publication directory.** No SVG, PDF, EPS, TIFF, JPEG, HTML, CSV, JSON, XLSX, PPTX or DOCX presentation exports there. Markdown tables must be native pipe tables, not screenshots. Keep existing numerical CSV/JSON evidence, traces, data, manifests, and Python generators outside the presentation layer. Metadata needed by CI remains machine-readable outside it. This format rule does not apply to existing research datasets, code, or protected manuscript files.
- Preserve Path A, MRLS, optimization objective and formulation, production physics, charging/refrigeration, graph and terrain data, configs, assumptions, all valid numerical records, and the entire `paper/` directory byte-for-byte. No additional optimization solves, no rerun of 39/97/224, no new optimization methods. Plotting, deterministic aggregation, reconstructing geometry from pinned inputs, read-only analysis, and required regression tests/smoke replays are permitted. If required evidence cannot be recovered from existing artifacts, show NA or omit the unsupported panel; never simulate new results to fill a graphic.
- Work on a dedicated branch `research/publication-visualization-final`; do not merge without researcher approval. Establish a clean baseline, verified recoverable commit/tag and backup before deletion; protect uncommitted/untracked researcher work. Do not rewrite Git history, publish new releases, alter licensing, or change the manuscript.
- The final deliverable is a genuine replacement of the current visual package. No copied F01 map passed off as new, no repeated versions of every chart, no proliferation of MD reports. No artificial exaggeration of small refrigeration effects or omission of unfavorable terrain outcomes.

## 1. What the two reviews agree on, and decisions adopted

Both reviews recommend strong dataset characterization before the results, geographically grounded maps, genuine operational trajectories, categorical feasibility, matched thermal comparisons, and clearer mechanisms rather than generic counts. Both propose roughly 17 figure assets, not 17 compulsory main-paper figures. REVIEW1 recommends 22 tables and explicitly separates terrain mechanism from terrain robustness; REVIEW2 proposes 12 principal tables, an unlock-margin figure, and 6 dataset + 2 vehicle/method + 9 results figures. The optimal synthesis is **17 PNGs, 22 logical tables in four grouped Markdown documents**, with a short README/caption index and provenance in MD. Terrain mechanism and robustness share one carefully structured figure and a more complete table; the strict-unlock figure is retained because it links sites to narrow margins. Verification belongs in tables, not decorative charts. If a complex multipanel figure cannot remain legible, move its secondary panel into an existing supplementary table rather than create many redundant figures. The count is a design target, not a mandate to fabricate missing data.

Important refinements based on current repository checks:

| Review point | Correct execution |
|---|---|
| 11 vs 12 candidate locations | D-T04/D-T06 distinguish 19 directional inventory rows, 12 matched OSM locations with coordinates, 11 entrance+exit, 1 opposite-carriageway-only, 7 unmatched, and 9 retained headline pool (recount). None independently confirmed legal HGV access. Not a contradiction if predicates differ. |
| 0 grades >20% vs approximately 23% | D-T06 records an arc-level check (0), whereas D-T03 has 0.229534 in **three** OD rows: Casablanca→Oujda, Casablanca→Rabat, Casablanca→Tangier, shared arc `343a5225681579e5`. Two are headline rows. Inspect exact sampling, grade definitions, source versions and counting units; do not assume which is correct or alter the underlying dataset. Report discrepancy and unresolved physical interpretation. |
| 14 vs 18 directional ODs | All 18 constructed ODs and 36 route records belong in dataset characterization; identify four Oujda-related excluded ODs. Results use only the 14 headline directions. No national freight representativeness. |
| 224 vs 136 | 224 policy rows, 136 distinct numeric keys; 88 repetitions due to mixed stressed policy. Show both denominators and no inferential independence claim. |
| Seven unlock margins | Recalculate from unrounded `succ_replay_min_soc` in FC STRICT_INFRA_UNLOCKS. Against reserve 0.10, the seven margins are approximately 1.823, 1.956, 1.465, 2.685, 2.818, 3.189, 1.313 percentage points. All seven <5 pp and four <2 pp. Never threshold after rounding. |
| Payload envelope | R-T28c currently contains 64 cells, 15 OPTIMAL, 48 INFEASIBLE, 1 LIMIT_REACHED, payloads 10/15 t, SOC 50/80%, OD set Casablanca→Marrakech, Casablanca→Agadir, Agadir→Casablanca, Casablanca→Tangier; tags I0, I1, I1_ac, I2. Verify served flags; do not collapse different tag meanings or pool across SOC. Separate R-T28c_soc_brackets historical diagnostic, not a merged frontier. |
| Current F01 and F10 | F01 is copied from an older map according to source map. Rebuild from data. F10's max payload aggregation hides conditions; replace with discrete tested-point plot. |
| Old map bugs | `plot_d_figure1_study_area.py` strides through edges and uses approximate scale; `plot_d_figure3_od_routes.py` checks `shortest` despite source `shortest_distance`. Fix in new display pipeline, verify actual method values and complete geometry. |
| Physical verification | Two independent analytical flat-road calculations agree with production under matched equations; no empirical accuracy or external simulator validation. 38/38 oracle and 97/97 witnesses are not general optimality. |

## 2. Output architecture (replace, do not duplicate)

Use the existing `results/final_evidence/publication/` as the single author-facing location. Adopt this exact compact structure; no additional campaign subtree. Group tables by section rather than creating a separate MD for every table. Existing cleanup/history records move outside publication if needed and remain recoverable.

```
publication/
  README.md                       # start here, figure index, links and captions
  DATASET_TABLES.md                # DT01–DT07
  METHODOLOGY_TABLES.md            # MT01–MT05
  RESULTS_TABLES.md                # RT01–RT09
  VERIFICATION_TABLES.md           # RT10 + concise qualifications / supplementary evidence
  PROVENANCE_AND_QA.md             # source mapping, generation commands, visual receipts, remaining issues
  figures/
    D01_study_area.png
    D02_dataset_construction.png
    D03_network_construction.png
    D04_od_characteristics.png
    D05_charging_candidates.png
    D06_environmental_characterization.png
    M01_vehicle_energy_architecture.png
    M02_experimental_design.png
    R01_infrastructure_coverage.png
    R02_directional_feasibility.png
    R03_geographic_feasibility.png
    R04_infrastructure_unlocks.png
    R05_operational_trajectories.png
    R06_reserve_margins.png
    R07_terrain_mechanism_and_robustness.png
    R08_payload_soc_tested_points.png
    R09_refrigeration_effects.png
```

README embeds all final PNGs in scientific order, with external captions (one caption per figure, panel-level definitions, study scope). Link tables via headings. Do not duplicate full tables across files. No separate long reports per figure. One `PROVENANCE_AND_QA.md` table maps each figure/panel/table ID to exact source paths (repository-relative POSIX paths), source commit/hash, columns, filter, units, aggregation, denominator, plot function, dimensions/dpi and status. It should also contain cleanup summary and remaining limitations. Existing `CLEANUP_LEDGER.csv`, `TABLE_FIGURE_SOURCES.csv` if retained for tooling live under e.g. `results/final_evidence/manifests/` with updated paths, never inside publication. Machine-readable scientific release manifest remains outside. Use one reproducible entry point (adapt `scripts/final_evidence/build_final_publication_results.py` or a small importable module set), supports explicit `--out` to scratch for test generation, no solver calls. Pin visualization dependencies compatibly; record any visualization-only dependencies and basemap snapshot/hash/license. Deterministic figure selection and stable order; avoid timestamp-induced content churn.

## 3. Shared design and quality rules

Design at journal-column size, not fullscreen screenshot size. Use 85–90 mm single and 170–180 mm double column widths where readable; 600 dpi default for mixed scientific plots/maps (180 mm ≈ 4252 px, 90 mm ≈ 2126 px); 1000 dpi when fine pure raster line art genuinely needs it, render natively. Do not upscale old raster images or simply edit DPI metadata. Record actual pixel sizes and physical widths; inspect downscaled images at final size. These are project output standards, not a universal journal submission rule. Actual journal submission format may differ; maintain scripts for later export. White figure canvas, pale muted geographic land/water, single consistent sans-serif typeface (Arial or available equivalent), labels ~8–10 pt at print size, bold (a), (b), no giant titles, no prose inside panels, no raw IDs, no decorative backgrounds, no redundant gridlines. Legends must not obscure data. External captions in Markdown; do not use figure-number text as plot title. Use consistent vehicle colors (eActros blue `#0072B2`, Volvo orange `#D55E00`), dispatch line styles/markers, and separate categorical status symbols (served green/blue circle, infeasible orange cross, LIMIT gray triangle, not evaluated hollow square, replay-failed distinct outlined mark). Use a perceptually ordered map for genuinely continuous values and categorical discrete legend for statuses. Test grayscale and color-vision deficiency; use symbols/hatching not color alone. Keep comparison axes/units fixed, use no misleading truncated bar axis, use dot plots and zero-centered difference axes for small effects. No confidence intervals or probabilities for deterministic scenario coverage. Keep values at useful precision, thresholds before rounding. Mark unavailable with `—` and note why; a zero is a known zero only, not absent trace or missing energy.

### Cartography

Restore pinned graph with existing hash-verified procedure; use actual OSM edge geometries/ordered route members, not generated paths, approximate hand-drawn ramps or straight lines represented as routes. Inspect `data/metadata/multiroute_graph_archive_pin.json`, `data/processed/multiroute/decision_graph.json`, `path_alternatives.csv`, `data/processed/candidate_sites.csv`, and D-T04 entrance/exit IDs. Use GeoPandas/Shapely/PyProj/Matplotlib or equivalent. Reproject from known source CRS into documented suitable regional projected CRS; local metric CRS for zooms; compute scale bars geodesically or from validated local projected distances, avoid Web Mercator distortion. True north where needed and consistent orientation, matched geographic extents for comparison maps, accurate coastline, water/land, traceable neutral boundary convention including source/version; don't infer disputed boundaries or use them as claims. Basemap sources may be acquired solely for display context if licensed, traceable and pinned; no change to scientific graph or weather/terrain. Include attribution (OSM contributors etc.) and document map data licenses. Use geometry merging/topology-aware simplification for display only, not edge-stride subsampling; validate continuity and anchors. Keep all candidates individually distinguishable via local insets, leader lines, direction arrows and symbol legend. No geocoding unmatched sites by guessing. No map of full DEM relief unless available traceable context; no representation as pavement survey. Mark hypothetical chargers and unconfirmed legal HGV accessibility. Direction-specific mission statuses cannot be assigned to shared road edges: use actual per-mission overlays with separate offset/directional glyphs or explicitly schematic OD connections, distinguish reference geometry of failed missions from executed feasible traces. Never color roads as closed/physically impossible on the basis of an OD result.

## 4. Dataset figures (D01–D06) and tables (DT01–DT07)

### D01 — Geographic study area

Locator panel or inset plus detailed regional network map. Include Casablanca, Rabat, Tangier, Fès, Marrakech, Agadir; Oujda contextual and four excluded directional ODs distinguished. Coastline, ocean and Mediterranean, geographic extent, clearly continuous actual primary motorway corridors and restrained background network. Do not overload with candidate details (D05 handles those). Correct city anchor names vs actual endpoint nodes; don't pretend opposite directional missions necessarily use the same anchor node. Source D-T02/D-T03 and pinned network. At comparison scale labels must not overlap.

### D02 — Construction workflow

Scientific pipeline diagram rendered in PNG from actual scripts/manifests: OSM/ADM/DEM/weather/OEM/research assumptions → acquisition/filters/anchors/directed graph → route generation and path union → candidate access matching → elevation/weather enrichment → decision graph → 18/36 inventory and 14/224/136 experiment subset. Exact order and data lineage verified; no fabricated stages or implied lossless reduction. Compact panel labels, arrows, short counts. Avoid redundant design diagram: M02 explains experimental treatments rather than acquisition.

### D03 — Network construction and reduction

Three aligned geospatial panels: expanded graph, selected path union of 36 records (verify unique geometries, not necessarily 36 independent routes), decision graph 198 nodes/293 arcs. Same projection and extent, meaningful graph node/arc counts from D-T02, preserve real paths. Show motorways vs expanded road classes with proper visual hierarchy. No arbitrary edge sampling. Distinguish full graph from selected path-restricted optimization model; no claim of retaining every possible route. Use real arc geometry, never generic straight links unless labeled purely schematic.

### D04 — Directional OD characterization

All 18 directional ODs, adjacent reciprocal directions, four excluded Oujda-related rows visibly muted/marked. Connected dot pairs shortest_distance vs actual alternative distances, relative increase (%) and route overlap/diversity metric if consistently defined. D-T03 `length_m_shortest`, `length_m_longest`, `max_jaccard_vs_shortest`; inspect actual Jaccard formula before labeling similarity vs dissimilarity. Verify alternative identity using `path_alternatives.csv`, not string assumptions. Full distances in DT03; no generic edge histogram. Don't label actual mission trace as shortest path if it is not.

### D05 — Directional candidate access

Regional map with candidate classes, detailed local insets for Benguerir CA/AC and Larache RT (actual primary installations); Settat comparison inset only if legible, otherwise DT04. Show carriageways, real entrance/exit path edge IDs, facility attachment points and direction arrows, using D-T04 and pinned graph. Distinguish 19 listed directional records, 12 matched, 11 topology-ok, 9 retained, 3 hypothetical ladder sites, 0 independently confirmed legal HGV. Verify counts with booleans; one opposite-carriageway-only must not be depicted as connected. Unmatched 7 listed in DT04, not placed on map. Topology is not permission, actual charger or grid capacity. Do not infer HGV legality from OSM geometry.

### D06 — Environmental characterization

Selected representative route elevation vs cumulative distance; gradient distribution with documented sampling/length weighting; temperature/fixture observations or availability panel only where traceable. Muted hillshade only when an authentic context raster is available, otherwise clean profiles. D-T05, D-T06, P2_2_dem_raw_vs_processed_stats, cached weather records and stored/MA30/MA90 profile files. Show raw/stored/processed labels and continuity warnings; exclude junction jumps from derivative statistics according to original definitions. Do not silently smooth or modify source terrain. D06 characterizes inputs, R07 focuses on outcome mechanism. Reconcile grade discrepancy in DT06, not by manufacturing a corrected source record.

### Required Markdown tables

| ID | Content and source requirements |
|---|---|
| DT01 Data provenance | D-T01, data/metadata/sources.csv, build_manifest; source date, resolution, acquisition, processing, license/attribution, limitations, missing raw PBF/DEM/weather if applicable. |
| DT02 Network stats | D-T02_road_network_and_decision_graph_stats, D-T02_network_counts_verification, D-T_graph_count_inventory; distinguish motorway 58,002/58,157 and expanded 391,653/397,255; decision 198/293; directed km ~3964.25/17496.50/3738.46 verify exact values; counts definitions/graph stage. Include road classes/components only if supported. |
| DT03 Full OD inventory | D-T03_od_inventory and headline14; 18 rows, anchors, shortest/alternative km, overlap definition, cumulative ascent/descent, coverage, continuity and inclusion. Mark excluded 4. |
| DT04 Candidate inventory | D-T04 all 19 directional ADM records, coords if matched, match confidence, access topology, HGV status, inclusion/exclusion, primary ladder site; count predicates. |
| DT05 Environment | D-T05_elevation_by_mission, stored/MA30/MA90, weather tables and fixtures; sample resolution, actual condition and limitations. |
| DT06 Quality | D-T06, edge audit, DEM QA; duplicate/invalid counts, HGV unknown 58,157/397,255 in relevant graph universes, candidate counts, arc vs OD grade discrepancy, one nonvalid profile where applicable. Preserve source definitions. |
| DT07 Schema | Key IDs/types, unit conventions, direction, route vs policy row vs distinct mission vs replay cell, solver/replay status, missing values and provenance. |

## 5. Vehicle/methodology figures (M01–M02) and tables (MT01–MT05)

### M01 — Vehicle and energy architecture

One compact engineering schematic for configuration A: charging connection → tractor battery → propulsion, auxiliaries, refrigeration, regeneration arrow back to battery; compare parameter packs and modeled taper curves in a small adjacent panel. Use simple schematic (not photorealistic) and no unlicensed OEM images. Correct the nominal/usable/effective distinction (eActros 621/600/600, Volvo 540/475/474 kWh). Power 400/600 and 400/400 kW, CCS 400/350 kW; distinguish assumed Volvo powers and trailer masses from OEM values. Model taper envelope, not measured OEM curve. Configuration B only if explicitly described as separate sensitivity; no change to primary. Diagram should not imply actual ePTO hookup or fleet deployment.

### M02 — Experimental design

14 directed ODs × 2 vehicle packs × 2 departure SOC policies × 4 infrastructure levels = 224 scenario rows. Deduplicated 136 numeric keys; three stressed ODs at 50%, other 11 at 80%. Explicitly show nested I0–I3 ladder and common conditions, with verified site IDs (not generic national charger rollout). Display 224 vs 136 clearly and no statistical independence. No decorative infographic; explain experiment once.

| ID | Required content |
|---|---|
| MT01 Vehicle parameters | Exact YAML files, capacities, continuous/peak/regen limits, CCS, mass (tractor/trailer/payload/gross), CdA, Crr, eta, auxiliary load, OEM vs literature vs assumed provenance and notes. |
| MT02 Refrigeration | `configs/energy/pass2_tomato_firm_ripe.yaml`, thermal UA/COP/setpoint, transmission, infiltration and respiration treatment, primary respiration zero, ~234.8415 W thermal sensitivity, battery power source, assumptions vs measured. |
| MT03 Constraints | Primary q=2 kWh, ts=2 min, reserve 10%, speed and adapt flag, taper, driving/break/daily HOS, single-duty scope, 20 h deadline verify exact settings, time/expansion limits, witness admission/termination. Distinguish numerical rounding and legal compliance. |
| MT04 Infrastructure | I0 none, I1 Benguerir CA, I2 add Larache RT, I3 add Benguerir AC, direction and declared hypothetical power/rest/access from effective configs where available; note unavailable effective historical fields. Other sensitivity tags kept separate. |
| MT05 Design | 14/18, 224/136, 5.3 t primary payload, 80% and mixed policy, baseline weather/terrain, 88 repeat rows; distinguish sensitivity cohorts and frozen primary. |

## 6. Results figures (R01–R09), with explicit scientific question and source

Use `results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv` (primary) and `R-T44_operating_margins.csv` (margins), FC = `results/final_evidence/experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/`, CLOSEOUT = `results/final_evidence/experiments/referee_2026_12_07_closeout/`. Verify paths and registry status at HEAD. Never use stale figures as numerical inputs.

### R01 — Infrastructure coverage (headline)

Question: how much does the declared infrastructure ladder improve feasibility, and for whom? Two panels: policy rows and distinct keys as percentages with 36/56,40/56,44/56,46/56 and 20/34,24/34,26/34,27/34 labels; second vehicle×SOC line plot with common denominator 14. 17.9 pp and 20.6 pp gains; total 166/224, 97/136 descriptive across levels, not national probability. Vehicle colors/dispatch marker-line types consistent. No redundant bars or pies. Derive from actual `operationally_served`, distinct keys with numeric SOC; not raw solver status.

### R02 — Directional feasibility (full categorical matrices)

Two panels common80 and mixed-stressed; 14 rows, opposite directions adjacent; each has 8 columns (2 vehicles×4 infra) so 224 cells overall. Clearly separate eActros and Volvo. Use discrete status colors and ✓/× or equivalent symbols, boundaries/spacing, legend for unknown/limit/replay failure where applicable. Use actual matrix, not review illustrative subset. Validate nesting, cell counts and row/column sums; first-served compression only supplementary if nesting proven. No continuous colorbar; no implication all stressed ODs are at 50%.

### R03 — Geographic feasibility and infrastructure effects

Four maps (eActros I0, eActros I3, Volvo I0, Volvo I3; common 80% SOC) with identical extent/projection/scale/legend. Show 11/14,14/14,9/14,11/14 from actual panel. Use reference route geometry for infeasible missions and clearly labeled feasible/actual trace geometry only if available, distinguish direction with offsets or route symbols. Shared links cannot inherit one OD's outcome; use explicit per-OD glyphs or separately labeled schematic overlay. Primary motorway context and hypothetical sites. Map not a real accessibility or road-closure claim. If 14 overlays unreadable, use numbered directional OD glyphs linked to RT02, not arbitrary omitted outcomes.

### R04 — Seven infrastructure unlock mechanisms

FC `g2_unlocks/STRICT_INFRA_UNLOCKS.csv` and cited B3 traces. Left: map/insets with 3 sites and unlock counts 4/2/1; right: seven labeled points (vehicle + OD + departure SOC + infrastructure transition), exact margin above 10% reserve (percentage points), 2 and 5 pp lines. All seven <5 pp, four <2 pp at full precision; show actual charger used. No U1–U7-only labels, no confusion minSOC vs margin, no claim national necessity/optimal siting. RT03 includes actual predecessor classification, successor witness, delta site charge and replay certification, durations only if matched. Historical identity qualification and hypothetical treatment retained.

### R05 — Operational trajectories (important new presentation, existing traces)

Choose two or three predeclared representative independently certified B3 traces, e.g. eActros Casablanca→Agadir 50% I1 and Casablanca→Marrakech 50% I1, plus northern Casablanca→Tangier 80% I2 if legible. Include one near-reserve/high charging and one contrasting case. Use B3 source and FC trace paths, actual actions, executed arc sequence (not shortest reference), continuous physical replay profile and discrete plan only if clearly labeled. For each case synchronized distance-domain elevation and SOC; charging raises SOC at fixed distance (vertical step/duplicate x), no horizontal movement. Separate elapsed-time-domain driving/charging/rest Gantt or SOC/time strip, mark HOS break qualification only when audit evidence proves it; charging/rest may overlap and must not be double-counted. Show 10% reserve and min/arrival SOC; actual charging node and event duration. If only segment-end SOC exists label resolution; no invented continuous curve, interpolation over charging or time-distance conflation. Read-only replay or reconstruct from recorded actions if needed, no optimization solve. Table RT04 traces source, aggregate travel/charging/wait/rest, distance, minSOC, arrivalSOC, actual energy fields and NA where not recorded.

### R06 — Reserve margins

R-T44 + primary keys, 97 distinct served witnesses. ECDF (label fraction of tested keys, not failure probability) and vehicle-stratified dot/strip plot with 2 and 5 pp thresholds, min margin and counts 10/11/76. Margin = 100*(minSOC-reserveSOC), not minSOC itself. Do not add 88 repeats or unserved missing to distribution. Show no confidence intervals. 21/97 <5 pp. Separate from R04, which focuses only on seven intervention mechanisms.

### R07 — Terrain mechanism and conditional robustness

Main figure: actual critical Agadir segment inset from first-failure location, aligned stored/MA30/MA90 elevation and gradient profiles on common arc distance, required **motor** power vs declared motor peak threshold if source records support it (not battery input); annotate first failure, speed policy and selected vehicle. Use CLOSEOUT `phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv`, `phase_c/c3/C3_ADAPTIVE_CLIMB_RESULTS.csv`, C4 matched records and actual pinned profile files, STEP6 fixed itinerary data. Compare like-for-like distances, align by actual segment/arc IDs, no smoothing that changes results. If peak power only scalar, plot marked event/scalar not fabricated continuous profile. Include compact matched MA30/MA90 transition matrix 3 both /0 MA30 only /2 MA90 only /15 neither (20 keys), separate three-profile fully matched 16/missing4/intersection3 and fixed action replay 8 pass/10 fail of 18 cells in RT08. A small fourth panel only if readable; otherwise table companion. Conditional DEM sensitivity, not actual road impossibility or probability; fixed replay and reoptimization distinct, repeated cells not independent. Explain unresolved pavement and speed-policy differences honestly.

### R08 — Payload/SOC tested-point feasibility

R-T28c authoritative payload file: 64 cells, 2 trucks, four ODs, 10/15 t, 50/80% SOC, per-treatment infra. Use faceted categorical point grid, x SOC/y payload, separate vehicle and OD, separate exact infra treatment via small multiples or paired subcolumns (verify `I1_ac` differs from I1). Render served, restricted infeasible, LIMIT, failed certification, not evaluated distinctly. Preserve one unresolved LIMIT and 15 reported OPTIMAL/48 INFEASIBLE counts after validating served. No smooth frontier or maximum-payload pooling. R-T28c_soc_brackets separate tested-point diagnostic with own protocol; place in table, never overwrite corrected payload family with older bracket LIMIT. No extrapolated capacity. Caption exactly which tested conditions are shown, distinguish higher payload treatments from primary 5.3 t.

### R09 — Refrigeration and numerical sensitivity

Matched dot-pairs or difference panels, cool R-T17 with trace energy (eActros 0.297 and 0.819 kWh, no charge increment; Volvo unserved pair has no valid mission consumption), hot R-T43b off/on/resp and combined adverse separately, FC `g4_thermal/THERMAL_GRID_SENSITIVITY.csv` and `THERMAL_TS1_ENERGY_SEMANTICS.csv` for finer grid. Hot eActros CA 58→60, CM 16→18, Volvo CA 46→48 min; 1-min grid reproduces +2 min on two CA pairs; both remain served. Show respiration thermal ~235 W, not electric kWh; separate 0.85 charger derate combined adverse (70,20,58 min) and don't attribute to TRU alone. Missing total TRU kWh marked NA, not 0 padding; no favorable use of warm OPTIMAL with failed operational replay, no duplicate thermal rows counted as independent. Match protocol/conditions before claiming effects, otherwise label historical/qualified. Show actual duration endpoints and/or zero-centered difference, no exaggerated y-axis. No cargo temperature/quality/ATP or measured effect claim.

### Required results and verification Markdown tables

| ID | Content |
|---|---|
| RT01 Main coverage | Policy and distinct denominators, counts/pct/pp, vehicle×SOC×I0–I3, exact stressed policy. |
| RT02 Directional | Complete 14 ODs × 4 vehicle/dispatch combinations × 4 infra levels, readable matrix/table; all statuses, not merely I3. |
| RT03 Strict unlocks | Seven pairs, actual site and use, predecessor/successor classifications, minSOC/margin/arrival and charge duration if trace supports, identity and caveats. |
| RT04 Operational itineraries | Selected trace IDs and aggregate/schedule quantities, physical vs discrete times, HOS qualifiers, energy boundary, missing data. |
| RT05 Payload and SOC | All 64 tested cells (grouped into readable sub-tables), exact tags, operational/solver statuses, bracket family separate and unresolved LIMIT. |
| RT06 Thermal | Matched cool/hot off/on/resp/derate, 1/2 min grid, charge/energy/minSOC/arrival where available, missing total energy, duplicate/superseded treatment handling. |
| RT07 Margins | 97 unique keys, bins, min/median/quantiles from actual unrounded evidence, by pack/corridor where meaningful, no inferential claims. |
| RT08 Terrain | MA30/90 20 keys and 16 matched three profiles/4 missing, fixed replay 18 cells, first failures, adaptive speed results and unresolved pavement. |
| RT09 Sensitivities | Existing reserve, payload, speed, taper, weather, charge derating, equal-dispatchable control, Settat/Benguerir, grid and other ablations. One row per compatible comparison/family, denominators, direction of effect, qualified/null/unresolved. No new solves. |
| RT10 Verification & claim scope | B2 38/38 oracle, B3 97/97 independent replay/HOS, residual 39/39 restricted negatives separate strata, 0 fresh primary optimality proofs; HOS benchmark 142 with exact status breakdown/carryover handling, HOS-off sentinel qualified (no stored first violation), independent analytical both trucks 1.167617/1.173973 kWh/km and matched equations not field validation; reproducibility and key unresolved/withdrawn claims. |

RT10 is in VERIFICATION_TABLES.md, not a principal plot. Retain detailed prior claims and limitations in canonical ledgers; use short MD tables for manuscript navigation. Include reserve and thermal sensitivities even when effects are small. No need for 12 supplementary figures suggested as possibilities by the reviewers: tables suffice unless researcher explicitly approves an important extra visualization. Main paper selection later, not all 17 figures mandatory in manuscript.

## 7. Delete old results safely, with real cleanup (not another growing folder)

At audited `cd57873` there are 2,764 tracked files. `results/final_evidence/figures/` contains **175 files**: 46 PNG, 46 PDF, 23 SVG, 58 source CSV, 2 MD; ~40.45 MB logical. Old `publication/figures/` has 10 PNG F01–F10. This is the concrete removal target: superseded visual outputs, not underlying scientific evidence. User explicitly wants old results deleted from active presentation. Remove old redundant presentation files after new package is verified. Do not merely create a parallel visual folder.

### 7.1 Concrete path decisions

| Existing path | Action after replacement and audit |
|---|---|
| `results/final_evidence/publication/figures/F01_*.png` … `F10_*.png` (all ten) | DELETE from active checkout; new D/M/R assets replace them. Keep recoverable from baseline tag. |
| `results/final_evidence/publication/FINAL_RESULTS.md` | REPLACE with new grouped MD table set + README; remove superseded file after updating references. No old vs new duplicate report. |
| `results/final_evidence/publication/FINAL_HANDOVER.md`, `CLEANUP_SUMMARY.md` | Consolidate into new README/provenance QA only after preserving unique recovery/limitation details; retire redundant older presentation docs. |
| `results/final_evidence/publication/TABLE_FIGURE_SOURCES.csv`, `CLEANUP_LEDGER.csv` | Preserve original ledger/provenance outside publication (`manifests/` or canonical historical location) if required; update references; MD provenance replaces author-facing CSV. Do not destroy historical removal records. |
| `results/final_evidence/figures/dataset/`, `figures/results/`, `figures/supplementary/` legacy `.png`, `.pdf`, `.svg` | Classify all 115 old image exports, remove verified superseded/unneeded presentation copies (including withdrawn direction-blind map duplicates) after mapping canonical new figure or historical recovery. If unique evidence or active validation dependency cannot be safely migrated, retain explicitly outside publication and document reason. No new non-PNG exports. |
| `results/final_evidence/figures/FIGURE_CATALOG.md`, `FIGURE_CATALOG_JOURNAL_ADDENDUM.md`, `figure_catalog_complete.csv` | Retire or redirect obsolete presentation catalog where dependencies allow; preserve machine-readable historic registry outside publication, map old IDs/replacements. |
| `results/final_evidence/figures/**/source_data/*.csv` and other source CSV | **Not images**. Preserve unless byte-identical canonical equivalent exists and all references updated with verified recovery. Unique numerical/geometry results must survive. |
| `results/paper_campaign/figures/` old coverage PNG copies | Remove only verified duplicate presentation files after dependency audit; matching `paper/figures` protected, don't touch paper. |
| `results/final_evidence/tables/`, `experiments/`, `results/validation/`, `results/paper_campaign/` | No wholesale deletion. Old unique numerical results, null/negative/LIMIT/withdrawn studies, fixtures, traces, hashes and evidence required for audit are NOT obsolete merely by age. Selectively retire exact duplicate presentation aliases only; no campaign-wide `rm`. |
| `paper/`, `src/`, `configs/`, `data/`, test fixtures | Protected byte-for-byte except explicitly authorized visualization-only scripts/dependency metadata/tests outside scientific core. No editing manuscript. |

### 7.2 Mandatory deletion procedure

1. Before any deletion: verify clean Git state, exact baseline SHA, reachable recovery tag (use existing `archive/pre-final-cleanup-2026-12-14` for earlier evidence and create new local backup tag for this phase; verify remote recovery or obtain approval before remote tag creation). Verify bundle or equivalent exact recovery of new baseline. Preserve dirty researcher files; no blanket `git clean` or `reset --hard`.
2. Inventory every old presentation file by actual `git ls-files`, extension, size and content SHA-256; identify exact duplicate aliases vs unique source records. Record per-path `DELETE_SUPERSEDED`, `RETAIN_SOURCE`, `RETAIN_DEPENDENCY`, `MOVE_METADATA`, `REPLACE` with canonical successor, source SHA and restore command. Preserve all negative/withdrawn audit material and prior cleanup ledger. Record in existing machine-readable cleanup ledger outside publication with concise MD summary; do not create 100 separate notices.
3. Search all tracked source/tests/scripts/readmes/configs, registries, manifests, relative links, dynamic glob patterns, plot catalogs and reproduction commands for each removal. Some validators require old figure paths: update genuine presentation references and catalog checks to equivalent new artifacts and preserve original evidence tests. Do not weaken tests, make optional missing dependencies, or regenerate historical numerical records. If historical tool requires exact old artwork, use explicit verified archive retrieval or retain it outside active publication. Existing release manifest includes thousands of paths; do not blindly erase old entries without a recovery mapping.
4. Build and validate the new package in scratch; inspect all PNGs first. Only then replace publication and remove old exports via explicit tracked path list. Update README, FINAL_RESEARCH_EVIDENCE_INDEX, current authoritative registry, claim ledger links, source map, figure catalogs, and any script/test path references. Archived paths annotated `active_checkout=false`, exact recovery SHA/tag, replacement, status. Do not leave broken links or claim historical files are active. Preserve original hashes. Do not create a massive tracked archive duplicate; Git history/tag is the archive. If a path cannot safely be deleted, retain with specific reason. No numerical source deletion merely to meet file count target.
5. Verify all new figure/table references exist, source/provenance links resolve, archived paths recover byte-for-byte, and protected tree hashes match baseline. Audit actual before/after counts/bytes gross and net (new high-res PNGs may increase size; do not claim size reduction if not true). Regenerate manifest via existing proper commit-based mechanism after final changes, read-only verify manifest (`--git`), run validation and full CI; do not alter the verifier to pass or overwrite historical manifest in place before commit sequence is understood.

## 8. Actual acceptance gates (perform, do not just write checklist)

- **G1 provenance:** frozen sources verified (hashes), 224/136/166/97/58/39, infra counts and seven unlocks independently recounted; B3/negative strata separate. Dataset 18/36/14, candidate count predicates, grade discrepancy explicitly documented. All table/plot values recomputed from correct inputs. Unit tests on joins, unique keys, status handling, missing data, denominator and axis transformations. Do not hard-code desired values as generated data; expected counts may be regression assertions only.
- **G2 presentation:** 17 target unique PNGs, 22 logical MD tables, all shown or linked from README, no other extension inside publication. Each figure answers distinct question, captions outside. Check that 14x8 per SOC matrices reflect source; tested payload cells preserved; threshold unrounded; thermal missing not zero; source boundary/CRS and status definitions. No hidden negative outcomes. No unintended output formats.
- **G3 visual QA:** open every generated PNG, inspect native resolution and actual print-column rendering (not merely `Image.verify` or successful script exit), check fonts, clipping, legend, line contrast, overlap, map scale, colorblind/grayscale and margins. Inspect actual cartographic context and all panels; re-render failed assets. Record ID, intended width, pixels/dpi, visually checked at size, issues fixed, remaining qualification in PROVENANCE_AND_QA. If visual inspection capability is unavailable, state NOT VERIFIED; never falsely claim it. No screenshot or contact-sheet deliverable in publication, scratch QA temporary only.
- **G4 cleanup:** old ten F PNGs removed; old visual layer pruned as far as proven safe, no competing author-facing result directories; no broken active references, exact historical recovery verified. No protected inputs or existing numerical results changed. Report actual gross/net removals, retained dependency exceptions, and restoration commands. Do not count removed historical evidence as scientific improvement.
- **G5 reproducibility:** one documented render command from frozen evidence (no optimization), output path/manifest correctness, deterministic source maps. Run locked dependency install + required `validate_final_evidence.py`, `smoke_reproduce.py`, `verify_release_manifest.py --git`, relevant unit/integration tests and required full + lightweight GitHub CI. Smoke/test runs allowed, not new campaign solves. Record exact tested SHA and URLs, don't claim passed if pending. Cumulative campaign budget remains 84/119, no new campaign solves. If CI fails, fix visualization/dependency/reference issue, not production methodology.

## 9. References for visualization choices (not new scientific evidence)

- Nature research figure guide, panel layout and export: https://research-figure-guide.nature.com/figures/building-and-exporting-figure-panels/ (read for size/panel/accessibility; journal format differs from PNG-only repository request).
- Elsevier artwork sizing: https://www.elsevier.com/en-gb/about/policies-and-standards/author/artwork-and-media-instructions/artwork-sizing (artwork-category guidance 300/500/1000 dpi; native resolution; our default 600 is project choice).
- Crameri, Shephard & Heron (2020), The misuse of colour in science communication, https://doi.org/10.1038/s41467-020-19160-7 (accessible non-distorting color).
- QGIS map production: https://docs.qgis.org/4.4/en/docs/gentle_gis_introduction/map_production.html (projection, scale, orientation, layout and attribution).
- The reviewers' proposed comparable articles may guide scientific visual organization, e.g. https://doi.org/10.1088/2634-4505/ad889e and https://doi.org/10.1016/j.tra.2025.104383. Verify access and bibliographic details before using in manuscript. Do not copy their graphics or import unsupported claims; no literature expansion campaign.

## 10. Finish and stop

Deliver the actual PNG/MD package, updated repository with superseded presentation outputs removed, clean README, short QA/provenance document, recovery ledger outside publication, exact final commit and CI receipts, and explicit residual limitations. Explain which old figures were removed, which must remain and why. No new optimization, no giant report, no additional campaign. The researcher's paper preparation is the next stage. Do not merge to main without approval. If a requested panel lacks source data, deliver the rest and clearly mark it unresolved; no need to commission more research for aesthetics. The figures should communicate a geographically grounded, physics-informed restricted-model transportation study, not a software validation report.
