## Fundamental Research Preservation Constraint

This campaign is a scientific validation and evidence-strengthening campaign, not a methodological redesign.

The existing Path A research direction, mathematical formulation, MRLS algorithm, physical models, geographical scope and experimental architecture must remain the scientific foundation.

New experiments must initially be implemented as isolated, explicitly versioned validation or sensitivity treatments.

The coding agent must not change the production mathematical formulation, physical assumptions, optimization algorithm or principal experimental protocol without explicit researcher authorization.

If a fundamental defect is discovered, the agent must document the defect, demonstrate its scientific impact, propose the minimum necessary correction and identify affected results before requesting approval.

The objective is to strengthen the existing research, not replace it.

# E-Track Location Routing — targeted scientific completion and publication evidence specification

**Date:** 2026-12-13  
**Audience:** coding/research agent with repository access and a local execution environment  
**Repository:** [https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing)  
**Reviewed baseline:** `33dd879e8a8479bd96ac89aa5bef1912387b4730` (`main`)  
**Research track:** Path A — operational feasibility and charging-infrastructure requirements for refrigerated battery-electric heavy-duty freight on selected Moroccan motorway corridors.  
**Authority:** this specification synthesizes the two supplied repository reviews (`et1(1).txt`, `et2(1).txt`), the initial independent audit, the subsequent comparative audit, targeted checks of the baseline repository, and additional literature/source searches. It proposes a new bounded follow-up campaign; it does not erase the previous closeout or declare a new experimental result. The researcher retains final authority over scope and manuscript claims.

---



## 0. Mission, priorities and non-negotiable rules

Act as a skeptical transportation scientist, numerical optimization specialist and reproducibility engineer. Improve the scientific defensibility, explanatory value and publication quality of the existing evidence, not the volume of the repository. Aim for the standards of a demanding transportation/energy journal. No instruction here promises publication or a particular journal quartile.

The main question is: **How do directional charging accessibility, vehicle and departure energy, and uncertainty in physical/operational modeling affect verified mission feasibility on selected Moroccan freight corridors?** Refrigeration should be a genuine investigated application dimension, not a novelty label attached to an otherwise unchanged routing study. A secondary question is whether simplified planning models misclassify feasibility or produce itineraries invalid under a more detailed declared model.

Priority order:

1. **P0 integrity:** reproducible treatment identity, negative-case evidence, matched comparisons, coherent speed/terrain semantics, accurate manuscript-ready claims.
2. **P1 explanatory/physical evidence:** road-grade credibility, refrigeration ablation, independent energy comparison, paired simplified-model baselines, and bounded sensitivity/robustness.
3. **P2 conditional strengthening:** small controlled optimality/convergence and mechanism experiments where needed to support a chosen claim. No unconstrained research expansion.



### Hard rules

- Read the existing implementation and evidence first. Do not reimplement MRLS, independent oracles, graph construction, physical replay, or validation infrastructure merely to improve style. Reuse proven code and artifacts subject to strict compatibility checks.
- Work on a dedicated branch (e.g. `research/targeted-publication-validation`); do not force-push, rewrite history, delete historical results, merge to `main`, publish releases or change licensing without researcher authorization. Do not overwrite uncommitted researcher work. A local commit and patch/report are sufficient if push access is unavailable.
- Previous F5 STOP applies to that completed campaign. This document authorizes a **new bounded evidence task only**. Preserve `paper/` (including LaTeX, bibliography and figures) untouched unless the researcher separately authorizes manuscript editing. Produce author-ready tables, figure files, mathematical notes and a manuscript correction map outside `paper/`.
- Freeze inputs, case selection, comparison rules, budgets, uncertainty definitions and reporting rules **before inspecting new treatment outcomes**. Make all deviations visible. A case must not be selected, discarded, or rerun merely because it produces a desirable outcome.
- Never manufacture telemetry, literature references, road geometry, vehicle data, source access, charging curves, legal access, temperatures, demand weights, or performance metrics. Distinguish measured, manufacturer-reported, literature-derived, assumed, and simulated values. A failed acquisition or unavailable empirical source is an explicit limitation, not a reason to fabricate a proxy measurement.
- Do not equate solver `LIMIT`, replay failure, missing data, skipped energy-only evaluation, or incomplete identity with infeasibility. Never silently fill failed-run metrics with zero. Do not equate green CI with physical validation or complete campaign regeneration.
- Prefer conservative, narrow claims to broad but unverified ones. Negative results and unresolved outcomes are acceptable deliverables. All changes affecting prior classifications must be visible through a successor ledger, with baseline and new protocol maintained separately.
- No new nationwide geography, global 512-subset search, CAPEX ranking, fleet coupling, queueing, grid sizing, dynamic cargo quality optimization, or new metaheuristic in this campaign. Do not claim national representativeness, optimal investment, legal compliance, or real-world impossibility. See Section 12 for future-work boundaries.

---



## 1. Establish the baseline before making changes (P0)

Use the reviewed SHA as a comparison reference; inspect actual HEAD and record any drift. If the graph release cannot be restored or an artifact has changed, fail closed for dependent work. Continue independent documentation/data-analysis tasks where possible. Do not silently switch to an alternative dataset.

Read, at minimum:

- `README.md`, `pyproject.toml`, `requirements-lock.txt`, both GitHub workflows, `data/metadata/multiroute_graph_archive_pin.json`.
- `results/final_evidence/FINAL_RESEARCH_EVIDENCE_INDEX.md`, `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FINAL_REFEREE_RESOLUTION_MATRIX.csv`, `FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json` (all under `results/final_evidence/`).
- `results/final_evidence/experiments/referee_2026_12_07_closeout/phase_f/f4/F4_TECHNICAL_VALIDATION_CLOSEOUT.md` and `F4_SCOPE_DISTINCTIONS.md`; `phase_f/f5/RESEARCHER_HANDOVER.md`; `residual_corrections/R_RESIDUAL_RESULTS.md`.
- `results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv`, `R-T37b_corrected_224_coverage.csv`, `R-T44_operating_margins.csv`, `R-T28c_authoritative_payload_envelope.csv`, `R-T28c_soc_brackets.csv`.
- B2/B3 oracle and certification records, R4 identity audit, C1–C5 terrain records, D1–D4 numerical/physical records, E1–E3 semantics and figures.
- Stepwise December 3 verification reports and HOS summary; November 29 thermal, combined-adverse, payload and weather records; graph and dataset quality records.
- `src/morocco_etruck/optimization/{label_setting,dominance,resource_transitions,numerical_semantics,independent_oracle,independent_oracle_nonlinear,multiroute_physics,multiroute_replay,continuous_replay,operational_schedule,placement_cache,drive_table_cache}.py` (verify paths), `src/morocco_etruck/energy/`, vehicle/energy/optimization configs, and `scripts/final_evidence/{protocol_prepare,resolved_input_provenance,evidence_reuse,validate_final_evidence,smoke_reproduce,verify_release_manifest}.py`.
- Inspect `paper/manuscript.tex` and bibliography read-only for claims needing correction. If paths have changed, locate them; never assume an absent file exists.



### Baseline facts to independently recount, not hard-code into production logic


