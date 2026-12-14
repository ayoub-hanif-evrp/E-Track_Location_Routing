# E-Track Location Routing — final evidence freeze, publication results and repository cleanup

**Date:** 2026-12-14  
**Repository:** https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing  
**Audited starting commit:** `cc0adaa10ac715adb61861e5ada5496efff475fa` (main; 2026-12-14 14:17 UTC)  
**Audience:** Cursor coding/research agent with access to the complete repository and execution environment.  
**Authority:** This is the final housekeeping, publication-exhibit and repository-organization task. It supersedes any earlier instructions to expand experiments. The preservation constraint in the previous prompts remains binding.

## 0. Mission and non-negotiable rules

The computational research campaign is substantially finished. Do not redesign it. Fix the remaining evidence-export and integrity defects; produce a single clear, publication-oriented result package with actual Markdown tables and high-quality PNG plots; remove avoidable clutter and obsolete files from the active checkout in a controlled, reversible manner. Stop after this task.

- Preserve Path A, the MRLS mathematical formulation and algorithm, all production physical models (traction, refrigeration, charging, battery, HOS), numerical defaults, geographical scope and original experimental panel. No new research direction. Do not change `src/`, production `configs/`, graph or physical inputs to improve a result. If a real scientific defect requires such a change, document it and ask the researcher before making it.
- **Zero new optimization solver invocations authorized by this prompt.** Existing cumulative budget was 84/119 (35 unused), not a target. Tests, data aggregation, graph restoration, analytical checks and existing-action witness replay are permitted; do not silently turn replay or smoke checks into new mission optimizations. Existing mandatory tiny oracle/regression tests are permitted; account for them separately from campaign solves. If a missing scientific artifact cannot be reconstructed without new solving, label it unavailable and request separate authorization only if material. Do not block all other work.
- Preserve `paper/` byte-for-byte, including manuscript, bibliography, PDFs, figures and crosswalk. Results are for the author to use, outside `paper/`. Do not submit, publish a release, change licensing or claim journal acceptance.
- Protect uncommitted, ignored and untracked researcher files. Work on a dedicated branch, e.g. `research/final-freeze-cleanup-2026-12-14`; never force-push, rewrite history, delete historical tags/branches or merge to `main` without researcher approval. Do not run `git clean -fdx`, `git reset --hard`, blanket `rm -rf`, history-filtering tools or aggressive Git garbage collection. Do not upload local/private files or large raw datasets without authorization.
- The researcher authorizes removal of demonstrably redundant, obsolete, unreferenced artifacts from the new active branch, **not irreversible destruction of scientific evidence**. Maintain verified recovery to exact old bytes. A filename containing `old`, `withdrawn`, `historical`, `baseline`, or a past date is not proof that a file is useless. Negative, null, LIMIT and invalidated results are scientific history; never delete them to improve the appearance of the work.
- Do not hard-code the expected numbers below as the computation. Independently derive them from canonical inputs and use them as regression expectations. Report genuine discrepancies and stop any affected claim; never adjust data to pass a test.
- Do not claim every scientific question is solved. Pavement grades, actual truck charger access, matched telemetry and matched external simulator validation remain unresolved. This is an applied computational scenario study, not a field-validated nationwide forecast or a global siting optimum.

### Abbreviations used throughout

`FE = results/final_evidence/`  
`PV = FE/experiments/publication_validation_2026_12_13/`  
`RES = PV/residual_2026_12_13/`  
`FC = PV/focused_closure_2026_12_14/`  
`CLOSE = FE/experiments/referee_2026_12_07_closeout/`  
`STEP = FE/experiments/referee_2026_12_03_stepwise/`

These are shorthand for real repository paths, not new directory names. Resolve each against the actual latest checkout.

## 1. Establish the final baseline and dependency inventory before deleting anything

The independent remote audit of `cc0adaa` found:

| Item | Observed at audited commit |
|---|---:|
| Tracked files (Git blobs, excluding Git internals) | 2,801 |
| Markdown files | 203 |
| Files below `FE/experiments/` | 1,190 |
| Markdown files below `FE/experiments/` | 137 |
| Files below `data/processed/multiroute/` | 748 |
| Files below `FE/figures/` | 193 |
| Nonempty identical-Git-blob groups across the repository | 179 |
| Repeated logical file bytes in these groups | 8,750,650 bytes (~8.75 MB) |
| Artifacts listed by the current release manifest | 2,788 |

Repeated logical bytes are not equivalent to actual Git object storage savings: Git already deduplicates identical blobs. The main objective is a smaller, clearer active checkout, not a misleading claimed reduction in `.git` size. Large scientific CSVs, graph files and geometry are not automatically clutter.

### 1.1 Baseline and recoverability

1. Inspect current `git status --short`, branch, HEAD, remote and latest changes. If HEAD advanced, compare against the audited SHA and re-evaluate affected tasks. Protect local changes; use a clean separate worktree if necessary. Record the actual baseline full SHA.
2. Read `README.md`, `REPOSITORY_CLEANUP_REPORT.md`, `archive/README.md`, `.gitignore`, `.gitattributes`, both CI workflows, `FE/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`, `FE/FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FE/FINAL_REFEREE_RESOLUTION_MATRIX.csv`, `FE/FINAL_RESEARCH_EVIDENCE_INDEX.md`, the release manifest, FC handover/gates and prior researcher handovers. Read the actual source functions mentioned below.
3. Verify the existing pinned graph and release manifest read-only; record baseline test/CI state and expected test collection/skips. Do not conflate passing baseline CI with physical validation.
4. Create a durable local reference to the exact pre-cleanup commit (e.g. `archive/pre-final-cleanup-2026-12-14` tag if unused) and a verified backup outside the working tree. A `git bundle` including the baseline ref and its history is suitable for tracked data. Verify with `git bundle verify` and restore a sample of tracked files to a temporary worktree/directory, comparing SHA-256. Keep the backup locally; record its location/hash and baseline SHA. Confirm the starting commit is retrievable from the remote or another durable researcher-controlled store. An existing accessible immutable commit is useful, but do not rely on an unreferenced commit alone. Do not publish a release or push new archival refs without approval.
5. Inventory ignored/untracked files separately; Git cannot recover these. Never delete untracked raw measurements, weather/DEM caches, local notes, external source PDFs, licenses, environment secrets, or unique results merely because they are ignored. Cache cleanup is optional and limited to identified disposable generated items. Do not include sensitive paths/values in the public report.
6. Before deletion, generate an exact per-file cleanup inventory in temporary scratch: relative path, category, size, SHA-256 (committed bytes for tracked files), identical group/canonical candidate, registry role/status, incoming references, runtime dependency, manuscript dependency, proposed disposition, archive SHA/path, reason, verification outcome. Use path and content hashes, not filenames alone.

