# E-Track — Final scientific evidence closure and targeted research extensions

**Version:** 2026-11-28 · **Reference commit:** `70e7bfecb5906d76aaa3938586c686be48aa2097`

**Intended location:** `prompts/2026-11-28_final_scientific_evidence_closure.md`

## 1. Mission, scope and execution rules

Act as a senior transportation researcher, operations research scientist, numerical verification specialist and GIS/data engineer. Execute this prompt in the repository, not merely propose an implementation plan.

We are preparing an applied transportation journal study of battery-electric refrigerated freight on Moroccan road corridors, provisionally targeting *Transportation Research Interdisciplinary Perspectives* (TRIP). Our research instrument is the existing MRLS implementation. The scientific contribution is the interaction of directional charging accessibility, vehicle configuration, payload, departure energy, terrain and operational/numerical assumptions. We do not claim a new generic routing algorithm.

**Do not write or format the manuscript in this campaign.** Produce validated numerical evidence, dataset characterization, maps, graphs and tables. Do not add cities, unrestricted placement enumeration, fleet queueing, grid sizing, economic optimization, a new solver, or full multi-day HOS. These are outside the agreed scope. Do not modify physical assumptions to force higher coverage. Negative findings are acceptable.

Before modifications: inspect current HEAD and working tree, preserve a recoverable baseline, identify all applicable existing scripts/results, and freeze a finite scenario inventory with solver budgets, escalation rules and acceptance checks. If HEAD is newer than the reference, reconcile changes instead of overwriting them. Reuse results only when actual effective scientific fingerprints match. Keep original records immutable. Consolidate into `results/final_evidence/`, not competing copies of the same authoritative table. Work in priority order. For an unresolved computation, preserve the status, bound the claim and continue with independent tasks; do not run indefinitely.

## 2. Verified starting point — preserve, do not force

The following are historical five-minute-grid, 2 kWh-grid, 5.3 t payload, tapered-charging primary results (224 scenario evaluations, 162 served; equal weights, not observed freight demand):

| Vehicle/SOC scenario | I0 none | I1 Benguerir CA | I2 I1 + Larache RT | I3 I2 + Benguerir AC |
|---|---:|---:|---:|---:|
| eActros stressed | 9/14 | 11/14 | 12/14 | 13/14 |
| eActros common 80% | 11/14 | 12/14 | 13/14 | 14/14 |
| Volvo stressed | 7/14 | 7/14 | 8/14 | 8/14 |
| Volvo common 80% | 8/14 | 9/14 | 10/14 | 10/14 |

I3 is three directional installations at two geographic service-area locations, not three verified operating stations. Existing evidence also includes the corrected 10 t Casablanca–Agadir case (75 min charging, min SOC 11.43%), controlled energy-grid case at 15 t, time-grid recovery of Volvo Marrakech–Agadir for all four infrastructure portfolios, six constant/taper charging runs, paired Volvo infrastructure comparison, 45 headline robustness runs, 45 reconstructed eActros stressed itineraries, and 328 manifest artifacts with zero committed size discrepancies and successful Linux CI verification. These are reference results, NOT required numerical targets after corrections.

Key directories: `results/final_evidence/experiments/{time_discretization,payload_conflict_p0,charging_taper_comparison,primary_i0_i3_panel,volvo_settat_vs_benguerir,executed_route_geometry,journal_p2_p4}`, `results/final_evidence/tables/`, `results/final_evidence/figures/`, `results/final_evidence/dataset/`, and `scripts/final_evidence/`.

## P0 — Correct HOS semantics and the Casablanca–Tangier interpretation (mandatory)

### P0.1 — Conservative resource limits and shared policy

In `src/morocco_etruck/optimization/resource_transitions.py`, `_hos_limits` currently rounds 270/ts, 45/ts and 540/ts using `round`. In `scripts/run_final_operational_correction.py`, `need = int(round(45.0 / ts))` controls the wait allowance. At ts=2 minutes, 22 steps equal 44 minutes, not 45. The conservative uninterrupted-break formulation requires:

- Maximum continuous and daily driving: floor the allowable number of time steps (unless using a separate exact physical duration resource).
- Minimum uninterrupted qualifying break: ceil the required number of time steps; ts=2 requires 23 steps = 46 min.
- Align waiting allowance, search transitions, dominance/pruning, replay, diagnostics, resource limits and audit semantics. Search for all other occurrences of these conversions, including explicit overrides. Do not let a shorter break reset the physical driving resource.
- Test 1-, 2-, 3-, 4-, 5-, 7-minute and boundary cases as supported; tests must detect unsafe rounding, stationary actions at different/ineligible locations, and interrupted breaks. Keep time units unambiguous.
- Keep continuous driving, daily driving, elapsed duty and stationary time separate. Verify the same rest-node eligibility in search and replay. Charging qualifies only under the driver-relieved-of-other-work assumption. Pass the actual refrigeration flag to schedule-related energy calculations rather than hardcoding `refrigeration_on=True` when this could affect a counterfactual.
- For a single-duty mission starting immediately after daily rest, document the available duty window with the 12 h daily-rest assumption; apply a conservative explicit elapsed-duty scope or report unsupported compliance. Do not confuse a 20 h search horizon or 24 h classifier with a legal duty window. Do not implement full multi-day routing.

Consult the original [Moroccan Decree 2-10-314, Articles 15–19, Bulletin officiel 5878 bis](https://www.sgg.gov.ma/BO/bo_fr/2010/bo_5878-bis_fr.pdf). Check later amendments and applicability. Article 19 permits qualifying split breaks of at least 15 minutes; our uninterrupted 45-minute policy is a deliberately conservative restriction, not full regulatory certification. No legal access claim for unverified parking/charging locations.

### P0.2 — Casablanca–Tangier frozen-itinerary experiment

Current evidence: physical driving 266.15 min; total per-arc rounded driving 300 min at ts=5 and 282 min at ts=2; CHARGE=10 min and WAIT=35 or 34 min respectively. The 2-min 44-min stationary block is not a 45-min qualifying break, even though the physical itinerary may pass because it finishes within 270 min. One-minute search returned LIMIT_REACHED. `P1_closure_time_discretization_notes.md` and `SCIENTIFIC_CLOSURE_STATUS.md` wrongly characterize the waiting as mostly physically required.

1. Retrieve the exact solved itinerary, original graph/masks, station and action sequence. Extract actual prepared drive increments (not only inferred ceil), cumulative driving since the last qualifying break, stationary duration and energy balance. Verify physically continuous segments and driver-rest eligibility.
2. Replay the frozen route with the same 10 min charging action and the additional WAIT removed, recomputing all physical SOC, auxiliary and refrigeration energy, arrival time, break audit and reserve checks. Test additional wait values only if justified. Do not use a stale trace's SOC values. If it passes, report a physically valid witness under the modeled policy; it is not an optimum or a coarse-grid search-certified solution. If it fails, identify the precise mechanism.
3. Rerun ts=2 using corrected break rounding; rerun ts=1 or a small independently verified HOS-resource refinement within fixed budgets if needed. A fixed-route replay/witness is preferable to unlimited flexible-route search. If a search times out, retain LIMIT_REACHED. Include I2 and I3 and note that both named SOC panels use 80% for this OD; deduplicate computations only with matching fingerprints, preserve both scenario keys.
4. Reconcile all timing reports. Never claim that legally mandatory waiting exists merely because coarse search chose it. Explain physical-vs-search feasibility and that the objective is not necessarily travel time minimization.

### P0.3 — Refined coverage and numerical reliability

Preserve the conclusive Volvo Marrakech–Agadir witness (265.62 physical min; 285/270/268 rounded min at 5/2/1-minute grids). Reconfirm the affected cases after P0.1. It recovers at both finer grids across I0–I3 without charging; this is not evidence of additional infrastructure need. Keep the historical energy-grid case: eActros Agadir–Casablanca, 15 t, 80% SOC, Benguerir AC, q=5 infeasible, q=2/1 feasible.

Screen all primary, alternative Volvo, payload and relevant robustness records for numerical exclusions and incorrect break resets. `affected_case_inventory_224plus.csv` exists; verify its segment logic using exact action types, nodes, actual prepared step counts and qualification rules. Do not infer physical infeasibility from coarse-grid exclusion. Recover energy-only traces when relevant.

Select a consistent corrected numerical protocol for **new** experiments. Prefer the corrected 2-min or another justified resolution, with sensitivity/witness checks where necessary. If full matched fine-grid 224-cell reproduction is computationally reasonable within the frozen budget, do it. Otherwise keep the five-minute ladder as a labeled historical baseline; present matched refined subsets and a separately labeled physically audited witness lower bound (union of distinct missions, no double-counting). Do NOT call this union a full fine-grid coverage panel or assume untested failures persist. Explicitly distinguish feasible witnesses, discrete optimality, model-infeasible and unresolved. Show the theoretical per-segment ceil slack bound 0 ≤ error < n·Δt and empirical slack, without claiming mathematical novelty. Add regression tests and update R-T14/R-Fig10b, affected coverage/duration figures, closure and findings reports.

## P1 — Eliminate scientific-protocol drift (mandatory)

The 10 t contradiction was resolved by the speed-policy patch. However, `run_p2_p4_journal_campaign.py` and `complete_journal_remaining_gaps.py` use `run_remaining_p2_p3._prepare`/`_eval_row` without an obvious enclosing `stage_c._patch_realistic_speed_policy()`; the new payload script is patched, but the older refrigeration/capacity families were not regenerated in the closure commit. This is a source-level risk, not proof that every older record is wrong.

- Audit the effective preparation of all primary and secondary experiment families: speed adaptation (peak/continuous power and floor), time/energy grid, vehicle/thermal inputs, DEM, actual temperatures, taper, rest eligibility, SOC rounding, route mask, objective, and solver limits. Use actual prepared fields and tables, not labels or only the Git SHA. Compare representative DRIVE increments and power flags. Distinguish a valid within-family matched counterfactual from one compatible with the main protocol.
- Introduce a small shared configuration/preparation helper or explicit configuration rather than relying on inconsistent global monkeypatches. Ensure cache keys include all scientific factors and artifact hashes, and cannot reuse a prepared template from another resolution or charging model. Assert the effective settings after prepare. Include successful and failed/error rows in provenance, but never treat an error row as a completed cached result.
- Rerun the affected subset only, including the 11 controlled refrigeration cells and six battery-capacity/context cells if their effective speed/other settings differ materially or cannot be verified. Historical unpatched results remain labeled non-authoritative for cross-family comparisons. The 600 kWh hypothetical Volvo holds vehicle mass fixed; do not imply physical battery redesign.
- Verify R-T05, R-T18, fine-grid brackets and figures use compatible records. P6 historical 10 t Agadir result now agrees with the patched result; preserve both variants as mechanism evidence. Audit whether all previous 17 heavier-payload keys have an authoritative equivalent (including no-site baselines), not simply the newly generated subset. Recompute actual effective SOC and use conservative initialization for boundary tests, logging both requested and actual usable energy. For all comparisons, use exact scenario keys and per-row fingerprints.

Output a protocol compatibility ledger (`experiment_protocol_compatibility.csv`) including family, source commit, effective settings/hashes, compatibility, required rerun and reason. Every affected downstream artifact must be regenerated or visibly labeled historical.

## P2 — Quantify the cost of ignoring directional infrastructure access (highest-value new experiment)

The dataset already contains `od_candidate_accessibility_direction_blind_counterfactual.csv` and `figures/supplementary/S-Figure_direction_blind_access.*`. These are accessibility diagnostics; they do not establish changes in operational coverage. The analyzing agent recommends turning this into a controlled mission-level counterfactual. This is the **one primary substantive extension** beyond correctness fixes.

### P2.1 — Design

Compare two models while holding all other parameters and the original directed road graph fixed:

- **A: direction-aware, physically modeled access** — actual allowable direction/site connections, existing station identities and access restrictions.
- **B: deliberately optimistic direction-blind charging availability** — allow a selected directional investment to be used from its corresponding opposite carriageway only where the existing mapped opposite-direction service-area/route anchor supports a clearly defined surrogate charging opportunity. Use validated pairing, e.g. Benguerir CA/AC and, if justified, Settat CA/AC. Activate a counterfactual opportunity on the already traversable direction; never create a wrong-way road edge, teleport truck, connect unrelated coordinates, or describe the surrogate as a real charger. If no defensible opposite anchor exists, mark not applicable. Hold unrelated rest nodes and route geometry constant; account explicitly for any added access distance/time or state the optimistic zero-transfer assumption. Do not silently convert the counterfactual to a real two-direction investment.

The same nominal **investment count** must be compared, with distinct accounting of activated charging opportunities. Direction-blind is a deliberately optimistic accessibility assumption, not a physically certified plan, lower actual investment cost or an observed facility. Preserve topology constraints and consistent numerical protocol. Verify that direction-aware accessibility is a subset of the counterfactual only where the construction truly guarantees nesting; investigate any status/route anomalies and solver limits.

### P2.2 — Bounded execution

Predefine the 14-OD panel, select I1 and I2 (where Benguerir AC is not already installed), both vehicle configurations, and one common departure-SOC regime. This is at most 56 direction-blind scenario evaluations plus the matched direction-aware counterparts if compatible results cannot be reused. Use the corrected protocol from P0. If compute budget is limiting, predefine a smaller subset based on accessibility differences **before** outcomes; report denominator and selection. Include Agadir→Casablanca, Casablanca→Agadir, Casablanca→Marrakech and Marrakech→Casablanca as appropriate, plus at least one no-change control. Add one targeted stressed-SOC/Settat contrast only if it materially clarifies the mechanism (cap 8 additional paired cells). No new cities or sites. I3 can serve as a labeled real two-direction benchmark, not automatically as an investment-equivalent control.

Report mission-level solver and audit status, accessible site identities, actual vs surrogate visited charger, distance, charging duration, SOC reserve, feasibility and paired differences. For B report energy/operational validity **within the counterfactual topology**, not real accessibility certification. An actual physical execution witness requires the direction-aware graph. If no coverage change occurs, report the negative result. If coverage differs, identify the unlocked ODs and whether a real opposite-direction installation provides the same benefit, without claiming investment savings or optimal location counts.

Deliver a direction-aware vs optimistic direction-blind map (clearly separate surrogate markers), OD-by-site accessibility matrix, matched feasibility matrix, coverage table, and a small diagnostic table explaining the change in accessibility, route and SOC for the most important mission. Use existing GIS sources and explicit directional IDs.

## P3 — Operational feasibility envelopes and targeted heavier payloads (bounded high-value extension)

The full headline panel is a deliberately light 5.3 t research scenario, not a representative measured Moroccan load. We already have many 10/15 t points; the aim is to consolidate these into a **dispatch and infrastructure decision envelope**, not duplicate them or manufacture smooth surfaces.

1. Freeze a small matched panel before executing: Casablanca→Marrakech, Casablanca→Agadir, Agadir→Casablanca and Casablanca→Tangier; eActros and Volvo; 10 t and 15 t; departure SOC 50% and 80%; no infrastructure versus one corridor-appropriate directional configuration (e.g. I1 southbound, Benguerir AC northbound, I2 for Casa–Tangier). At most 64 combinations; reuse matching prior cells. Keep I0 and appropriate installed sets exactly declared; no substitution of a directional site for another in a matched comparison. Check gross mass limits. Include 5.3 t existing reference records when compatible; label differences in numerical policy.
2. For a small predefined set of high-value corridor/vehicle/payload/site combinations, use existing SOC brackets and targeted extra test points (cap 24 new evaluations total, excluding the 64 above). Prioritize the two southern corridors and Agadir–Casablanca. A finite bracket between last tested infeasible and first tested feasible is useful; do not assert monotonicity unless established. Bisection is only valid if justified, including charging/regen/reserve constraints and numerical-grid effects; otherwise sample and report observed points. A LIMIT_REACHED is neither a lower nor an upper infeasibility bound. Do not interpolate an exact continuous threshold or claim guaranteed feasibility at every larger SOC.
3. Use identical route masks and operational policy for pairs. Document actual SOC after rounding and finite resolution. Report scenario weights as equal unless external demand is available and defensibly incorporated; do not add demand calibration now. For comparative measures, distinguish percentage points from relative changes.
4. Build a compact decision table: can raising departure SOC, selecting a larger-battery configuration (including the existing controlled fixed-mass counterfactual), or providing an appropriate directional charging opportunity restore the same mission? This is a feasibility substitution comparison, not an economic equivalence or national recommendation. Keep all other factors matched for each comparison and label full vehicle changes versus capacity-only changes.

Deliver observed-point payload/SOC heatmaps, threshold-bracket tables, paired heavier-load results, and an intervention comparison table. Show tested feasible, model-infeasible, unresolved, audit-failed and untested states separately. No inferred colored feasibility region unless explicitly labeled illustration; actual scientific plots should use tested points/brackets. Include negative results. Do not expand this panel further merely to increase coverage.

## P4 — Consolidate existing physical mechanisms, not new broad experiments

- **Nonlinear charging:** preserve matched constant/taper runs for three Casablanca–Agadir scenarios (65/65, 30/30, 45/55 min under the historical policy). Verify the actual taper flag in prepared instance, CHARGE actions and continuous replay. Distinguish the fixed-SOC interval calculation from reoptimized schedule; use `usable_kwh*(SOC_end−SOC_start)` for net stored energy, and separate trace charging delivery, stationary drain, charger losses and grid input as supported. Existing offline minutes are idealized interval calculations; state whether auxiliary loads are excluded. Do not equate trace `charge_kwh` with net storage or grid energy. Check actual arrival/target SOC in constant vs taper cases. Quantify effect on journey duration and break interaction; no coverage effect is established by six feasible cases. Model curve is assumed research envelope, not OEM-calibrated. Fix R-T23/R-T23b and R-Fig12 labels if needed.
- **Terrain and routing:** preserve fixed-route vs reoptimized comparisons; do not merge different route geometry or starting SOC into a terrain-only contrast. Keep gross traction vs net battery-energy demand distinct, missing energy as missing for unsuccessful solves. Highlight the 50%-SOC Casablanca–Marrakech flat fixed feasible / DEM fixed infeasible / DEM flexible feasible mechanism. If any affected protocol changes this result, update transparently.
- **Refrigeration:** preserve nominal precooled 9°C tomato case and hot/higher-UA sensitivity after compatibility checks. Report small conditional electrical demand and near-reserve effects, not cargo-temperature compliance, empirical calibration, or universal cold-chain insignificance. Use meaningful gross/net energy denominators consistently. Do not run another broad refrigeration campaign.
- **Volvo infrastructure preference:** preserve Settat+Larache vs Benguerir+Larache 5-min coverage reversal (stressed 9 vs 8, common 80% 9 vs 10) and the paired common-served comparisons (all objective ties in existing paired records). Recheck only affected comparisons under corrected policy; report paired route/time/energy differences, coverage separately, and note selection effects. Do not claim objective is journey time or commercial truck superiority.
- Keep the physical provenance and engineering checks. No simulation count can replace missing real Moroccan truck measurements. Existing manufacturer and published road-test comparisons are order-of-magnitude plausibility only. Document the limits of the tractor-battery-powered refrigeration assumption and unknown HGV access.

## P5 — Final maps, dataset tables and scientific figures

Keep the dataset a first-class research deliverable. Use the actual constructed geographic and operational dataset. The 45 eActros stressed routes in R-Figure 2 now have 464 reconstructed arc records with no reported missing geometry or flat fallback. The audit also has some arc polyline length differences; inspect outliers and check real endpoint continuity, parent-slice direction, coverage and route length rather than only `n_geom_points≥2`. Apply equivalent checks to every newly plotted witness/counterfactual. Preserve raw 23% gradient over 2.61 m and its documented likely sub-resolution artifact; do not automatically clip. Distinguish observed terrain from reconstructed/assumed values. Do not assert legal truck access from topology alone.

Prioritize the following scientific figure groups; use existing numbered figures and update rather than duplicate. Main vs supplementary classification is required. A compact collection of ~8–10 main candidate figures (multi-panel where useful), plus supplementary material, is preferable to many redundant charts.

| Figure group | Required scientific content |
|---|---|
| Dataset geography (D1/D3/D4) | Real road geometry, study extent, OD inventory vs selected panel, candidate coordinates/directions, paired carriageway inset; distinguish hypothetical infrastructure |
| Dataset construction (D2) | Geographic network layers, route alternatives and reduced decision graph; verified counts and processing |
| Dataset terrain and descriptive statistics (D5/D6) | Ordered route-specific profiles, gradients, route distances/diversity, weather and quality coverage; distinguish directed lengths from physical road centerlines |
| Primary results (R1/R3) | Historical and any matched refined coverage, complete mission-status matrix, both vehicle/SOC scenarios; witness bounds separate |
| Directional mechanism (new) | A/B access maps, paired access/feasibility matrix, specific unlocked missions and actual vs surrogate sites |
| Operational envelope (R4) | Tested payload–SOC points/brackets, matched baseline/configuration and vehicle, intervention substitution |
| Executed mission profile (R2/R5) | Real executed map, aligned elevation/SOC/time, charging and waiting, direction and reserve; no fabricated interpolation |
| Physical mechanisms (R6/R8/R9/R11/R12) | Terrain/flexibility, energy accounting, nonlinear charging, thermal and combined stress effects; distinguish fixed-path vs reoptimization |
| Numerical reliability (R10/R10b) | Actual energy/time grid classifications, runtime, accumulated HOS resource, waiting counterfactual and physical witness |

Dataset tables: source/provenance, network statistics, all OD/path records and inclusion/exclusion reasons (18 constructed vs 14 selected, nine candidates vs original inventory), exact directional site inventory, route terrain/weather characteristics, completeness/quality, vehicle/thermal/charging parameters with evidence classification. Keep raw source, acquisition date, licensing, observed/derived/simulated distinction and data dictionary. Recount from actual artifacts if necessary.

Results tables: full experiment design, historical vs corrected numerical policy, infrastructure coverage, all mission-level records, paired directional access and Volvo comparisons, heavier payload and SOC brackets, physical and charging comparisons, time/energy resolution, feasibility witnesses, validation and limitations. Never use zero for missing metrics. Generate all figures/tables programmatically from authoritative rows, with units, denominator, experiment IDs, source-data CSV and regeneration scripts. Use accurate geographic projection, scale bar, attribution, readable legends, colorblind-safe design, status symbols and sensible precision. Produce synchronized PDF and high-resolution PNG (SVG where practical), inspect final exports at publication dimensions, and remove competing stale versions from the authoritative catalog. Record source tables, script, status and main/supplementary role in one figure/table catalog.

## P6 — Final reproducibility and evidence integrity (mandatory)

The current release manifest is fixed: 328 entries, zero committed size mismatches, Linux `release-manifest-verify` CI passed (run 46091890661). Do not reopen solved problems unnecessarily. Preserve the successful workflow while extending it for new artifacts.

- Replace non-standard JSON `NaN`/Infinity with null; serialize with strict JSON, e.g. `allow_nan=False`, and test with a strict parser. Do not convert missing scientific values into zero.
- Ensure executable validation checks actual data, not just file existence or historical expected coverage numbers. Check complete unique scenario keys, matched protocol fingerprints, solver statuses, audits and battery balance, actual HOS break rounding and station eligibility, plot-source agreement, route geometry and DEM, directional counterfactual nesting/physical labels, net-vs-gross charging energy, and tested threshold brackets. Include regression cases for speed-policy drift and incorrect 44-minute reset. A false or incomplete mandatory check must exit nonzero. Check that old `COMPLETE` notes do not contradict current gates.
- Retain exact implementation commit, clean/dirty status, graph and DEM/weather/config hashes, solver settings, effective prepared resources, installed sets, route mask, actual initial energy, environment and run IDs. Use fingerprint-aware reuse and record compatibility with historical results. New run scripts must be included in a canonical reproducible workflow. No temporary absolute-path-only configuration provenance.
- Generate final reports and figures first, normalize canonical LF, then hash intended committed bytes. Manifest generation and read-only verification remain separate; exclude manifest itself and volatile verification outputs to avoid circularity. Verify hashes from a fresh Linux checkout without regenerating. Run existing CI plus mandatory scientific checks; explicitly report skips and ensure required graph assets are not silently absent. Keep historical evidence and negative results; clean only redundant or obsolete artifacts, document recovery path.

## P7 — Literature evidence and scientific claim control

Update the existing literature comparison matrix with the following relevant verified sources, checking bibliographic details and original findings. This is not a request to write the manuscript. Search only for materially relevant additional evidence (e.g. Moroccan freight context, verified parameters/charging data). Do not claim novelty for known individual components.

- [Alonso-Villar et al. (2025), eTransportation, 24, 100414](https://doi.org/10.1016/j.etran.2025.100414): Icelandic mountainous/adverse climate freight infrastructure study integrates energy, nonlinear charging and queueing. A particularly close comparator; differentiate via directional accessibility and controlled numerical/dispatch effects, not greater overall model complexity.
- [Montoya et al. (2017), Transportation Research Part B](https://doi.org/10.1016/j.trb.2017.02.004): nonlinear charging in EV routing is established.
- [Vidotte Plaza et al. (2026), Transportation Research Part C](https://doi.org/10.1016/j.trc.2026.105598): integrated charger location, routing and driver working hours; verify against original paper.
- [Cheng et al. (2026), Transportation Research Part C](https://doi.org/10.1016/j.trc.2026.106066): temperature-aware station siting and sizing; distinguish mission feasibility from network capacity/flow planning.
- [Ontario archetypal routing network study (2023), TRIP](https://www.sciencedirect.com/science/article/pii/S2590198223000726): geographic charging-network research using truck GPS data; our ODs are constructed rather than observed.
- [Bank et al. (2025), International Journal of Refrigeration](https://doi.org/10.1016/j.ijrefrig.2025.04.026): measured refrigerated-trailer thermal/electric model; our UA–COP formulation is an engineering approximation.
- [Moroccan HGV energy efficiency study (2024)](https://www.sciencedirect.com/science/article/abs/pii/S2213624X24001159): regional transportation context; verify the extent of any data relevance before applying it.

Organize claims into three research contributions: (1) infrastructure–operation interactions (direction, vehicle, SOC, payload), (2) physically informed mission feasibility (terrain, route flexibility, taper and refrigeration), (3) numerical reliability (energy/time grids and misleading apparent infrastructure needs). For every major result record exact supporting artifact, conditions, limitations and permitted claim. Classify supported within model, conditional, unresolved, unsupported or withdrawn. Existing work already studies numerical discretization; our contribution is the demonstration of concrete consequences, not discovery of rounding error.

## Final deliverables and stopping rule

Deliver one coherent final evidence package:

1. Corrected HOS/rounding implementation, tests, frozen-itinerary replay, matched refinement records, and updated interpretation.
2. Effective experiment protocol compatibility ledger and affected corrected results.
3. Directional access counterfactual experiment, maps and tables.
4. Bounded heavier-payload comparisons and operational feasibility envelope, with tested-point evidence.
5. Consolidated dataset figures/tables and final result figures/tables with source data/catalog.
6. Strict executable validation, scientific claim-to-evidence ledger, complete canonical manifest and successful read-only Linux CI verification.
7. A concise closure report: completed work, changed findings, unchanged findings, negative results, unresolved cases, assumptions, figure/table shortlist, run IDs and exact reproducibility commands.

Prioritize P0–P1 and reproducibility even if optional extension budget is exhausted. P2 and P3 have explicit finite budgets; do not add an unbounded experiment list. If a mandatory correctness issue persists, mark CONDITIONAL/NOT READY and identify the precise affected claim; report incomplete optional work explicitly. Do not declare COMPLETE solely from a successful unit-test run or file presence. The final evidence should be accurate even if coverage decreases or a previously reported preference reversal disappears.

**Stop once the correctness gates, bounded extensions, and final evidence checks are completed or explicitly dispositioned.** No further major experimental expansion. No manuscript writing during this campaign. We want a reliable scientific result package suitable for a focused applied transportation paper, not an indefinitely expanding software project.