| Quantity                                                               | Expected historical reference                                                                          |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Main panel rows / distinct effective evaluation keys / directional ODs | 224 / 136 / 14                                                                                         |
| Served rows / unique served keys                                       | 166 / 97                                                                                               |
| Historically restricted-infeasible rows / unique keys                  | 58 / 39                                                                                                |
| B3 independently verified feasible witnesses                           | 97/97                                                                                                  |
| Fresh primary-panel optimality proofs at baseline                      | 0/97                                                                                                   |
| R4 full resolved identity verified for negative keys                   | 0/39; 39 scalar/protocol compatible                                                                    |
| B2 nonlinear oracle                                                    | 38/38 agreement                                                                                        |
| HOS benchmark                                                          | 111 AGREE, 29 MRLS-on LIMIT carryover, 1 reference LIMIT unresolved, 1 MRLS-off LIMIT unresolved (142) |
| Baseline payload / weather / grid / reserve                            | 5.3 t cargo / cool / 2 kWh, 2 min / 10%                                                                |
| Primary explicit respiration load                                      | 0 W on all 224 rows; refrigeration enabled                                                             |
| Energy-only evaluation                                                 | SKIPPED on 224/224                                                                                     |
| Unique served reserve margins <2 / 2–<5 / ≥5 pp                        | 10 / 11 / 76                                                                                           |
| C4 MA30 vs MA90                                                        | 20 keys: both 3, MA90-only 2, MA30-only 0, neither 15                                                  |
| C4 stored + MA30 + MA90                                                | 16 fully matched; 4 stored missing; 3 verified intersection                                            |
| C4 fixed-itinerary replay                                              | 18 replays: 8 pass, 10 fail                                                                            |
| D1 conservative Volvo 50% initial energy                               | 236 kWh vs historical 238; 18 solves, 1 served; six available matched references retain classification |
| Decision graph vs expanded OSM network                                 | 198 nodes / 293 arcs vs 391,653 nodes / 397,255 edges                                                  |


Baseline CI on the exact reviewed SHA: [full](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49045149514), [light](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49045149462), both reported success. This is historical verification, not a receipt for your future changes.

Create `BASELINE_AUDIT.md`, machine-readable baseline snapshot, input hash ledger, test receipts and `EXPERIMENT_PLAN.json` in a new campaign directory, proposed `results/final_evidence/experiments/publication_validation_2026_12_13/` (abbreviated **PV** below). Add scripts in the established `scripts/final_evidence/` convention and appropriate tests. Keep one coherent namespace; do not duplicate existing utilities.

**Gate G0:** original counts reproduced or discrepancies explained; pinned graph restore/verification attempted; resolved inventory and gaps recorded; experiment plan committed locally before new runs.

---



## 2. Identity, status semantics and negative certification (P0 — most consequential)



### 2.1 Complete resolved identity and adversarial validation

Reuse the Phase A fail-closed identity system. Audit it for the new comparison types. Separate:

- **Physical/preparation identity:** directed OD, graph/member hashes, actual geometry/arcs and connector set, canonical installed site IDs with direction and charger power, vehicle file/effective overrides, payload and mass, resolved terrain/elevation bytes and processing, resolved weather bytes and assignments, refrigeration settings including COP/UA/respiration/infiltration, auxiliary loads, speed/adaptation rules, charging/taper/derate, departure energy policy and actual quantized energy, battery limits, HOS policy and eligible rest locations, deadline, energy/time grids, transition rounding, and action restrictions.
- **Run identity:** physical identity plus code revision/diff hash, solver/pruning options, objective coefficients and termination settings, seed (if used), environment, budget and runner version. Solver budgets and code revision may differ only when deliberately reported as a comparison.
- **Treatment-pair identity:** canonical hash of all non-treatment fields plus the named treatment delta. Do not treat matching short protocol prefixes, mission strings, scenario labels, or equal numerical outcomes as complete input identity.

Use content hashes of actual resolved files, not just directory or version names. The graph archive pin must identify the actual members used. Missing mandatory digests prevent authoritative reuse. Add negative tests changing one field at a time (terrain/weather bytes, site direction, power, speed flag/floor, effective SOC, thermal override, reserve, rounding, objective, cache version). Verify these cause mismatches/cache misses. Do not accept default-true attributes or missing fields as certificates.

### 2.2 Fresh negative-case evaluation

The baseline has 39 qualified historical negative keys with no complete terrain/weather identity. These are not fresh current infeasibility certificates. A verified positive witness and a historical negative are not symmetric evidence; charger necessity depends on both.

1. Derive the immediate predecessor negative for every distinct infrastructure unlock using the paired design in Section 3. Also include the final I3 unserved physical cases, especially the three Volvo 80% exclusions and stressed exclusions. Deduplicate the union by full resolved physical identity; enumerate it before running. Preserve the 39-key universe.
2. Re-solve these material negatives first using current conservative dominance, complete state identity, sound bounds and the exact historical declared treatment where recoverable. If historical resolved files cannot be reconstructed, label the result a **new frozen-protocol result**, not a same-input historical recertification.
3. Subject to the campaign cap, evaluate remaining historical negatives, up to all 39. Do not substitute favorable new physical inputs or unrestricted search for a negative certificate on the declared model.
4. For each negative, persist solver termination reason, label/expansion counts, frontier exhaustion or valid exclusion proof, bounds if valid, graph/action scope, full hashes, wall time, resource limits, and independent checks on reduced/small instances or a validated structural/power/energy lower-bound certificate where applicable. An independent replay is not a proof of absence. A solver-reported INFEASIBLE is not a proof if a limit, unsafe pruning, incomplete successor enumeration, or failed preparation occurred.
5. If a new feasible solution is found, independently replay it (declared infrastructure, continuous/discrete energy, station authorization, speed and HOS clocks) and document exactly why the classification changed. Do not preserve an obsolete claim for consistency. If LIMIT without valid witness, mark `UNRESOLVED_LIMIT`. If search or input validation fails, distinguish input/software failure from absence.
6. Recheck positive witnesses whose treatment identity or code changes materially. Reuse B3 certificates only with justified equivalence; do not automatically demand 97 expensive reoptimizations. Validate all reused certificates against the appropriate current inputs, or downgrade their claim level.



### 2.3 Evidence-level taxonomy and interval reporting

Maintain separate columns for raw solver status, certification status, physical input identity, replay outcome, optimality proof, and claim level. Map existing enums rather than silently breaking consumers. The new registry must distinguish:

- `verified_feasible_witness` (existence; objective is a feasible value/upper bound for minimization, not optimum);
- `current_finite_model_optimum` (fresh, identical declared instance, valid termination/bounds and replay);
- `current_restricted_infeasible` (exhaustive/proven absence in the finite restricted model, not physical impossibility);
- `historical_infeasible_qualified` (prior evidence with incomplete identity);
- unresolved limit, replay failure, input failure, and not evaluated.

Report for each group of n keys: F verified feasible, N current proven restricted-infeasible, U unresolved or historical-qualified, with F+N+U=n. Present identified feasibility bounds `[F/n, (F+U)/n]` **within the declared model**; not confidence intervals or real-world probabilities. Also retain the historical descriptive coverage. A necessary charger / verified unlock requires a paired current negative and verified positive under identical non-infrastructure treatments. Otherwise call it a historical/model-conditional or unresolved unlock. Record regressions without suppressing them; test whether nested feasibility is mathematically expected for the actual successor rules (installation must not alter other options or resources).

**Deliverables:** `NEGATIVE_KEY_INVENTORY.csv`, `RESOLVED_IDENTITY_LEDGER.csv`, `NEGATIVE_CERTIFICATION.csv`, `POSITIVE_WITNESS_REUSE_AUDIT.csv`, `STATUS_TRANSITION_LEDGER.csv`, `COVERAGE_BOUNDS.csv`; traces/logs/proof metadata; validator checks and adversarial tests.

**Gate G1:** every primary negative has a disposition and every headline unlock is supported by a compatible pair or explicitly downgraded. Zero invalid reuse, silent limits, or false optimum assertions. Unavailable/limited cases may remain unresolved.

---