### 1.2 Build the dependency closure (mandatory)

Search *locally* with `git ls-files`, `git grep`, `rg` (including ignored paths only when needed and safe), and programmatic parsers. Scan `.py`, `.yaml/.yml`, `.json`, `.csv`, `.md`, `.tex`, `.bib`, config files and workflow files for exact relative paths, basenames, path fragments, dynamically constructed paths, folder globs, and embedded trace paths. Check import graphs, scripts' default inputs, tests and fixtures, graph pin members, table/figure catalogs, manifest/registry entries, all claim ledgers, README links and paper crosswalk. Account for directory-level registry references and relative paths embedded inside tables. A grep with no hits is not alone sufficient evidence of non-use.

Distinguish current required dependencies from historical references: historical references may point to verified archive locations rather than files in the active branch, but current validators, report generators, tests and replay runners must retain access without silently skipping. Preserve a historical original file's bytes if its hash or trace path is part of evidence. Do not rewrite old records in place to pretend paths were always different. Use a documented alias/migration map where needed.

Specific dependency trap verified remotely: `scripts/final_evidence/smoke_reproduce.py` reads `STEP/step8/STEP8_SERVED_KEY_CERTIFICATION.csv`, loads the referenced historical trace and imports the old Step-8 runner's action loader. Thus the historical Step-8 certificate and its trace dependencies must **not** be blindly deleted, despite B3 being the stronger current certificate. `validate_final_evidence.py` also checks files in STEP and CLOSE. The full CI graph pin, fixtures and manifest are mandatory. Read each before classifying files.

## 2. Final evidence-integrity housekeeping (fix before publication packaging)

These are concrete defects identified by the independent audit of `cc0adaa`, not authorization to change physical models or re-solve the campaign. Verify each against actual HEAD; if already corrected, demonstrate that with tests instead of redoing it.

### 2.1 Fail-closed admission predicates

File: `scripts/final_evidence/fc_admission.py`, tests: `tests/unit/test_fc_admission.py` and `tests/unit/test_pv_residual_verification.py`.

- `admit_positive_witness` currently checks `n_actions` only when present. Reject missing/null/NaN, zero, negative, nonintegral, malformed, Boolean-as-count or contradictory action counts for a positive mission. A verified witness must have an actual nonempty action sequence or a validated trace reference and positive count. Explicitly validate authorization, continuous replay, discrete replay, HOS and authoritative admission flags. Do not require charging for legitimately no-charge missions. A separate unlock predicate must require the intended new site actually used. If legacy B3 input lacks action count, derive it from verified stored actions with provenance or classify that record unresolved; never default success.
- `admit_negative_certificate` currently accepts any nonempty termination string and treats a missing `hit_limit` as false. Require explicit valid negative status, allowed frontier-exhaustion/exclusion semantics grounded in actual solver control flow, explicit no-limit evidence, finite nonnegative integer expansion count, required identity hashes with correct format, and required provenance. Reject LIMIT, unknown, malformed, contradictory or absent fields. If a termination label was derived from status by the operational wrapper (as for these negatives), document that derivation and the audited control-flow reason; do not misdescribe it as an independently emitted solver termination field.
- Keep scope restricted to the actual finite search model. Do not modify MRLS to prove a stronger theorem.
- Fix any remaining fail-open paths or mismatched identity acceptance in `run_fc_unlock_common_protocol.py`: missing mandatory identity must not be considered compatible merely because both fields are absent; do not promote a residual-era mismatch to a strict unlock without an actual compatible negative certificate. Actual seven records have matching physical SHA values, so no blanket new solve is needed.
- Test the real predicates/functions, not hand-written Boolean replicas. Include missing/NaN action count, invalid termination, LIMIT mislabeled INFEASIBLE, absent no-limit flag, malformed hash, conflicting identity, altered terrain/weather/speed treatment, failed station authorization/HOS, missing actions, missing delta-site charge, and positive/negative overlap. Verify current admitted evidence still passes. If a new stricter check cannot be met, keep data and downgrade only the affected claim with reason.

### 2.2 Effective evaluated-infrastructure identity

Inspect `run_fc_unlock_common_protocol.py`, `run_pv_residual_g1_repair.py`, `protocol_prepare.py`, `resolved_input_provenance.py`, `witness_certify_declared_infra.py`, and actual prepared/clone/evaluated instance APIs. Prior residual identity stored empty effective powers/rest-node lists; FC crosswalk records station catalog counts but that is not necessarily the actual active set. Export a separate, versioned evaluated-treatment sidecar showing installed IDs, actual permitted/active stations, effective station powers, rest-eligible nodes, physical identity, q/time/deadline/SOC policy, taper/derating and attempt budget. Read true instance data, not guessed attribute names or empty defaults. Explicit empty set is valid only when demonstrated. Record source/derivation and distinguish historical missing data from current reconstruction. Do not overwrite historical hashes or claim retrospective observation of missing fields. Verify the seven current fresh/replayed cases use the same non-infrastructure context as the recorded negatives; compare exact installed treatment. If only current reconstruction exists, state that honestly. Preserve existing strict claims where supported; qualify any residual gaps.

### 2.3 Thermal energy export and one-minute results

File: `scripts/final_evidence/run_fc_necessary_remainder.py`. In the ts=1 export, `E_refrig_kwh_trace = ev.get("E_refrig_kwh_trace") or ev.get("pad_refrig_kwh")` can mislabel pad-only energy (zero) as total mission TRU consumption. The current hot on rows therefore show zero, which is not evidence of zero TRU demand.

