# E-Track Morocco — 25 figure ideas for a top-tier paper

**Status:** design inventory (not a quota to generate blindly).  
**Evidence freeze:** Path A / MRLS / R-T37 / B3 / unlocks / terrain / thermal — no new solves.  
**Author note:** vehicle *architecture schematics* are **out of scope for AI generation** (you will draw them). Do not regenerate F03-style block diagrams.

Inspired by how strong BET / corridor-charging papers actually present visuals
([Germany charging-network robustness](https://www.mdpi.com/2032-6653/15/1/32),
[Minnesota corridor optimization](https://hdl.handle.net/11299/257260),
[Ontario long-haul candidates](https://doi.org/10.1016/j.trip.2023.100825),
[NREL SOC + route pairing](https://docs.nrel.gov/docs/fy15osti/63423.pdf),
[Madrid–Galicia SOC prediction maps](https://www.mdpi.com/2032-6653/17/1/41)):

- One **clean study-area map** (cities + continuous corridors + candidates). Access topology is a **separate** figure or supplement.
- Network reduction is a **count table or log-scale bars**, not a floating local doodle.
- Results pair **map ↔ mechanism** (route + SOC; failure location + power; unlock site + OD).
- Prefer **one scientific question per figure**. Use tables when denser than graphics.

---

## Honest critique of the current F/S set

| Current | Problem | Verdict |
|---|---|---|
| **F01** with Benguerir insets (b)(c) | National map and ~1 km topology are different questions; insets look “broken” because dual carriageways + short access edges are hard to read at that scale | **Split**: national map alone; access topology as separate map or SI |
| **F02** panel (b) “local reduction” | Looks like an orphaned grey noodle; does not prove the methodology better than counts + one sentence | **Drop panel (b)**; keep counts (log or dual-scale) + Markdown stats |
| **F03** architecture schema | You will draw this; current AI schematic is not manuscript-grade | **Remove from package** (archived) |
| **F04** coverage ladders | Correct science; journal-typical | **Keep / polish** |
| **F05** first-served matrix | Correct nesting compression; high information density | **Keep** |
| **F06** geographic unlocks | Risk of schematic arrows / overlapping paints; must use continuous OD geometry + clear unlock semantics | **Rebuild carefully** |
| **F07** trajectories | Right idea (map papers pair route + SOC), but 6 panels is heavy; elevation must not fight SOC axis | **Keep, simplify to 2 missions × (SOC + schedule)**; elevation as thin context or separate SI |
| **F08** reserve margins | Strong empirical CDF; unusual and valuable | **Keep** |
| **F09** terrain | Right mechanism, often overcrowded | **Keep as 2–3 panels max** |
| **F10** thermal | Modest effects — do not exaggerate | **Keep as paired dots** |
| **S01–S03** | Useful SI; S03 categorical matrix is correct style | **Keep as SI** |

---

## Recommended manuscript spine (~10–12 figures)

Use these as the default main-paper set; the remaining ideas are SI or “only if space”.

1. Study area + continuous corridors + candidates (**no insets**).  
2. Directional candidate map / access classification (**or** compact table).  
3. Network scale reduction (counts only).  
4. Experimental design (224 vs 136) — often a **table**, not a figure.  
5. Infrastructure coverage ladders (common 80% / stressed).  
6. First-served directional matrix.  
7. Geographic unlock map (7 unlocks).  
8. Certified SOC trajectory (+ schedule) for 1–2 missions.  
9. Reserve-margin ECDF.  
10. Terrain first-failure mechanism.  
11. Refrigeration / thermal matched effects.  
12. Payload–SOC tested matrix (main or SI).

---

## 25 figure ideas (each with a scientific reason)

### A. Geography & dataset (ideas 1–6)

**1. Study-area corridor map (MAIN)**  
*Question:* Where is the experiment?  
*Show:* Morocco outline, continuous 14 headline OD geometries, city anchors, retained candidates, Benguerir CA/AC + Larache highlighted, Oujda exclusion note.  
*Do not:* Benguerir 1 km insets in the same figure.  
*Why journals do this:* Minnesota / Ontario / Germany papers open with one clean network + sites map.

**2. Directional charging candidates & access status (MAIN or SI)**  
*Question:* Which sites are topologically usable, and in which travel direction?  
*Show:* Candidate points by `directed_access_status` / retained flag; CA vs AC as opposite carriageways.  
*Why:* Directionality is a distinctive claim of this paper; deserves its own clean map.

**3. Service-area access topology — Benguerir CA & AC (SI)**  
*Question:* How do entrance/exit edge sequences attach to each carriageway?  
*Show:* Wide local basemap, motorway + links, entrance (solid) / exit (dashed) from D-T04 edge IDs, site markers.  
*Why:* Exactly what F01(b)(c) tried to do — but as a dedicated SI figure at readable scale.

**4. OD portfolio characterization (SI)**  
*Question:* How diverse are the 18 constructed ODs, and which 4 are excluded?  
*Show:* Shortest vs alternative length; Jaccard / overlap; headline vs Oujda.  
*Why:* Justifies the 14-OD headline panel without repeating F01.

**5. Network construction counts (MAIN, compact)**  
*Question:* How aggressive is decision-graph reduction?  
*Show:* Motorway / expanded / decision node & arc counts (log y-axis or annotated absolute numbers).  
*Do not:* orphan local “contraction doodle”.  
*Why:* One quantitative panel beats a decorative schematic.

**6. Elevation / grade characterization of critical corridors (SI)**  
*Question:* Where is terrain energy demand concentrated?  
*Show:* 2–3 representative profiles (Casa–Agadir, Rabat–Fès) + grade histogram **without** truncating extremes.  
*Why:* Terrain later needs this context; DEM ≠ pavement disclaimer in caption.

### B. Methods (ideas 7–10) — prefer tables when possible

**7. Vehicle & battery parameters (TABLE, not figure)**  
Installed / usable energy, motor limits, reserve — manufacturer vs assumed.  
*Reason:* Bar charts of three scalars look amateur; tables are what TR Part A/C expect.

**8. Charging envelope (optional MAIN panel)**  
*Question:* How does CCS taper constrain late-SOC charging?  
*Show:* Relative power vs SOC for each vehicle (research envelope).  
*Only if* you need visual intuition; otherwise table + one sentence.

**9. Experimental design — 224 policy rows vs 136 keys (TABLE or compact diagram)**  
*Question:* What is compared, and what is duplicated by policy?  
*Show:* Vehicle × OD × SOC policy × I0–I3; stressed OD set; payload.  
*Avoid:* decorative matrices of filenames.

**10. Infrastructure ladder I0–I3 (compact legend figure or table)**  
*Question:* What physical sites enter at each rung?  
*Show:* I0 none → I1 Benguerir CA → I2 +Larache → I3 +Benguerir AC.

### C. Core results — coverage & unlocks (ideas 11–16)

**11. Aggregate infrastructure coverage ladders (MAIN)**  
*Question:* How many of 14 ODs are served as infrastructure grows?  
*Show:* Two panels (common 80%, stressed); eActros vs Volvo; labels 11–14 / 9–13 / ….  
*Verified anchors:* eActros 80% 11,12,13,14; stressed 9,11,12,13; Volvo 9,10,11,11 and 7,7,8,8.

**12. First-served directional matrix (MAIN)**  
*Question:* At which infrastructure rung does each mission first become feasible?  
*Show:* 14 OD rows × 4 vehicle/policy columns; I0–I3 or em dash.  
*Why:* Compresses 224 cells without losing nesting (already verified).

**13. Geographic unlock map (MAIN)**  
*Question:* Which corridors become newly feasible, and where are the three sites?  
*Show:* Continuous OD geometries for the 7 strict unlocks; site markers; vehicle color / SOC linestyle.  
*Do not:* invent straight arrows that ignore roads; do not color road edges as “feasible”.

**14. Unlock mechanism strip (MAIN or SI)**  
*Question:* What changes between predecessor I and successor I for each unlock?  
*Show:* Small-multiples: pred infeasible → succ feasible; charged node; ΔSOC / margin pp.  
*Why:* Map (13) shows *where*; this shows *why*.

**15. Coverage gain waterfall / stacked contribution (optional)**  
*Question:* How much of I0→I3 gain comes from each added site?  
*Show:* Distinct-key or OD gains attributed to CA / Larache / AC.  
*Only if* it does not duplicate (11)+(13).

**16. Direction-matched reciprocity view (SI)**  
*Question:* Are A→B and B→A equally served?  
*Show:* Paired cells for reciprocal ODs (e.g. Casa↔Agadir); highlight AC-only unlock of Agadir→Casa.

### D. Operations & energy (ideas 17–20)

**17. Certified operational trajectory — SOC vs distance (MAIN)**  
*Question:* How does a feasible mission actually charge and finish above reserve?  
*Show:* One eActros + one Volvo (same OD if informative); action-boundary SOC; stationary charge ΔSOC; reserve line; min SOC marker at true location.  
*Pair with schedule panel or table for times/energies.*  
*Pattern:* NREL / Madrid papers always pair route behavior with SOC.

**18. Operational schedule Gantt (MAIN companion or SI)**  
*Question:* Where does time go (drive / charge / wait)?  
*Show:* Elapsed-time bars aligned to (17). Charging has duration; distance unchanged.

**19. Energy component breakdown for certified missions (TABLE or stacked bars)**  
*Question:* Traction vs regen vs aux vs refrigeration vs charged energy?  
*Show:* Only where component fields exist; never invent.

**20. Reserve-margin distribution (MAIN)**  
*Question:* Is “feasible” comfortable?  
*Show:* ECDF of 97 unique keys; 2 pp / 5 pp lines; unlocks marked; bins 10 / 11 / 76.  
*Caption must say:* scenario distribution ≠ real-world failure probability.

### E. Robustness & sensitivity (ideas 21–25)

**21. Terrain first-failure mechanism (MAIN)**  
*Question:* Why do MA30/MA90 profiles break power limits on the Agadir corridor?  
*Show:* Map pin of first peak-power segment; elevation near failure; required motor power vs peak/continuous limits.  
*Separate denominators:* 20 MA30/MA90 reopt; 16 three-profile; 18 fixed itinerary.

**22. Terrain robustness counts (SI table-led)**  
*Question:* How often does profile treatment flip feasibility?  
*Show:* Compact `both_served` / `ma90_only` / `neither` bars + fixed-replay pass/fail.  
*Do not* pool denominators.

**23. Refrigeration / thermal matched effects (MAIN)**  
*Question:* Do cool/hot refrigeration treatments reverse feasibility or only nudge charge time?  
*Show:* Paired off→on; preserve 58→60 / 46→48; no fake energy for infeasible runs.

**24. Payload–SOC–infrastructure tested matrix (MAIN or SI)**  
*Question:* Which discrete payload/SOC/infra cells were tested, and with what status?  
*Show:* All 64 R-T28c cells; OPTIMAL / INFEASIBLE / LIMIT; no interpolated frontier.

**25. Negative & unresolved outcomes panel (SI)**  
*Question:* What did we *not* claim?  
*Show:* Never-served ODs through I3; LIMIT cells; excluded Oujda; DEM/HGV caveats as visual legend — not a wall of text.  
*Why top journals care:* failure transparency beats only green success maps.

---

## Mapping: idea → existing assets

| Idea | Primary evidence |
|---|---|
| 1, 2, 3 | D-T04, path_alternatives, road WKT, access_geom |
| 4 | D-T03 |
| 5 | D-T02 |
| 6 | D-T05 / D-Fig5 profiles |
| 7–10 | vehicle YAML / R-T37 row / configs |
| 11–12 | R-T37 panel |
| 13–16 | STRICT_INFRA_UNLOCKS + B3 |
| 17–19 | B3 traces |
| 20 | R-T44 |
| 21–22 | C1 / C4 / TERRAIN_* |
| 23 | R-T17 + THERMAL_GRID |
| 24 | R-T28c |
| 25 | panel + unlocks + quality notes |

---

## Cleanup actions (this campaign)

- Legacy presentation PNGs under `results/final_evidence/figures/**` → `archive/historical_results/final_evidence_presentation_figures_2026-12-15/` (source CSV retained for reconstruction).
- Removed AI **F03 architecture** PNG from active publication package (you own that figure).
- Author-facing figures/tables live only in `results/final_evidence/publication/`.

---

## Implemented spine (2026-12-15)

| Idea | Asset | Status |
|---|---|---|
| 1 | `F01_study_area_charging.png` | National only; no Benguerir insets |
| 3 | `S04_benguerir_access_topology.png` | Dedicated CA/AC access SI |
| 4 | `S01_od_characterization.png` | Kept |
| 5 | `F02_dataset_decision_graph.png` | Counts only (log); doodle removed |
| 6 | `S02_environmental_characterization.png` | Casa–Agadir + Rabat–Fès + grades |
| 11 | `F04_infrastructure_coverage.png` | Kept |
| 12 | `F05_first_served_matrix.png` | Kept |
| 13 | `F06_geographic_unlocks.png` | Continuous OD geometries |
| 17–18 | `F07_operational_trajectories.png` | SOC + schedule; thin DEM twin axis |
| 20 | `F08_reserve_margins.png` | Kept |
| 21 | `F09_terrain_mechanism.png` | 3 panels (pin / DEM / power) |
| 23 | `F10_refrigeration_thermal.png` | Kept |
| 24 | `S03_payload_soc_matrix.png` | Kept |

Remaining ideas (2, 7–10, 14–16, 19, 22, 25) stay as tables or optional SI — do not auto-generate.

---

## Stopping rule

Do **not** generate 25 PNGs. Spine is implemented; kill any panel that cannot answer its question in one glance at column width.