## 3. Reconstruct the primary experimental design and mechanism evidence (P0)



### 3.1 Avoid pseudoreplication and misleading pooling

The historical panel is 14 ODs × 2 vehicles × 2 SOC policies × 4 infrastructure configurations. The stressed policy lowers SOC to 50% for only `casa_agadir`, `casa_marrakech`, `marrakech_agadir`; all other 11 ODs retain 80%. Thus 88 scenario rows repeat effective cases; 136 effective keys remain under historical definition. The equal-SOC policy is not a random sample, and the pooled scenario coverage is not a freight-flow probability.

Derive stable scenario-to-effective-key mapping from actual inputs, not from `mission_id` or `protocol_fp` alone. Report both estimands, with names and denominators, without treating the deduplicated design as a representative population either.


| I configuration | Historical policy rows served / 56 | Historical distinct cases served / 34 |
| --------------- | ---------------------------------- | ------------------------------------- |
| I0              | 36                                 | 20                                    |
| I1              | 40                                 | 24                                    |
| I2              | 44                                 | 26                                    |
| I3              | 46                                 | 27                                    |


Expected baseline increments: row-level +4/+4/+2; distinct +4/+2/+1 (total 7 physical treatment transitions). Policy-row improvement 17.857 pp (relative 27.778%); deduplicated improvement 20.588 pp (relative 35%). These are different weights, not contradictory results. Do not describe seven transitions as seven distinct ODs or independent sampled trucks. Regenerate with Section 2 current-certification categories; never force these reference counts onto new runs.

Expected historical transition detail:

- I0→I1: eActros Casablanca→Agadir at 50% and 80%, Volvo Casablanca→Agadir at 80%, eActros Casablanca→Marrakech at 50%.
- I1→I2: eActros Casablanca→Tangier at 80%, Volvo Rabat→Tangier at 80%; both duplicated across SOC policies.
- I2→I3: eActros Agadir→Casablanca at 80%; duplicated across SOC policies.



### 3.2 Matched directions and dispatch policy

Generate a 14×4 coverage matrix per vehicle at exactly 80% SOC and a seven reciprocal-pair table with corresponding actual start kWh, routes, available station sets, minimum SOC, charging time, distance, grade metrics, rest eligibility and certified status. Use comparable effective infrastructure treatments, not necessarily identical reachable station subsets (direction is part of the mechanism). Report that the historical asymmetry disappears in binary coverage for Casablanca–Marrakech and Marrakech–Agadir at common SOC, but persists for Casablanca–Agadir and eActros Casablanca–Tangier. Include Rabat–Tangier and all other pairs, not just examples. Distinguish route reversal from reversing an identical sequence; routes, slopes and access may differ.

Compute the **within-OD 50%→80% paired effect** on the three stressed ODs, separately by vehicle and infrastructure, with both absolute starting energy and SOC fractions. Do not attribute pooled cross-OD differences to departure SOC alone. For matched vehicle comparisons, report pack differences and existing equal-dispatchable-energy counterfactual D2; do not imply a causal brand ranking.

### 3.3 Mechanism-level explanations and comparable simplified baselines

A top-tier applied paper needs an explanatory comparison, not merely a coverage ladder. Audit existing fixed-vs-flexible, DEM-vs-flat, direction-blind, HOS, taper, speed and battery counterfactual evidence (R-T09/10/23/27, C/D phases) for compatible treatments before running anything new. The historical R-T27 direction-blind effects were withdrawn or narrowed; do not resurrect them without a valid new protocol.

For the seven infrastructure transitions, select up to four **sentinel keys** prospectively: cover both vehicle packs, reverse Benguerir, Larache, and a near-reserve case where possible. If a sentinel is unresolved or invalid, report it rather than swapping for a favorable case. Include at least one non-sensitive control in the combined sentinel set, reusing existing qualified data if compatible. On this bounded set compare full model with individual relaxed models where material:

- Direction-blind charging authorization (diagnostic relaxation only; same site capacity, same declared physical graph, no teleportation); explicitly validate any itinerary under true access.
- Flat or aggregate-distance energy approximation vs detailed terrain/power model; keep path geometry and distances fixed for replay or distinguish reoptimization. State the mathematical approximation; do not make a straw-man baseline.
- HOS-off vs HOS-on **with identical other assumptions**; energy-only evaluation is absent in the primary panel. Verify HOS-off itinerary against full HOS. Do not claim that charging automatically qualifies as legal rest.
- Constant-power charging vs existing taper where charging intervals make taper relevant; fix charging caps, document actual energy and elapsed time.

Use a baseline comparison registry. Select only missing treatments subject to cap; reuse valid existing comparisons. Report both **fixed itinerary** changes (isolates evaluation physics) and **reoptimized** changes (policy/decision response) when possible. If a simplified solution fails full replay, classify the first violated constraint and magnitude, not just a Boolean. If a relaxed model passes, report that too. No runtime/accuracy superiority claim without matched instance, objective, resource and termination rules.

A useful transferable measure is disagreement between simplified-model predictions and full-model verified/proven classifications on the same sentinel set: false-feasible, false-infeasible, agreement, unresolved; full-model outcome is a declared reference, not empirical ground truth. Report n, coverage bounds and all exclusions. No p-values or confidence intervals derived by pretending the designed panel is IID.

**Deliverables:** `SCENARIO_TO_KEY.csv`, `COVERAGE_RECOUNT.csv`, `INFRA_UNLOCKS_PAIRED.csv`, `DIRECTION_MATCHED_SOC.csv`, `DISPATCH_SOC_PAIRED.csv`, `SENTINEL_SELECTION.json`, `MODEL_ABLATION_RESULTS.csv`, `MODEL_DISAGREEMENT.csv`, paired plots and mechanism narratives.

**Gate G2:** baseline row and effective-key estimands reconcile; no causal statement from an unmatched contrast; every claimed unlock linked to Section 2; mechanisms and simplified baselines identified at correct evidence level.

---



## 4. Terrain, speed policy and physical credibility (P0/P1)

This is the highest-value physical validation task. Existing results identify peak motor-power violations, notably arcs `4cdd8ccfa29a6839` and `de460fd517a844be`; no independent pavement grade measurement exists. A Copernicus DSM is not a surveyed road-surface profile. MA30 and MA90 are processing variants, not independent measured roads.

### 4.1 Reconcile speed semantics before attributing any reversal

Audit actual effective speed policy in the baseline preparation and B3 certification versus C1–C5. C3 explicitly lists production adaptive flag false, yet stored Agadir→Casablanca fixed itinerary fails without adaptation and passes with adaptation; C3's adaptive 40 km/h policy fails both Agadir directions on both processed profiles. The Casablanca→Marrakech MA30 control changes from fail to pass with adaptation. This is a material **question to resolve**, not an assertion that baseline certificates are invalid.

Persist resolved route/vehicle/segment speed caps, actual speeds, peak/continuous definitions, adaptation flag and floor, fallback behavior, power units (wheel vs motor vs battery), rest clocks and treatment hashes in one crosswalk. Inspect `multiroute_physics`, traction and replay code: determine what `speed_patch` actually does and whether preparation and replay use identical rules. Do not infer flag equivalence from similar names. Check whether peak motor power is being treated as wheel-side capability (assumption; driveline losses and continuous-duration rating limitations). Verify physical speed reduction recomputes elapsed time, aerodynamic power, auxiliary/TRU energy, regen and HOS. Add regression tests on a known binding incline, infeasible speed floor, and policy mismatch. If a material bug is confirmed, freeze a separately named corrected protocol and rerun only affected evidence with researcher-approved impact decision for wider reruns; do not silently change historical baseline.