- Trace the actual energy field semantics through the evaluation and continuous replay code. Preserve raw original records in the pinned history; write a versioned corrected export or explicit semantic sidecar. Reconstruct total from authentic stored action-level trace/components only if available with verified identity. Sum driving, charging, waiting/padding refrigeration components once, with consistent tractor/trailer electrical boundary, avoiding double counts. Distinguish thermal W from electrical kWh. If actions/energy totals were not persisted, mark total `NA`/null and reason `NOT_PERSISTED` or `UNAVAILABLE`; do not substitute zero, infer from SOC differences, fabricate traces, or run new optimization. Off can be zero if explicitly established by model configuration. Export padding energy separately. Use `is None`/presence checks, not truthiness on numerical zero.
- Preserve the four actual one-minute solves, their status, charging minutes, drive/wait duration, SOC, objective and recorded statistics. Baseline comparison: eActros CA 50% hot off/on 58/60 min; Volvo CA 80% 46/48 min, at both ts=2 and ts=1. Both remain served; respiration=0, no derating. Report small +2 min changes persist in these two cases; do not generalize to all weather/cargo or prove grid convergence.
- Normalize R-T43b treatment labels and duplicates/superseded cells without altering source data. Distinguish cool R-T17, hot off/on, respiration 234.8415 W thermal, combined adverse including 0.85 power derate. Report compatible pairs separately from inventories; missing metrics are NA. No temperature/ATP claim.

### 2.4 HOS counterfactual and reproducibility

Use `FC/g2_design_mechanism/HOS_OFF_SENTINEL.csv`, `HOS_OFF_SENTINEL_ESCALATION.csv`, `FC/RUN_BUDGET_ACCOUNTING.csv` and actual runner. The standard attempt was LIMIT (300 s / 1e6 expansions); recorded escalation was OPTIMAL (600 s / 5e6, 442,778 expansions), same eActros Casablanca–Marrakech, 50% SOC, I1, HOS-off search. Full-model replay flags fail. These are not two independent missions.

- Recover exact invocation/command, code diff, runtime options, action sequence and first replay violation if actually saved in logs/artifacts. The committed `run_fc_necessary_remainder.py` at audit lacked explicit escalation implementation. Provide a reproducible, explicit diagnostic command or runner option for the recorded settings, with identity, budgets, output schema and a no-overwrite guard. Label it **documented but not re-executed in this housekeeping task**. If the exact historical command/actions are unavailable, say so; distinguish reconstruction recipe from historical evidence. Do not invent them or launch another solve.
- Preserve initial LIMIT and escalation in the ledger. Never attribute failure exclusively to HOS unless the first violation is independently demonstrated. Correct claim: relaxed-search itinerary failed full-model operational certification; mission-level infeasibility is not shown (full-model alternative exists). An itinerary counterexample is not an estimated false-feasible rate.

### 2.5 Synchronize authority and final reporting

Consolidate the FC handover, `FINAL_GATE_STATUS.csv`, known limitations, thermal reports, objection matrix, successor ledger, reproduction commands and older top-level indexes. Update stale statements such as no ts=1 experiments, HOS-off not executed, R4-only negative evidence or CI receipts from older commits; preserve dated originals as historical or archive them safely. Keep 97/39 as separate evidence strata; only seven infrastructure pairs have fresh common-protocol replay, not all 97 positives. Do not claim a fully identified common-protocol `U=0` universe merely by combining mixed-era keys. Verify the 84 cumulative invocations and 35 unused ceiling from actual ledger; no new campaign solves. Correct the malformed branch string in handover and use actual branch/commit state (do not assume who authorized prior merges). All 16 hypothetical reviewer objections must have current dispositions, source paths and limitations. Do not assert full-text literature was reviewed where it was not.

## 3. Produce one clear final result package for the researcher

Proposed user-facing path: `FE/publication/` (if an equivalent author-facing package already exists, consolidate into that instead of creating a second competing one). Underlying experiment evidence stays at its canonical location. Make `FE/publication/FINAL_RESULTS.md` the **single primary human-readable results document**, linked near the top of root README and final evidence index. Do not create dozens of separate Markdown result notes. Use actual Markdown pipe tables, readable prose, relative PNG links and concise figure captions. Do not give only CSV files, paths, JSON summaries or screenshots of tables. Keep canonical machine-readable source data in its original location, and generated table/plot source data only when needed for reproducibility; reference rather than duplicate full raw tables.

Recommended structure:

```text
results/final_evidence/publication/
  FINAL_RESULTS.md          # primary report: all concise tables + embedded PNG figures
  FINAL_HANDOVER.md         # freeze, reproducibility, limitations and exact authority
  figures/                 # publication PNGs; optional vector PDF companions
  TABLE_FIGURE_SOURCES.csv  # table/figure ID, exact canonical sources, filters, hashes, code
  CLEANUP_LEDGER.csv        # per-file final disposition/recovery mapping
```

One short separate `CLEANUP_SUMMARY.md` only if the handover cannot cover it. Existing registry/claim ledger and manifests remain central machine-readable authority; link to them rather than multiply them. If new outputs copy exact existing PNGs unnecessarily, move/reuse the canonical PNGs or use relative links, provided the report renders in GitHub and all paths are stable. Use a single deterministic generation script such as `scripts/final_evidence/build_final_publication_results.py`. It must perform **no solver runs**. Produce author-ready outputs outside `paper/`.

### 3.1 Mandatory Markdown tables (derive all values; include units, n and evidence scope)

| ID | Table contents | Source / expected checks |
|---|---|---|
| T01 | Study scope and design: graph sizes, constructed ODs, vehicles, SOC policy, payload, reserve, weather, q/time, infrastructure ladder | Dataset audit + R-T37; 14 headline directed ODs, 224 rows, 136 keys, 5.3 t, 10% reserve, q=2 kWh, ts=2 min, cool, stored terrain; stressed policy is mixed (50% on only three ODs) |
| T02 | Vehicle parameter packs: installed/usable battery, mass, charge/traction power, dispatchable energy, assumptions and provenance | Actual vehicle YAML/configs; eActros usable 600, Volvo usable 475; parameter-pack comparison, not brand ranking |
| T03 | Main scenario and unique-key coverage across I0–I3 | R-T37: rows 36/40/44/46 of 56; distinct keys 20/24/26/27 of 34; aggregate 166/224 and 97/136; distinct gain +20.6 pp, row gain +17.9 pp |
| T04 | Vehicle × SOC policy × infrastructure coverage | R-T37: eActros 80% 11/12/13/14; stressed 9/11/12/13; Volvo 80% 9/10/11/11; stressed 7/7/8/8; all denominators 14 |
| T05 | Directed OD common-80% matched feasibility for both packs and I-levels; dispatch comparisons on actual 50/80 matched cases | R-T37 and PV paired tables; no pooled pseudo-independent SOC main effect |
| T06 | Seven strict infrastructure unlocks: predecessor/successor, vehicle, OD, SOC, delta site, proof/replay status, min SOC | FC/g2_unlocks/STRICT_INFRA_UNLOCKS.csv + identity checks; four Benguerir CA, two Larache RT, one Benguerir AC |
| T07 | Certification and solver evidence | B3 97/97 witnesses; residual G1 39/39 negatives; 0 fresh primary optimum proofs; B2 38/38; HOS benchmark strata; distinguish LIMIT, observed status and proof |
| T08 | Reserve-margin distribution, near-boundary cases, payload/reserve/charging sensitivities | R-T44, B3 and R-T28c; deduplicate; expected unique SOC margin counts 10 below 2 pp, 11 from 2 to below 5 pp, 76 at least 5 pp if current compatible records confirm |
| T09 | Terrain matched reoptimization vs fixed-itinerary replay | C4 and STEP6; 3 both MA30/MA90, 2 MA90 only, 15 neither out of targeted 20; stored profile missing for 4, 16 fully matched, 3 verified intersection; 8/18 pass, 10/18 fail fixed replay cells, not independent population |
| T10 | Refrigeration and adverse treatments: cool/hot off/on/resp, charge minutes, actual TRU kWh when available, SOC, status, total elapsed duration/objective where available | R-T17, R-T43b, FC ts1; no binary flips in controlled cases; separate derating; NA not zero |
| T11 | Finer time-grid comparisons and simplified-model diagnostics | Four ts1 solves; two +2-min effects; HOS LIMIT then escalation and failed full replay; fixed/flexible and taper oracle reuse with appropriate scope |
| T12 | Independent analytical energy checks, units, input assumptions, evidence boundary | FC/g5_energy: matched flat eActros 1.167617, Volvo 1.173973 kWh/km, exact numerical agreement under matched equations; separate analytical grade scenarios, not field accuracy |
| T13 | Claim/readiness and remaining limitations | Updated central registry/ledger and 16-referee matrix; clearly separate supported, conditional, withdrawn and unresolved |

Use concise tables in the main report, with links to the full canonical tables for large case-level datasets. No need to dump all 224 rows as an unreadably long Markdown table; a full 14-OD matched matrix is useful. Include precise source path and filters below each table. A number derived from different evidence eras must be labeled accordingly. Do not hard-code regression values or silently discard unresolved cases. Use appropriate precision (counts exact, percentages usually one decimal, SOC margins in percentage points, energy 2–3 significant decimals when useful). Include definitions of policy row vs distinct key; never call designed fractions real-world probabilities.

### 3.2 Mandatory PNG figures

Use programmatic plotting from validated source data (matplotlib or existing plotters). Reuse current valid existing PNGs if they exactly meet the requested content and evidence scope. Do not reuse stale figures merely because they look attractive. Provide around 8–10 clear plots, not dozens of minor variants. The following plot set is the target; combine related panels only when genuinely improves communication:

| Figure | Plot | Required scientific presentation |
|---|---|---|
| F01 | Study-area / directional OD and candidate-site map | Reuse validated geography; distinguish hypothetical sites and directional access; not actual installed chargers |
| F02 | I0–I3 coverage (two denominators) | Counts and % for 56 policy rows vs 34 distinct keys; show +17.9/+20.6 pp, no probability claim |
| F03 | Vehicle × dispatch-policy coverage | Four labeled series or grouped bars, 14 ODs per group; mixed stressed definition |
| F04 | Directional common-SOC feasibility heatmap | Four I-levels per vehicle, 14 directed ODs; consistent categorical legend including unresolved if applicable |
| F05 | Seven strict charger unlocks | Stepwise increments 4/2/1, optionally individual mission matrix; no global site ranking |
| F06 | SOC reserve margins / near-boundary distribution | Deduplicated witnesses, reserve threshold and units, explicit sample |
| F07 | Terrain sensitivity | Separate matched reoptimization and fixed replay panels/plots; show missing profiles; do not imply physical pavement truth |
| F08 | Thermal charging duration and grid sensitivity | Hot off/on at ts2 and ts1 for both packs; show 58→60, 46→48; combined adverse separate if plotted; NA metrics omitted/labeled |
| F09 | Analytical energy verification | Matched flat comparison and synthetic grade energy as separate subpanels or figures; distinguish regenerative net recovery; no measured error claim |
| F10 (optional) | Payload envelope or operational mechanism | R-T28c authoritative envelope, or HOS relaxed vs full plan only if actual trace available; no stale cost optimum claim |

Output PNGs with descriptive stable filenames, at least 300 dpi at intended publication dimensions (typically 1800–2400 px width for full figures), legible text/units, accessible colors plus symbols or hatching where needed, no clipped legends, no unnecessary 3D effects, no fabricated error bars. Use readable vector PDF companion only where beneficial; PNG is mandatory. Captions state case universe, assumptions and source. Keep plot source arrays and a table/figure source mapping. Visually inspect generated PNGs, verify every Markdown image link works from `FINAL_RESULTS.md`, and check plotted values against source data. No blank, stale, duplicate or superseded figures in the publication view. Do not plot all data indiscriminately; combine into clear scientific exhibits.

## 4. Repository cleanup — specific audited candidates and deletion policy