### 4.2 Road-grade evidence hierarchy and acquisition

For critical failing arcs, acquire **independent pavement-relevant evidence if legitimately available**. Prioritize official ADM / engineering alignment or longitudinal profile drawings (matching chainage/direction), surveyed road elevation, documented high-accuracy GNSS/IMU or road-grade telemetry. A researcher may provide data. Search public sources, record query/date/coverage/access/licensing. Do not assert measurements were acquired unless bytes/records and metadata are available. Do not ask the agent to collect physical data it cannot access or contact third parties without authorization.

If road-surface evidence is not available, evaluate independent elevation products only as triangulation/sensitivity (e.g. SRTM or ALOS where coverage and license permit; check shared source ancestry/infill and vertical datum). Satellite surface products, contour maps, street imagery, OSM bridge/tunnel tags and visual interpretation cannot certify pavement slope. Where imagery is legally accessible, it can support structural context, not numeric grade. Do not impose a foreign motorway maximum gradient as Moroccan law, nor clip slopes to make routes pass. If a local design standard is available, distinguish design criteria from measured existing road geometry.

Create a segment ledger for both Agadir directions plus a non-failing control (Casablanca–Marrakech), and reuse existing C1/C5 localization. Include parent and reduced arc IDs, road way ID if available, chainage, coordinates, length, horizontal/along-road distance definition, elevations, datum, sampling/interpolation resolution, bridge/tunnel/embankment/cutting flags or unknown, smoothing window and endpoint treatment, raw/processed grade, cumulative elevation gain/loss, power, required speed, first failure reason, exposure length, and source quality. Avoid publishing private telemetry coordinates without permission. Flag spurious endpoint jumps, discontinuities, mismatched projection/length and impossible values; examine grade at 30/90/longer windows rather than selecting whichever produces success.

If a credible independent pavement trace is obtained, align it by chainage on the same carriageway, report coverage and missing segments, bias/MAE/RMSE for elevation and grade at comparable supports, maximum/p95 absolute grade differences, and changes in binding power/exposure. Include uncertainty and datum alignment. Predeclare admissible quality/coverage; do not fit and evaluate on the same points without disclosure. If unavailable, report `UNRESOLVED_PAVEMENT_GRADE`, not FAILED physical truck capability. Keep all processed variants visible.

### 4.3 Separate route-specific and adaptive robustness

Reuse corrected C4 matched sets (20 keys, 40 cells; 16 complete stored+MA30+MA90; 18 fixed replays) and C5 exposure expansion (136 screened keys, 12 executed expansion cells, 1 served). Do not treat the problem-focused subset as population-representative. Use canonical installed IDs; respect quarantined literal mismatch. Validate that each C4 treatment holds non-terrain factors fixed. Distinguish:

- scenario-wise reoptimization: `for every profile theta, there exists itinerary x(theta)`;
- common-itinerary robustness: `there exists one itinerary x feasible for every profile theta`.

The former does not imply the latter. Replay the **same declared action plan** (define whether charge quantity, station sequence, waiting time and speed policy are fixed or recourse-enabled) under all profiles. If same sequence but timing or charging may adjust, label policy/recourse robustness, not identical fixed schedule. Construct a replay matrix by itinerary and profile, include missing cells and intersection bounds. For 20 keys, the 3/20 intersection under MA30 and MA90 is not a population probability; if the relevant intersections are fully identified, show them without inventing an upper bound for missing stored cases. If new pavement or alternate data are valid, apply to the same prospectively selected sentinel cases, plus an unexposed control, without extrapolation. Do not tune smoothing or speed floor to maximize coverage.

**Deliverables:** `SPEED_POLICY_CROSSWALK.csv`, `ROAD_GRADE_SOURCE_LEDGER.csv`, `CRITICAL_SEGMENT_DIAGNOSTICS.csv`, `ROAD_GRADE_VALIDATION_REPORT.md`, `TERRAIN_MATCHED_REOPT.csv`, `TERRAIN_FIXED_ITINERARY_MATRIX.csv`, `TERRAIN_ROBUSTNESS_BOUNDS.csv`, publication-ready chainage/grade/power plots with units and source labels.

**Gate G3:** terrain and speed claims have exact treatment identity; failure mechanism is explained or marked unresolved; pavement-validation category is honest; no empirical road impossibility claim. If independent data are unavailable, a properly bounded sensitivity finding is acceptable, with a clear limitation and narrowed conclusions.

---



## 5. Refrigeration: establish whether it matters, without forcing a positive result (P1)

The principal panel has refrigeration enabled but zero explicit respiration. R-T17 cool-weather controls report 0.297 kWh (Casablanca→Marrakech) and 0.819 kWh (Casablanca→Agadir) of TRU energy, corresponding to 0.0495 and 0.1365 percentage-point battery SOC reductions for the 600 kWh pack. Neither changes feasibility. The second example averages about 0.122 kW over driving plus charging. This may be explainable by cool ambient air and precooled cargo; it is not evidence that refrigeration is always negligible or erroneous.

**Do not repeat an already valid hot-weather campaign.** Inspect R-T17, R-T35 replacement/hot families, R-T38, R-T43 and the authoritative merged R-T43b, November 29 P2/M3 corrections, Step 7 thermal/charging/weather audit and their trace files. Some older cells are superseded due to fingerprint issues. Reconcile the existing `hot_off`, transmission-only, transmission+respiration and combined adverse treatments. Confirm that thermal-only effects are not confounded with the 0.85 charging derate, wind, payload or vehicle override. Missing trace/identity -> no authoritative paired reuse.

### 5.1 Engineering audit and independent thermal reference

Audit actual source implementation and units:

`Q_thermal = UA max(T_ambient - T_set, 0) + Q_infiltration + Q_respiration + explicitly modeled additional loads; P_elec = Q_thermal / COP`.

Document what is omitted, how negative temperature differences are handled, whether compressor standby/fans, battery/charging auxiliaries, loading/pull-down, door openings, solar, cargo thermal mass and heating are included, and when TRU consumes energy during DRIVE/WAIT/CHARGE. Separate thermal watts from electrical watts and electrical input from net battery withdrawal; verify no double-counting during charging. Verify the roughly 234.84 W tomato respiration derivation at 5.3 t against the UC Davis source and assumptions (commodity, maturity, temperature, rate range, conversion factor); propagate the documented range instead of treating the midpoint as exact. Document 9°C setpoint, precooled cargo, UA/COP assumptions and tractor-to-TRU source A versus optional trailer pack. Do not imply verified ePTO compatibility or cargo-temperature/ATP compliance.

Use Bank et al. (2025) and related experimentally grounded sources to identify plausible TRU electrical-demand/UA/COP ranges or compare normalized energy under genuinely comparable conditions. Only use numerical values if actually accessible and verified in the source; report data gaps. Do not copy dynamic-model parameters into this steady approximation without explaining equivalence. Any constant electrical load envelope is a sensitivity model, not a measured average for Morocco. Do not use arbitrary loads to force route failure.

Add unit/energy closure checks for zero thermal load, transmission-only, respiration conversion, temperature dependence, steady positive load across each action, charging with simultaneous TRU draw, and conservation against continuous replay. Check whether small physical energy increments are suppressed or exaggerated by the 2 kWh grid.

### 5.2 Matched treatment matrix (reuse first)

Predeclare up to six base keys from a deterministic rule, covering both vehicle packs where feasible, near-margin cases, a comfortably feasible control, and at least two corridors. Prefer those already present in R-T17/R-T43b and the low-margin R-T44 cohort. Selection must be based on baseline margin strata and scientific coverage, not desired new treatment results. Document absent strata. Hold geometry, payload, departure energy, infrastructure, speed/HOS, charging envelope, weather (within each pair) and numerical grid fixed.