The independent repository search verified the following paths and blob identities. This is a **candidate list**, not proof of zero dependencies. Execute cleanup where safe after Section 1. The researcher wants actual removal of obsolete clutter from the active checkout, not just another cleanup report. Prefer recoverable `git rm` of proved-dead artifacts after backup; if referenced, retain or migrate only the active consumer with tested provenance. Do not move every old file to an equally large tracked `archive/` and call that a reduction. Keep a compact archive index pointing to the immutable preserved baseline with exact restoration instructions. If an artifact has unique scientific content or any ambiguous dependency, keep it in place and explain why. No arbitrary deletion quota.

### 4.1 First targets: outdated human-facing documents

| Actual path or group | Recommended action after dependency audit |
|---|---|
| Root `REPOSITORY_CLEANUP_REPORT.md` (2026-11-25 report) | Archive original; replace its current-navigation role with final handover/cleanup ledger. Remove old standalone root report if no live dependency. |
| `README.md` (38,005 bytes at audit) | Retain; shorten/synchronize. Make current publication report, setup, reproducibility, evidence index and limitations easy to find. Remove stale results/navigation from current narrative, preserve historical text in baseline. |
| `prompts/2026-11-28_final_scientific_evidence_closure.md`, `2026-11-28_referee_major_revision_scientific_validation.md`, `2026-11-29_referee_final_corrective_campaign.md`, `2026-12-03_referee_method_and_results_stepwise_revision.md`, `2026-12-07_final_referee_closeout_stepwise.md` | Old agent-task prompts; archive as process history and remove from active prompts folder if not live dependencies. Do not lose historical predeclarations embedded in them. Keep the latest focused-closure spec and this final spec; archive older 2026-12-13 prompt once its preservation constraints are incorporated and reference resolved. |
| `FE/validation/FINAL_NUMERICAL_VALIDATION_REPORT.md`, `FINAL_SCIENTIFIC_RESULTS_REPORT.md`, `SCIENTIFIC_CLOSURE_STATUS.md` | Registry explicitly marks this legacy group superseded. Archive older narratives; remove standalone active copies when no required reader. Do not destroy original claim ledgers. |
| `FE/validation/INTERIM_SCIENTIFIC_FINDINGS.md`, `JOURNAL_VALIDATION_STATUS.md`, `AUDIT_CORRECTIONS_STATUS.md` | Process/interim narrative candidates; compare unique content against current authority and archive if superseded and no dependency. |
| `PV/FINAL_RESEARCHER_HANDOVER.md`, `RES/RESIDUAL_EVIDENCE_REPORT.md`, `FC/FINAL_HANDOVER.md` | Consolidate current-facing handover; preserve original dated campaign evidence and recovery. Earlier handovers may contain unique run receipts or limitations; archive only after capture. |
| `PV/g4_thermal/THERMAL_VALIDATION_REPORT.md`, `RES/g4_thermal/THERMAL_VALIDATION_REPORT.md`, `FC/g4_thermal/THERMAL_VALIDATION_REPORT.md`, `FC/g4_thermal/THERMAL_GRID_SENSITIVITY_REPORT.md` | One synchronized results narrative in publication package; mark/retire redundant reports only after preserving unique treatment notes. |
| Repeated `MATHEMATICAL_METHOD_NOTE.md`, `DOMINANCE_PROOF_SCOPE.md`, `KNOWN_LIMITATIONS.md`, `REPRODUCTION_COMMANDS.md` in PV/RES/FC | Consolidate newest supported content; preserve formal scope/unique commands and historic versions. Keep actual proof note if needed rather than duplicating it in each campaign. |
| `STEP/checkpoints/step01_checkpoint.md` through `step10_checkpoint.md`; `CLOSE/checkpoints/phase_a_checkpoint.md` through `phase_f_checkpoint.md` | Archive older progress snapshots if not required; retain predeclaration/budget/withdrawal evidence or archive pointer. Some are explicitly manifest-excluded process trackers; that does not automatically make them disposable. |
| `FE/figures/dataset/D-Figure*_description.md`, `FE/figures/results/R-Figure*_description.md` (18 descriptions found across the two directories) | Consolidate current captions/source information into one figure catalog and publication report. Archive exact prior descriptions before removing redundant standalone notes; keep any required catalog dependency. |
| `archive/historical_reports/PAPER_SCIENTIFIC_RESULTS_CAMPAIGN.md`, `archive/historical_scripts/` | Already classified historical; may be kept as compact archive or moved out of active checkout only after recovery and dependency checks. Do not delete old scripts needed by current rebuilds. |

Preserve source predeclarations, protocol freezes, data dictionaries, mathematical notes, specific failure explanations and withdrawal records when they contain unique information. Archive not merely because of age. Do not create a new report for every retired report.

### 4.2 Registry-confirmed historical or superseded numerical candidates

These statuses were checked directly in `FE/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`. Do not use them as current primary results; archive/remove from active view **only if no live dependency or if current consumers are safely migrated and tested**. Keep exact old bytes retrievable.

| Candidate path (relative to FE) | Current replacement / treatment |
|---|---|
| `tables/results/R-T02_infrastructure_coverage.csv` | Historical ts5; current R-T37 panel, separate older design |
| `tables/results/R-T02_volvo_settat_vs_benguerir_summary.csv` | Historical ts5; current R-T02b matched Step8 treatment, not interchangeable |
| `tables/results/R-T34_reserve_sensitivity.csv` | Superseded by corrected reserve sensitivity; preserve correction history |
| `tables/results/R-T35_hot_thermal_family.csv` | Partially superseded by R-T43b; preserve original source rows and mapping, do not assume whole file redundant |
| `tables/results/R-T38_combined_adverse.csv` | Superseded respiration cells by merged R-T43b; retain any unique treatment |
| `experiments/referee_2026_11_29/matched_corrected_224_panel.csv` | Withdrawn wrong-registry v1; canonical R-T37, preserve invalid original and reason |
| `experiments/closure_2026_11_28/direction_blind_missions.csv` | Withdrawn invalid; repaired family still conditional; do not revive national direction-blind claim |
| `experiments/closure_2026_11_28/refrigeration_controlled_ts2.csv` | Withdrawn invalid treatment; preserve withdrawal record |
| `experiments/referee_2026_11_29/withdrawn/joint_adverse_uncertainty_WITHDRAWN_invalid_treatment.csv` | Withdrawn invalid; preserve original and explanation |
| `experiments/referee_2026_12_03_stepwise/step2/PREFIX_DEFECT_REPRODUCTION.json` | Superseded by post-fix verification but valuable defect evidence; retain if tests depend on it |
| `experiments/referee_2026_11_29/AUTHORITATIVE_SOURCE_REGISTRY.json` | Superseded by top-level registry; original provenance required |
| `results/paper_campaign/` and `results/validation/path_a/` (repository-relative) | Registry marks historical; candidate for archival of *individual* unused files only, not wholesale deletion. Some records support current figures, scripts, data and paper references. |
| `results/validation/baseline_453d391/` and earlier `p1`–`p7` folders | Historical baseline/ablation evidence; inspect actual dependencies and retain unique support. Remove redundant aliases only when safe. |