For the selected keys inventory: cool off vs cool nominal, hot off vs hot nominal vs hot nominal+respiration; optionally one predeclared engineering high-load bound only if justified. `off` is a **counterfactual**, not a valid refrigerated transport policy. A two-by-two weather × TRU on/off comparison is preferable if sufficient compatible evidence exists; separate wind/air density and temperature effects, and label weather scenarios as selected dates or synthetic perturbations. If testing an hourly weather model, label it as evaluation sensitivity unless the search actually uses time-dependent input. Do not claim annual reliability.

Use fixed-itinerary replay to quantify direct energy impact and reoptimization to quantify route/charge/duration response. Both are necessary for material route-change claims. Keep all outcome types and report TRU energy (kWh), average electrical kW over defined duration, traction/aux/regeneration energy, station input vs battery energy, minimum/arrival SOC, time/charge counts, route/station changes and feasibility status. On reoptimized routes minimum SOC may increase with more charging; do not use that as evidence that thermal load reduced energy demand. If grid resolution obscures material thermal differences, run selected q=1 kWh tests under Section 7 cap or report limitation. No causal comparison from different physical identities.

**Success does not require refrigeration to cause a feasibility reversal.** If compatible hot-weather pairs show only incremental charging or no material response, report that negative result and narrow the refrigerated-specific contribution. If measured data remain unavailable, call the model an approximate electrical-load model, not calibrated thermal physics. Full temperature trajectories, food quality and robust cold-chain control are outside the current scope.

**Deliverables:** `THERMAL_PRIOR_EVIDENCE_MAP.csv`, `THERMAL_PARAMETER_PROVENANCE.csv`, `THERMAL_ENERGY_CLOSURE.csv`, `THERMAL_MATCHED_PAIRS.csv`, `THERMAL_FIXED_VS_REOPT.csv`, `THERMAL_VALIDATION_REPORT.md`, paired energy and operational figures.

**Gate G4:** no stale thermal family merged without proof; paired treatments differ only by declared thermal/weather factor; quantitative cold/hot conclusions are supported or explicitly withdrawn.

---



## 6. External validity and benchmarking (P1)

The project currently has strong software verification and weak matched physical validation. Never conflate them. Seek external evidence at three separate levels, in this order of value:


| Level | Evidence                                                                                             | Permissible inference                         |
| ----- | ---------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| A     | Matched measured BEV truck or TRU data (configuration, mass, speed/grade/weather, energy boundaries) | Empirical comparison on the measured domain   |
| B     | Independent simulator on same documented inputs/cycles, e.g. FASTSim                                 | Cross-model consistency, not field validation |
| C     | Published fleet/OEM aggregate range or kWh/km                                                        | Order-of-magnitude plausibility only          |




### 6.1 Vehicle-energy validation

Inventory existing R-T16 external benchmark (eActros European Testing Tour 1.03 kWh/km at reported 40 t and different operating conditions) and engineering boundary checks. Search public datasets and manufacturer technical material for matching heavy truck duty cycles, vehicle energy measurement, charging curves and vehicle power limits. Candidate sources are listed in Section 11. For measured data, separate net battery discharge, gross traction, grid input, regen, thermal/cabin auxiliaries and charger loss; normalize to kWh/km only with consistent boundaries and actual distance. Record time resolution, payload, total mass, speed/grade, ambient temperature, vehicle pack and missingness. Never compare a 25 t cool scenario directly to a 40 t test as if it were a matched validation. Do not infer an OEM full charging curve from a nameplate or an average charging duration.

If accessible, select a small prospectively defined independent comparison set (e.g. 3–6 varied cycles: flat motorway, rolling grade, uphill/downhill, speed sensitivity). Use the existing physics code with the same parameters, and an independently implemented analytical balance or a pinned FASTSim version with documented equivalent vehicle/cycle parameters. An external simulator is optional when installation or valid configuration is unavailable; do not claim it ran if it did not. Use a separate optional validation environment if needed, not a breaking core dependency. Quantify signed bias, absolute and relative error, MAE/RMSE where appropriate, energy residual, and actual matched sample size; avoid dividing by near-zero reference values. For measured data, retain holdout cycles if any fitting is performed; do not present calibration samples as external test cases. Establish any acceptable error threshold from measurement uncertainty/use case before evaluating outcomes; do not select a threshold afterwards. Explain disagreement rather than hide it.

### 6.2 Candidate accessibility and freight context

Use official ADM service-area and motorway inventories, current legally usable OSM snapshot/geometry, and other authoritative sources where available. For Benguerir (both directions), Larache and Settat, record source-backed site existence, direction, junction/connector accessibility, exit and re-entry, HGV legal access, parking and maneuver suitability, and whether truck charging, connector/power compatibility and grid access are confirmed or unknown. These are distinct attributes; do not convert a fuel service area into a certified electric-truck charger. Quantify graph detour/access only under the modeled graph. If evidence is insufficient, retain a hypothetical site status. Report unknown HGV tags (baseline expanded 397,255) explicitly. Keep the geographically reduced network separate from the optimization decision graph.

Use Moroccan official freight/agriculture/transport statistics (HCP, Ministry, ADM, Morocco Foodex where reliable) for contextual justification of corridor choice and payload scenarios. Never derive OD-specific refrigerated tonnage or national coverage weights from regional aggregate production or motorway lengths. The 14 constructed ODs and 5.3 t payload remain scenario assumptions unless observed trip data are legitimately obtained. Do not create invented demand weights. Include the four excluded eastern ODs and why excluded. Avoid unsupported local legal HOS statements; distinguish the declared simplified single-duty model from Moroccan regulations and note actual law only if authoritative legal source and applicability are verified.

**Deliverables:** `EXTERNAL_DATA_SEARCH_LOG.csv`, `VEHICLE_BENCHMARK_COMPATIBILITY.csv`, `INDEPENDENT_ENERGY_COMPARISON.csv` (or explicit unavailable status), `SITE_ACCESS_EVIDENCE.csv`, `FREIGHT_CONTEXT_PROVENANCE.csv`, `EXTERNAL_VALIDITY_REPORT.md`.

**Gate G5:** report what was actually measured vs simulated vs aggregate, with sources and access limitations. Unavailable external data are not a computational bug; do not falsely label the study field-validated. If external data cannot be obtained, state the narrowed submission scope and researcher-side data request as a separate action item.

---



## 7. Numerical reliability, solver theory and controlled benchmarking (P1/P2)

Do not build a new optimization method or re-prove all 97 historical optimum labels unless the researcher specifically changes the paper scope. The primary aim is credible feasibility.

### 7.1 Mathematical method note

Write a concise author-ready mathematical formulation: decision graph and directed OD set, label state (node/time, tractor/trailer energy, charge eligibility, continuous/daily driving and stationary clocks; cost separate), DRIVE/CHARGE/WAIT transitions, HOS and battery bounds, discretization, terminal condition, objective and all cost units, charging envelope, and exactly what is optimized vs assumed. Clarify daily scope/deadline and that alternate graph routes are restricted. Show the energy-quantum/headroom/taper counterexample to unsafe energy-monotone dominance using an existing verified fixture, not just a hypothetical illustration. If WAIT can replicate the continuation, address that explicitly; demonstrate a real failure of the naive rule, not merely different available actions.

State sufficient conditions for conservative energy-equality dominance (same node/time, equal tractor and trailer energy, cost no worse, charge opportunity and HOS resources ordered, complete Markov state). Prove or carefully limit preservation of successors and continuation cost for actual transition rules, including reset/charge eligibility, waiting, time-dependent charging/weather if any, terminal valuation and exact-state deduplication. If an ordering is not shown safe, gate it or use exact-state dedup only for relevant reference checks. Explain strict incumbent pruning assumptions and valid bounds; negative edge/terminal rewards or incomplete state can invalidate them. Finite-grid exactness is not continuous-problem exactness. Keep B2 38/38 and HOS 142 classification breakdown; report later carryover resolution separately. Do not portray a corrected bug as a novel general theorem without literature comparison.

### 7.2 Bounded numerical sensitivity and baselines

Audit R-T11, R-T14 and D1/D2. Historical Volvo 50% 237.5 kWh nominal rounds to 238 kWh; conservative q=2 floor is 236 kWh. All 12 Volvo-50% primary cases were historically unserved and six available D1 matched legacy references retain classification. This is a sensitivity/qualification, not proof of safety for all initial states. For future protocol default prefer conservative flooring with explicit effective energies; preserve legacy baseline and do not mix. If changing a production default, document impact, version/cache bump and require approval before broad rerun. Test non-grid battery capacity, reserve ceil, initial floor, exact-boundary SOC, regeneration and taper. Inspect per-arc time rounding: upward breaks are not enough to claim globally conservative HOS if driving time is floored. Compare physical clocks, discretized clocks, schedule and final certification; keep raw rounding policy visible.

Preselect at most four material sentinel keys (near margin, power failure, HOS-sensitive and easy control where available). Reuse compatible old convergence rows. Compare q=2 vs q=1 kWh; ts=2 vs ts=1 min; optionally combined finer grid for a demonstrably grid-sensitive case, only within budget. Record actual initial/min/cap kWh and rounding, action sequences, status, cost, duration, minimum SOC, runtime, expansions, memory and certification. If a finer grid changes effective energy or schedule, label it as part of the numerical treatment rather than assuming identical physical initial conditions. Do not assume feasibility is monotone in grid refinement with discrete charging and time/HOS constraints. A plateau across tested grids is a sensitivity result, not proof of convergence to the continuous optimum.

For a small comparable instance subset, use independent oracle/reference and MRLS (dominance on/off where tractable) with equal budgets or explicitly separate budget comparisons. If needed, implement a tiny independently constructed state-expanded shortest-path or MILP check using a separate transition enumerator for a predeclared finite instance. Do not compare the implementation to an external paper with different assumptions and claim superiority. Report solved fraction, LIMIT, valid primal/dual bounds where available, gap definition and denominator, replay correctness and runtime on recorded hardware. A verified incumbent is an upper bound for minimization, not a lower bound; no fabricated gap. Reference oracle tests with all unresolved cases exposed remain valuable.

**Deliverables:** `MATHEMATICAL_METHOD_NOTE.md`, `DOMINANCE_PROOF_SCOPE.md`, `NUMERICAL_GRID_MATCHED.csv`, `COMPARABLE_SOLVER_BENCHMARK.csv`, `NUMERICAL_VERIFICATION_REPORT.md`, regression/adversarial tests.

**Gate G6:** all tests and claims scoped to verified methods, no unproved generic optimality. Any confirmed material solver defect is fixed and impacted claims invalidated/reverified before completion; do not merely document a defect while retaining a strong claim. If scope exceeds budget, mark affected claims blocked/partial and hand back to researcher.

---



## 8. Synthesis for a top-tier applied manuscript (P0)

The coding agent supplies a rigorous evidence package, not a polished manuscript containing unverified interpretations. Read the current LaTeX draft; keep it untouched. Generate `MANUSCRIPT_CORRECTION_MAP.md` with exact section/line or quoted short anchor, stale claim, corrected evidence level, new table/figure path and suggested replacement meaning. Ensure author can immediately distinguish current canonical evidence from historical/withdrawn results. Do not insert fabricated citations or submit a paper.

### 8.1 Recommended narrative

Suggested title (researcher may change): **Operational Feasibility and Charging Infrastructure Requirements for Battery-Electric Refrigerated Freight: A Scenario-Based Assessment of Moroccan Motorway Corridors**.

Four connected research questions: (RQ1) How do hypothetical directional charging configurations alter feasibility? (RQ2) How do departure energy and vehicle parameters interact with direction? (RQ3) How sensitive are conclusions to terrain, reserve, thermal and numerical assumptions? (RQ4) What is lost when simplified planning assumptions replace verified multi-resource operational routing?

The transferable contribution must be more than Moroccan geography or assembling established features: quantify **when** simplifications or infrastructure assumptions change decisions, with paired mechanism analysis and traceable evidence. If novelty is not demonstrated in literature comparison, do not call the method first/unique. Keep the empirical scope explicit. The mathematical verification is an enabling credibility contribution; do not overstate it as general algorithmic novelty.

### 8.2 Required manuscript-ready exhibits (generate programmatically)


| Exhibit                        | Required content                                                                                                                                            |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dataset / model map            | Directed motorway corridors, selected vs omitted ODs, hypothetical direction-specific sites; no freight-flow thickness without data; graph reduction counts |
| Experimental design            | Actual factorial policies, 224 rows vs 136 keys, treatment keys, 3 stressed ODs, current unresolved categories                                              |
| Infrastructure feasibility     | Vehicle/SOC ladder; historical and current identified bounds; 56-row and 34-key denominators; verified vs qualified unlocks                                 |
| Matched directional effects    | Reciprocal 80%-SOC matrix and within-OD 50→80 paired contrasts; route/access mechanism                                                                      |
| Constraint/ablation comparison | Full vs simplified model, paired disagreements and first violated constraints; no unsupported aggregate extrapolation                                       |
| Terrain mechanism              | Chainage elevation/grade/power at failing and control segments; profile sources and speed policies; fixed vs reopt distinction                              |
| Reserve/thermal sensitivity    | 97-key margin distribution (or updated verified denominator); matched TRU effects with energy and time units; cold/hot cases                                |
| Validation and limitations     | External comparison level A/B/C, oracle/solver status counts, negative certificates and reproducibility scope                                               |


Use vector PDF/SVG where supported and 300 dpi PNG preview, accessible colors/line styles, readable fonts, consistent units/denominators, no misleading 3D charts or success-only panels. Use existing figure catalog/plotters where possible. Save exact figure source tables and script/hash metadata; visually inspect actual rendered outputs, not only existence. Captions must identify treatment, denominator, evidence level and relevant qualification. Use fraction vs percentage-point units consistently. Separate primary, sensitivity and historical exhibits; no figure should show old 36/36 B2 or stale counts as current.

### 8.3 Claim-to-evidence matrix

For each C01–C28 and any proposed new claim, record original text/level, proposed text/level, exact sources and paths, treatment identity, numerator and denominator, supporting run IDs/trace/proof, supersession status and remaining limitation. Explicitly audit:

- C01/C02/C03: panel and verified existence vs qualified historical absence; current intervals.
- C04/C07/C08/C28: modeled terrain dependence, not real-road impossibility; fixed vs reoptimized feasibility.
- C05/C06/C19: directional effect only at matched treatments; global location/cost superiority remains withdrawn; verify R-T27 compatibility.
- C09/C10/C12: reserves, energy counterfactual, margin units/denominators and initialization policy.
- C14/C15/C20: thermal/respiration only where included, corrected hot family and limited weather; no cargo-quality claims.
- C16/C17/C18/C21/C22: dominance, oracle/HOS limits, energy-only SKIPPED and corrected units.
- C23/C24/C25/C26/C27: Volvo exclusions at declared model level, reduced graph and unknown HGV/access, no empirical calibration unless obtained, no fleet/grid/queue claims.