**Explicit protection:** do not delete `STEP/step8/STEP8_SERVED_KEY_CERTIFICATION.csv`, `STEP8_CERTIFY_SUMMARY.json`, `STEP8_NESTING_REGRESSIONS.csv`, or `STEP8_CLAIM_CORRECTIONS.csv` simply because some are historical/withdrawn. These may be validator/smoke/claim-history inputs. Never replace differing numerical treatments with an identical-looking file just to reduce file count.

### 4.3 Verified identical-blob groups: prioritize exact duplicates

The following pairs/groups had the same Git blob hash at the audited SHA (nonempty). Recheck SHA-256 from actual current bytes and inspect dependencies. Exact identical content is necessary for this deduplication path, not sufficient for deleting a referenced alias. Keep the canonical source per registry and preserve an alias mapping (original path → canonical path, source commit, original hash, restoration). If the old path is needed by historical evidence, retain it unless resolution is tested. Prefer no new generalized filesystem abstraction; simple manifest/alias crosswalk or explicit path update in a derived report is enough.

| Duplicate group (paths relative to FE unless indicated) | Bytes per copy at audit | Candidate canonical / decision |
|---|---:|---|
| `experiments/referee_2026_11_29/hgv_executed_edge_audit.csv` and `tables/dataset/D-T_hgv_executed_edge_audit.csv` | 4,246,867 | Keep canonical dataset table, verify all original experiment dependencies before dropping alias |
| `experiments/primary_i0_i3_panel/primary_i0_i3_missions.csv` and `tables/results/R-T03_mission_level_operational_results.csv` | 974,649 | Historical table alias; current headline is R-T37. Keep one exact source if no dependency |
| `results/paper_campaign/enum/q2_critical_missions.csv`, `results/paper_campaign/q2_critical_missions.csv`, `results/validation/baseline_453d391/q2_critical_missions.csv` | 308,617 | Historical identical triple; preserve one canonical archival copy and original paths recoverably if unused |
| `results/paper_campaign/placement_flexibility_ablation_missions.csv` and `results/validation/p1_nesting/full_b2_2e6/placement_flexibility_ablation_missions.csv` | 293,600 | Historical evidence; choose by dependency, not filename |
| `experiments/volvo_settat_vs_benguerir/volvo_settat_vs_benguerir_missions.csv` and `tables/results/R-T02_volvo_settat_vs_benguerir_missions.csv` | 213,263 | Preserve historical treatment; remove one alias if safe |
| `experiments/referee_2026_11_29/matched_corrected_224_authoritative.csv` and `tables/results/R-T37_matched_corrected_224_panel.csv` | 205,703 | **R-T37 protected canonical**; old alias candidate only |
| `STEP/step9/STEP9_OPERATING_MARGINS.csv` and `tables/results/R-T44_operating_margins.csv` | 141,774 | **R-T44 protected canonical**; old alias candidate only |
| `STEP/step8/STEP8_VOLVO_SETTAT_BENGUERIR_MATCHED.csv` and `tables/results/R-T02b_volvo_settat_vs_benguerir_matched_step8.csv` | 116,108 | Matched table; choose based on registry and validators |
| `experiments/scenario_inventory_primary.csv`, `manifests/scenario_inventory_primary.csv`, `tables/results/R-T01_experimental_design.csv` | 29,294 | Three copies; keep required frozen design source and necessary paths |
| `PV/g2_design_mechanism/SCENARIO_TO_KEY.csv` and `PV/tables/SCENARIO_TO_KEY.csv` | 47,651 | Canonical g2 source; second publication copy candidate |
| `STEP/step8/STEP8_MERGED_THERMAL_ADVERSE.csv` and `tables/results/R-T43b_merged_thermal_adverse_step8.csv` | 26,973 | **R-T43b protected**; old alias candidate only |
| `STEP/step6/STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv`, `PV/g3_terrain_speed/TERRAIN_FIXED_ITINERARY_MATRIX.csv`, `RES/g3_terrain_speed/TERRAIN_FIXED_ITINERARY_MATRIX.csv`, `FC/g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv` | 7,631 | Preserve underlying actual replay and current evidence; no need for four human-facing copies; retire aliases only if tested |
| `CLOSE/phase_c/c4/C4_MA30_VS_MA90_MATCHED.csv`, `PV/g3_terrain_speed/C4_MA30_VS_MA90_MATCHED.csv`, `PV/g3_terrain_speed/TERRAIN_MATCHED_REOPT.csv`, `RES/g3_terrain_speed/TERRAIN_MATCHED_REOPT.csv`, `FC/g3_terrain/TERRAIN_MATCHED_REOPT.csv`, `CLOSE/phase_e/e2/tables/E2_R7_ma30_ma90_matched.csv` | 8,425 | Six identical copies. Retain actual C4 source + live consumer paths. Distinguish from stored/MA30/MA90 three-profile table. |
| `figures/results/R-Figure10b_corrected_hos_segment_screen.png` and `figures/results/R-Figure10b_time_discretization_hos_accumulation.png` (also same corresponding PDFs) | 122,183 PNG; 21,167 PDF | Retain current correct caption/catalog and required path; remove duplicate figure only if confirmed identical/current |
| `figures/results/R-Figure13b_direction_blind_access_map.png` and `figures/supplementary/S-Figure_direction_blind_access_ab.png` (PNG and PDF identical at audit) | 91,814 PNG; 746,053 PDF | Conditional/withdrawn family: no headline inference; retain valid evidence and one relevant view if required. The large SVGs had equal sizes, not verified identical by this blob group — hash separately. |
| `paper/figures/fig1_coverage_vs_budget_{eactros_600,volvo_475}.png` vs corresponding `results/paper_campaign/figures/` files | 44,188 / 38,239 | **Do not touch paper/**. Historical results alias candidate only if no active dependency; do not repurpose stale paper figures as current. |

Many identical JSON trace groups exist across I0/I1/I2/I3 (e.g. `referee_2026_11_29/traces/p3_eactros_600_tangier_casa_s80_I{0,1,2,3}_71bd773d0a36.json`). **Do not delete these automatically.** Separate infrastructure declarations may legitimately reference identical action bytes. B3 and FC certificates reference concrete trace paths; trace identity, station authorization and scenario semantics matter. Leave trace files intact in this final cleanup unless a fully tested existing reference migration preserves every certificate, exact byte hash and historical path. File-count savings do not justify breaking witness provenance.

### 4.4 Local disposable items and unused scripts

Find actual local cache/build clutter; the remote tree cannot prove these files exist locally. Examples already covered by `.gitignore`: `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `htmlcov/`, generated `*.pyc`, known `*.tmp`/scratch logs, disposable `_enum_cache_*.pkl` and `_enum_progress_*.json` only if no needed historical checkpoint, `_tmp_cfgs/` only if reproducible and not evidence. Clean selected paths after dry run and backup if necessary. Keep active virtual environments, dependencies and large raw caches unless researcher explicitly requests removal; rebuilding them is not free. Do not delete user notes or `.env`.

Inventory genuinely orphaned legacy plotting/report runners (particularly old Stage/Task scripts), not core source/configs. Remove from active branch only when no current imports, CLI entry points, dynamic calls, reproduction workflow or tests require them and exact original recoverability is verified. Do not refactor production architecture for aesthetics. `archive/README.md` can become one compact historical recovery index.

## 5. Protected evidence and integrity tests

Keep at least the following in active checkout (including dependency closure), unless a separate researcher-approved migration proves every consumer still works:

- `src/`, production `configs/`, `tests/` and fixtures, `pyproject.toml`, lockfile, `.github/workflows/`, graph pin and restore scripts, graph members, raw/processed inputs and source manifests required by the study. All `paper/` unchanged. Do not delete `.gitkeep` indiscriminately.
- `FE/tables/results/R-T37_matched_corrected_224_panel.csv`, R-T44 operating margins, R-T28c authoritative payload envelope, R-T43b merged thermal, R-T17 cool comparison, active table/figure catalogs and any canonical source in current claims.
- `CLOSE/phase_b/certification/` (B3 witnesses), `CLOSE/phase_b/oracle/` (B2), `CLOSE/phase_c/c1/` and `/c4/`, D1/D2/D3 and F4 scope/closeout, R4 historical incomplete-identity audit, STEP HOS/oracle/terrain/validation records and original action traces. The 15,042,738-byte C1 first-failure segments and 22,370,018-byte HGV edge audit are large evidence, **not junk**. Graph elevation JSONs are data inputs, not redundant notes.
- `RES/g1_identity_negative/NEGATIVE_CERTIFICATION.csv` and associated traces, runtime statistics, run identities, budgets; original PV negative campaign remains recoverable. FC strict unlock certificates/details/crosswalk, thermal raw ts1 and grid sensitivity, HOS initial and escalation records, independent analytical inputs/results, reviewer matrix, claim ledger, source provenance, predeclared treatments and budget.
- All scientific correction/withdrawal dispositions and negative/null/ambiguous cases. Retain original dated source bytes in the archive even when not active.

### 5.1 Apply cleanup in reversible small batches

Before any `git rm`, verify baseline backup and approved per-path disposition; use an explicit list, never broad globs against `results/`, `data/`, `paper/`, `scripts/` or `tests/`. First consolidate documentation; then exact duplicate aliases; then unused legacy files. Maintain `CLEANUP_LEDGER.csv` for every actual removal or move: old path, status (`REMOVED_REDUNDANT`, `ARCHIVED_SUPERSEDED`, `MOVED`, `KEEP_REQUIRED`, `KEEP_UNCERTAIN`, `LOCAL_CACHE_REMOVED`), size, original SHA-256, canonical/restore path, baseline SHA, reason, dependency-check result. Preserve hashes and counts before/after. All unique scientific records removed from active checkout must have tested restoration of exact bytes from the pinned archival reference. Historical path references may use explicit commit-pinned links or archive crosswalk, not dangling links. The original report's hashes must remain historically verifiable; regenerate only *new* manifest/registry at new commit.

Update current registry, claim/evidence paths, source mapping, catalogs, README, reproduction docs and scripts referencing any moved files. Avoid editing archived provenance to rewrite history. No weakening validators, no reducing test collection, no deleting tests that catch a failure, no adding skip exemptions to accommodate cleanup, no broad manifest exclusions. If a candidate deletion breaks any check, restore it or correctly migrate its dependency with tests. If old scripts remain as runnable historical repro, keep their inputs or document exact archival checkout command. A clean active branch must not depend on accidental local untracked files.

### 5.2 Final validation and freeze

Run actual focused admission tests and existing mandatory workflows. From clean checkout with graph restored and locked deps, follow `.github/workflows/full-reproducibility.yml`: graph member check, offline and integration tests with existing skip policy, adversarial validators, `validate_final_evidence.py`, `smoke_reproduce.py`, read-only `verify_release_manifest.py` (including `--git` when appropriate). No extra mission optimization. Compare test collection/failures/skips with baseline; if a workflow genuinely launches an existing mandatory test oracle, distinguish it from new campaign solves. Fix only packaging/integrity issues within scope; do not rerun science indiscriminately.

Check each table/figure source path, hash, caption, count and unit; every current Markdown link and referenced file resolves. Check protected file byte hashes, `git diff` of `src/`, production configs and `paper/` is empty, scientific source CSVs unchanged except documented versioned corrections/aliases. Confirm table counts, seven actual strict pairs, separate evidence strata, both one-minute deltas and HOS limitation, actual remaining budget. Test archive recovery for every removed tracked scientific artifact programmatically (batch read from pinned Git commit, compare hash) and sample full restore from backup. Report before/after file and Markdown counts, bytes removed from active checkout (not Git disk savings), number of files kept due to dependencies, and new publication outputs.

Commit scientific-housekeeping and cleanup changes separately when practical, then generate release manifest from committed content using existing generator, verify read-only and commit manifest. The manifest currently covers almost all tracked artifacts; removing a file without refreshing references/manifest is invalid. Do not regenerate manifest as a way to hide unapproved deletions. Keep archived baseline manifest accessible. Avoid endless self-referential CI-receipt/manifest commits; use stable CI URLs or external receipts and exact tested SHA. Run full CI and lightweight CI on the **exact final branch tip**; no claim of success until reported. At audit, latest lightweight main passed; full CI on `cc0adaa` was still running. Verify updated state. If CI pending or blocked, report honestly; no assertion of completed freeze until gate passes.

## 6. Anticipated reviewer objections and final claim boundaries

Use the existing 16-row reviewer matrix and update it from actual evidence. A reviewer should not have to navigate dozens of obsolete Markdown files. The final results report must explicitly address:

| Objection | Final response required |
|---|---|
| Is the research reproducible after cleanup? | Exact source/trace hashes, archived original, clean checkout tests, current manifest and regeneration commands. Never delete evidence just because a claim is withdrawn. |
| Is the 224-row panel independent? | Distinguish 224 policy rows, 136 distinct keys, 56 vs 34 denominators per I-level, no IID inference or national representativeness. |
| Were charger effects confounded? | Seven strict common-protocol comparisons with verified actual delta-site use and same non-infrastructure identity; do not generalize strictness to all 97 positives. |
| Are negatives just timeouts? | Residual 39 restricted negatives with status, solver-derived termination/expansion evidence; LIMIT kept separate; not real-road impossibility or continuous exactness. |
| Does refrigeration matter or is the result a grid artifact? | Cool small/nonreversing; two hot +2 min charging effects at ts1 and ts2; not field-validated; correct missing total TRU energy, separate derating and respiration. |
| Why include HOS? | One relaxed itinerary counterexample to full-model certification; initial LIMIT and escalated result retained; no mission-infeasibility claim or unsupported exact failure mechanism. |
| Is energy validation circular? | Independent analytical implementation agrees on matched flat inputs for both packs, synthetic grade checks; not calibrated accuracy or FASTSim/telemetry validation. |
| Are gradients/access realistic? | Explicit unresolved pavement grade and actual HGV site access; conditional DEM results; hypothetical chargers. |
| Is the algorithm/placement globally optimal? | Restricted finite model, 0 fresh primary-panel optimum proofs; no global placement/CAPEX conclusion; applied contribution with literature positioning. |
| Are the results selectively reported? | Preserve negative, null, LIMIT, withdrawn and historical artifacts; predeclared treatments, exact archive mapping, honest missing data. |

Full-text literature comparison and manuscript synchronization remain researcher-side work; do not manufacture them. The next stage is scientific writing, not another broad validation campaign.

## 7. Final deliverables and STOP

The final response to the researcher must contain actual concise Markdown result tables (at minimum the main infrastructure coverage, vehicle/SOC coverage, certification, thermal grid and energy verification) and links to the consolidated `FINAL_RESULTS.md` and PNG figure directory/files. Do not just list file names without the results. Produce and commit the result package described above; verify it renders in GitHub. Keep all detailed numerical provenance machine-readable and linked.

Provide in the final handover:

1. Exact starting and final commit, branch and actual CI receipts/state.
2. Remaining housekeeping defects corrected, tests and any unresolved evidence gaps.
3. Final scientific conclusions with supported vs qualified vs unresolved claims.
4. Links to actual Markdown tables and PNGs; figure/table catalog with exact sources.
5. Per-path cleanup ledger, concrete list of files/folders removed or kept and reasons, original immutable archive SHA, verified backup/restoration commands, before/after tracked files, Markdown counts and logical bytes. Explicitly identify actual removal, not hypothetical recommendation.
6. Confirmation production methodology and `paper/` unchanged; zero new campaign solves; final budget; reproducibility instructions and exact manifest verification.
7. A clear short final statement whether the branch is ready for author-side manuscript preparation, or what specific blocker remains.

**Acceptance gates:** (A) protected evidence and methodology unchanged; (B) actual fail-closed admission tests and corrected export semantics; (C) readable Markdown tables and visually inspected PNGs with verified source data; (D) cleanup executed only on proven safe candidates, all removed scientific bytes recoverable, current references intact; (E) required clean-checkout CI/validators/manifest pass or explicitly pending/blocking; (F) final handover and no new scientific campaign. If one gate cannot be satisfied without changing science, preserve the evidence and report the specific limitation. Complete everything else. Do not invent a pass.

**STOP after delivery.** No new optimization experiments, no new major specifications, no further research redesign, no automatic merge/release. The researcher decides when to approve the cleaned branch and proceed to the manuscript.

### Audit anchors (for Cursor to verify against actual checkout)

- Audited tree: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/tree/cc0adaa10ac715adb61861e5ada5496efff475fa
- Current final evidence: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/tree/cc0adaa10ac715adb61861e5ada5496efff475fa/results/final_evidence
- Final focused closure: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/tree/cc0adaa10ac715adb61861e5ada5496efff475fa/results/final_evidence/experiments/publication_validation_2026_12_13/focused_closure_2026_12_14
- CI at audited commit: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49307277531 (full; in progress during inspection), https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49307277529 (light; passed).
- Audit limitation: remote tracked tree, blob metadata, selected source code, authority registry, CI and evidence were inspected. Full local dependency closure, ignored/untracked files, actual archive backup and deletion have not been executed by the reviewer; Cursor must establish them. Candidate paths are evidence-based, but not certified disposable until local dependency/recovery checks pass.