Also reconcile the authoritative R-T28c payload envelope vs SOC brackets and similarly named experiment cells with distinct fingerprints. Do not infer monotonic payload feasibility or bracket thresholds without compatible runs. Preserve the known 2 LIMIT→OPTIMAL replacements and 1 unresolved LIMIT unless valid new evidence supersedes them. Keep primary 5.3 t cargo separate from heavier sensitivity cases and total combination mass.

**Deliverables:** `MANUSCRIPT_CORRECTION_MAP.md`, `PUBLICATION_RESULTS_REPORT.md`, `CLAIM_TO_EVIDENCE_SUCCESSOR.csv`, `TABLE_FIGURE_CATALOG.csv`, generated figures and source tables, `LIMITATIONS_AND_SCOPE.md`.

**Gate G7:** every active figure and substantive claim traceable to authoritative evidence; no unsupported inference; reviewed manuscript correction map complete. Do not declare manuscript submission-ready merely because the software passes tests.

---



## 9. Execution budget, sequencing and stopping rules

The following caps are proposed engineering limits, not claims that the runs have been completed. Freeze exact counts and wall-time budgets before execution. Reuse valid cases; fewer new runs are preferable. One solve means one actual solver invocation on a unique treatment (including reference solves and escalations); cheap analyses/replays are logged separately. Do not multiply caps by vehicle or corridor.


| Work package                       | Max new solver invocations | Notes                                                                              |
| ---------------------------------- | -------------------------- | ---------------------------------------------------------------------------------- |
| Negative key recertification       | 39                         | Material predecessor and I3 negatives first                                        |
| Simplified model sentinels         | 16                         | Missing matched treatments only, up to 4 keys                                      |
| Terrain/speed external follow-up   | 12                         | Conditional on material protocol issue or credible new data; existing C3–C5 reused |
| Thermal ablation                   | 24                         | Missing compatible hot/cool treatments, up to 6 base keys                          |
| Grid/reference/solver verification | 16                         | Up to 4 sentinels plus small reference comparisons                                 |
| Escalation pool                    | 12                         | At most one escalation per material unresolved key across packages                 |
| **Maximum overall**                | **119**                    | Hard cap, not a target; all new solves count                                       |


Use existing standard 300 s / 1,000,000 expansion caps where compatible; at most one escalation per material unresolved key (600 s / 5,000,000 expansions). Tiny independent oracle/reference cases may use smaller explicit state/time caps. Upper bound on aggregate solver time if all standard and escalation caps are reached is about 11 hours (107×300 + 12×600 = 39,300 s, excluding preparation/replay and external acquisition). Record CPU, RAM, OS, Python, lockfile, workers, elapsed time and actual caps; avoid parallel execution if it alters comparable timing or exceeds resources. Cap external source acquisition at a predeclared search effort (e.g. 2 hours of active search); do not repeatedly search for unavailable measurements. If budgets are infeasible in the actual environment, freeze a lower cap before outcomes and report which cases remain unresolved. If a material defect demands wider recertification, stop the affected claim and provide a scoped approval request; do not exceed the cap. No unbounded retries or status inflation.

Order: G0 baseline -> G1/G2 core evidence (derive transition inventory first) -> G3 terrain and G4 thermal/ G5 external evidence -> G6 mathematical/numerical checks -> G7 synthesis -> G8 final release integrity. After each gate write a checkpoint with completed files, test results, actual solve counts, unresolved issues, decision log and next authorized task. Fail closed when mandatory data/identity/semantics are missing; proceed with unrelated valid tasks. Stop the campaign after G8 and researcher handover, even if the desired scientific effect is small or absent.

---



## 10. Code quality, validation and final evidence integrity (P0)

Keep backward compatibility or explicitly migrate schemas. Add regression and negative tests to existing suites rather than inventing a second validation system. In particular check that tampering with one data byte, effective treatment, status, denominator, evidence path, figure source, claimed proof or units fails the appropriate validator. Include negative examples of a LIMIT labeled infeasible, legacy `OPTIMAL` promoted without proof, SKIPPED energy treated as false, direction-blind station claimed authorized, mismatched fixed-plan hash, false external-validation flag, old thermal fingerprint reused, and duplicate scenario keys counted as independent. Tests must assert failure for the intended reason, not merely any exception. Avoid validator rules that pass by checking the expected literal number alone; derive counts and claims from underlying records. Use a successor validator/version rather than weakening existing V01–V23 gates.

Run the actual locked environment instructions and workflow-equivalent checks (adapt shell syntax to platform):

```sh
python -m venv .venv
# Activate using platform-appropriate command
pip install -r requirements-lock.txt
pip install -e '.[dev,dem,extract]' --no-deps
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --url https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/download/multiroute-graph-v2/multiroute_graph.zip
python scripts/final_evidence/restore_multiroute_graph.py --check-only
pytest -q -m 'not integration'
pytest -q -m integration
pytest -q tests/unit/test_final_validators_negative.py tests/unit/test_multiroute_graph_restore.py
python scripts/final_evidence/validate_final_evidence.py
python scripts/final_evidence/smoke_reproduce.py
python scripts/final_evidence/verify_release_manifest.py --git
```

Verify actual argument requirements from checked-out scripts; run new campaign-specific tests and validator, check skip policy as CI does. Generate a new campaign manifest with SHA-256 hashes, run inputs, outputs, sources and exact code revision. If integrating the main registry/manifest, use existing legitimate generation scripts, preserve historical snapshots, and verify read-only after regeneration. Never regenerate checksums merely to conceal an unauthorized change. Do not rerun destructive historical plot inspection commands (see prior handover). Correct stale README (graph archive and Linux CI) and active evidence index/registry only after successor results are valid; if modifying the handover, make a successor with historical context intact (38/38 authoritative, 36/36 stale). Do not claim new green CI until exact new commit receipt is available. If unable to push or run CI, state local checks and CI pending; do not use baseline green badges as new evidence.

**Final handover directory:** PV with `FINAL_RESEARCHER_HANDOVER.md`, `FINAL_GATE_STATUS.csv`, `RUN_BUDGET_ACCOUNTING.csv`, `SOURCE_PROVENANCE.csv`, `REPRODUCTION_COMMANDS.md`, `KNOWN_LIMITATIONS.md`, and machine-readable successor tables/registry/manifest. Include changed-file list and diff summary, commit SHA, test counts/skips, exact CI URLs if actually available, which data were inaccessible, and what the researcher needs to do outside coding (e.g. request pavement survey/telemetry). Label each item COMPLETE / COMPLETE_WITH_QUALIFICATION / BLOCKED / NOT_APPLICABLE. A claim can be removed/downgraded when evidence is unavailable; missing mandatory checks cannot be presented as successful.

**Gate G8:** tests/validators passed for the current change set (or explicit blockers); manifest verification succeeds; authoritative claim ledger and figures reconcile; no paper edits or unauthorized publication; no unresolved critical defect behind an active strong claim. Distinguish computational completion from external physical validation and publication readiness. Stop.

---



## 11. Verified literature and data-source starting points (additional research, not repository results)

The following links were located through web searches on 2026-12-13. They are **starting points**, not an exhaustive systematic review. The coding agent must resolve author list, venue, date, DOI, accessible sections, actual supported claims and licensing before using them in manuscript-ready references. Do not pretend to read unavailable full text; distinguish abstract-only access. Build a literature matrix with citation, exact link/DOI, problem scope (single/fleet; OD/VRP; siting vs fixed sites), direction/access, physics, power/grade, charging taper, HOS, refrigeration, empirical data, uncertainty, method/optimality, benchmark and what differentiates the current work. Include at least the nearest 2024–2026 studies and foundational papers; search by keywords and backward/forward citations; record search queries, dates, inclusion/exclusion rules and unresolved access. Do not assume that absence from one paper establishes novelty.


| Source                                                                                                                                                                                                                           | Relevance / task                                                                                                                                                                                                                                  |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [The charger location problem with routing and driver working hours for long-haul electric heavy-duty trucks (2026)](https://www.sciencedirect.com/science/article/pii/S0968090X26000860)                                        | Closest competitor: charger siting, HOS, discretized network, real-network numerical experiments. Compare scope and approach; integration of these features alone is not novel.                                                                   |
| [Joint routing and charging for electric trucks with station-varying charging power and electricity price (2026)](https://www.sciencedirect.com/science/article/pii/S1366554526001894)                                           | MILP and decomposition with partial charging; compare decision scope and benchmark assumptions, not incomparable run times.                                                                                                                       |
| [Cost-Effective Routing of a Single Heavy-Duty Battery Electric Truck (2025)](https://doi.org/10.1016/j.ifacol.2025.07.077)                                                                                                      | Routing, charging, speed and resting; important for near-reserve and speed-policy discussion.                                                                                                                                                     |
| [Is electric truck a viable alternative to diesel truck in long-haul operation? (2024)](https://www.sciencedirect.com/science/article/pii/S1361920924000762)                                                                     | Coordinated routing, driver scheduling and charging; applied feasibility/cost scope.                                                                                                                                                              |
| [Toward efficient transportation electrification of heavy-duty trucks: Joint scheduling of truck routing and charging (2024)](https://www.sciencedirect.com/science/article/pii/S0968090X24000159)                               | Existing integrated operational methods.                                                                                                                                                                                                          |
| [Robust routing for a mixed fleet of heavy-duty trucks with pickup and delivery under energy consumption uncertainty (2024)](https://www.sciencedirect.com/science/article/pii/S0306261924007906)                                | Data-informed robust energy/routing; distinguish deterministic profile sensitivity from actual robust optimization.                                                                                                                               |
| [Optimizing carbon footprint in long-haul heavy-duty E-Truck transportation (2025)](https://www.nature.com/articles/s41467-025-64792-2)                                                                                          | Grade- and speed-dependent FASTSim energy modeling, large-network routing; reference for independent model benchmarking and model-scope comparison.                                                                                               |
| [Assessing battery electric truck feasibility in heavy-duty logistics fleets: Insights from GPS-based energy simulations and charging load profiles (2026)](https://www.sciencedirect.com/science/article/pii/S2590116826000743) | Real GPS-based German fleet activity with open data/code reported; check actual access and anonymization, regional/long-haul scope; GPS duty cycles are not necessarily measured BEV energy.                                                      |
| [Bank et al., Thermal and power consumption model of an electrically refrigerated trailer (2025)](https://doi.org/10.1016/j.ijrefrig.2025.04.026)                                                                                | Experimentally tested detailed TRU model. Justify steady approximation and independent thermal ranges; do not transfer validation statistics to our model. [Publisher page](https://www.sciencedirect.com/science/article/pii/S0140700725001744). |
| [Refrigerated electric vehicle routing considering time-dependent temperature energy consumption models (2025)](https://doi.org/10.1007/s10479-025-06579-8)                                                                      | Refrigeration and routing interaction already studied; distinguish collection/delivery application from motorway HGV missions and matched directional feasibility.                                                                                |
| [Montoya et al., The electric vehicle routing problem with nonlinear charging function (2017)](https://doi.org/10.1016/j.trb.2017.02.004)                                                                                        | Foundational nonlinear charging; do not claim taper integration is new.                                                                                                                                                                           |
| [Schiffer & Walther, The electric location routing problem with time windows and partial recharging (2017)](https://doi.org/10.1016/j.ejor.2017.01.011)                                                                          | Foundational location-routing and partial charging.                                                                                                                                                                                               |
| [The electric location-routing problem: improved formulations and effects of nonlinear charging](https://doi.org/10.1111/itor.70305)                                                                                             | Recent related formulation; verify bibliographic date and full text before use.                                                                                                                                                                   |
| [Copernicus DEM official product description](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)                                                    | Official DSM scope; obtain product handbook/metadata and explain pavement limitation. [DEM API documentation](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM.html).                                                      |
| [FASTSim official project](https://www.nlr.gov/transportation/fastsim) / [documentation](https://natlabrockies.github.io/fastsim/)                                                                                               | Candidate independent simulation comparator; pin version and input equivalence; not automatic empirical validation.                                                                                                                               |
| [NACFE Run on Less – Electric DEPOT](https://nacfe.org/research/run-on-less/run-on-less-electric-depot/)                                                                                                                         | Operational BEV telemetry/reporting candidate; verify access, vehicle class, payload, duty and measurement boundary before comparisons.                                                                                                           |
| [UC Davis tomato postharvest factsheet](https://postharvest.ucdavis.edu/produce-facts-sheets/tomato)                                                                                                                             | Commodity maturity, recommended temperatures and respiration conversion; distinguish thermal vs electrical demand.                                                                                                                                |
| [ADM official motorway network](https://www.adm.co.ma/fr/nos-autoroutes) / [ADM toll and service areas](https://www.adm.co.ma/fr/gares-de-peage-et-aires-de-services)                                                            | Official corridor and direction-specific service-area context. Not confirmation of HGV charger installation, geometry or pavement grade.                                                                                                          |
| [HCP Morocco](https://www.hcp.ma/)                                                                                                                                                                                               | Official transport/agricultural context; obtain exact statistical release, period and scope. No invented OD freight weights.                                                                                                                      |
| [IEA Global EV Outlook 2025 — heavy-duty vehicles](https://www.iea.org/reports/global-ev-outlook-2025/trends-in-heavy-duty-electric-vehicles)                                                                                    | Broader heavy-duty charging context; check for newer relevant edition and distinguish international vs Moroccan conditions.                                                                                                                       |


**Literature deliverables:** `LITERATURE_SEARCH_LOG.csv`, `CLOSEST_WORKS_COMPARISON.csv`, `NOVELTY_AND_POSITIONING.md`, verified candidate bibliography entries (outside `paper/`). Explain how your chosen research questions differ from closest methods without inventing priority claims. Target journal scope should be decided by researcher after evidence gates, not by coding agent based on unverified quartile or acceptance promises.

---



## 12. Future research, explicitly excluded from this campaign

Potential second paper: joint directional infrastructure location-routing with representative demand, candidate availability, exact/bounded subset search, investment costs and grid/queue constraints. Potential third paper: robust/stochastic cold-chain electric freight with time-dependent refrigeration and product temperature control. These directions require separate questions, data and validation. The current 512 possible subsets of nine sites are not optimized; do not expand this campaign just to prove global placement. Full external field measurement acquisition is a researcher-side collaboration, not an agent task that can be faked or declared complete.

## 13. Final instructions to the agent

Start by reading the baseline and writing the inventory/plan. Then execute the priority gates, not just produce another theoretical report. Make code changes, run necessary focused experiments, persist machine-readable outputs and tests, and generate manuscript-ready evidence. A phase is not complete because its script exists; report actual executed status and proof. When an empirical source is inaccessible, preserve the unresolved disposition, narrow the claim, and continue independent tasks. If a critical assumption changes, assess impact and version the new protocol; never silently backfill historical results. Stop at the defined budget/gates and deliver the handover.

The desired scientific outcome is **a transparent, falsifiable and defensible applied research paper**, with matched explanations, robust interpretation of limited evidence and credible empirical comparison where possible. The desired outcome is not necessarily higher coverage, more feasibility reversals, more refrigeration influence, or a positive result for every experiment.