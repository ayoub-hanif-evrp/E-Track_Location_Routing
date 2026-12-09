# Final technical validation report (Step 10)

> **HISTORICAL / SUPERSEDED (2026-12-09, Phase F4).**  
> This Step-10 report is retained for audit trail only. The **current** technical validation
> closeout is  
> `experiments/referee_2026_12_07_closeout/phase_f/f4/F4_TECHNICAL_VALIDATION_CLOSEOUT.md`.  
> Claim dispositions now use the F4 explicit schema in `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`.  
> Step-10 PARTIAL CI/pin items were updated with Phase A–E evidence in
> `FINAL_REFEREE_RESOLUTION_MATRIX.csv` (final F1–F3 SHA still pending).

Scope: the referee-revision evidence for the constructed Morocco refrigerated e-truck
charging and routing scenarios. Status at Step 10: **PARTIAL** (see section 6; largely
superseded by closeout Phases A–E — see F4 report). This report does not
edit or rely on the manuscript in `paper/`, which is not current evidence.

Companion files: `FINAL_RESEARCH_EVIDENCE_INDEX.md`, `FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`,
`FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FINAL_REFEREE_RESOLUTION_MATRIX.csv`.

## 1. Three verification layers, kept separate

1. **Software verification** asks whether the code does what its specification says. It is
   covered by unit tests, the independent HOS oracle, the solver dominance checks and the
   adversarial validator tests. A green test suite is not physical validation.
2. **Scientific verification** asks whether the reported numbers follow from the stored
   evidence. It is covered by the independent recount of the 224-row panel, served-key
   certification with energy conservation and trace digests, and the figure/table concordance.
3. **Byte integrity** asks whether the committed bytes are the ones that were verified. It is
   covered by the graph archive pin, the release manifest (generated from committed blobs,
   verified read-only) and the clean-checkout record.

## 2. Results of the verification run (Windows 11, NT 10.0.26300, Python 3.12.10, locked environment)

| Check | Result | Record |
|---|---|---|
| Unit suite, locked venv | 440 passed, 7 skipped (allowlisted `generator_absent`), 3 deselected (447 non-integration tests collected; 0 unexpected skips). The earlier figure of 425 predated the 15 negative-validator tests | `step10/SKIP_CHECK_UNIT_LOCKED.json` |
| Integration suite, locked venv | 3 passed, 0 skipped | `step10/SKIP_CHECK_INTEGRATION_LOCKED.json` |
| HOS reference vs independent oracle | 46 passed | `step10/SMOKE_REPRODUCTION_LOG.json` |
| Representative primary replay (eActros 600, casa_marrakech, 50%, I1) | `replay_ok` true; trace digest equals certification digest; min SOC equals panel to 8.3e-17 | `step10/SMOKE_REPRODUCTION_LOG.json` |
| Validators V01-V15 on the pristine evidence (V00 precondition: missing input means exit code 2) | 15 of 15 checks pass | `step10/VALIDATOR_REPORT_PRISTINE.json` |
| Adversarial validator tests on tampered temporary copies | 15 of 15 pass (each tampering is caught) | `tests/unit/test_final_validators_negative.py` |
| Graph archive restore tests | 8 passed (pack counts, pristine restore, check-only, no source, tampered archive, member hash mismatch, unexpected member, path traversal) | `tests/unit/test_multiroute_graph_restore.py` |
| Dependency lock | 47 pins generated from a clean venv | `requirements-lock.txt` |

Test counts are from the locked environment on Windows. They are not Linux results.

## 3. What the validators check

V00 is a precondition: if a required input is missing it records a failure and the run exits with code 2 (no other checks run). V01 independent recount equals the frozen baseline (224 rows,
136 keys, 166/97 served, 58/39 infeasible). V02 all served audit flags true. V03 HOS state
columns present. V04 served keys equal certified keys. V05 certification summary consistent.
V06 trace digest and min SOC. V07 served min SOC at or above reserve. V08 margin pp equals
100 times fraction. V09 margin kWh equals fraction times usable. V10 unserved margins are not
zero placeholders. V11 `SKIPPED` energy status is not treated as infeasible. V12 nesting
regressions are zero. V13 served trace paths exist. V14 figure catalog present and
hash-fresh. V15 one protocol across the panel (q, time step, speed patch, taper,
refrigeration, weather, minimum SOC each single-valued).

Known gap: stale DEM and weather input digests are not compared by the validators. The
graph restore tests cover a stale graph archive, but the DEM and weather digests have no
adversarial test.

## 4. Central findings (summary; full classification in `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`)

- **Coverage (within model):** served coverage over the 14 constructed OD scenarios is nested in
  the infrastructure ladder (I0 to I3). eActros stressed 9/11/12/13; eActros common-80 11/12/13/14;
  Volvo stressed 7/7/8/8; Volvo common-80 9/10/11/11. Recounted in this step.
- **Certification (within model):** 97 of 97 served keys pass the independent replay certification.
- **Infeasibility (within restricted model):** 39 of 39 infeasible keys stay infeasible after
  conservative-dominance re-solve. This is a result under the restricted discrete action set, not a
  physical proof of impossibility.
- **Direction and site (conditional):** the Volvo Benguerir and Settat preference reverses with
  the SOC scenario (stressed 8 vs 9; common-80 11 vs 10; 18 jointly served pairs). Two hypothetical
  sites; small paired sample.
- **Reserve (within model):** at a 15% reserve, the eActros casa_agadir and casa_marrakech keys at
  SOC 0.5 remain infeasible for q = 2 and q = 1, while the Volvo casa_agadir key at SOC 0.8 is served.
- **Operating margins (within model):** of 97 unique served keys, 10 are below 2 percentage points,
  11 lie between 2 and 5 points, and 76 are at 5 points or more. These are deterministic bins, not
  probabilities.
- **Software verification:** the HOS oracle agrees on all non-LIMIT benchmark cases (142 cases,
  111 agree, 29 MRLS-on LIMIT cases carried, no unexplained mismatch). The solver's energy-monotone
  dominance was unsound and is replaced by energy-equality conservative dominance with strict pruning.

## 5. Terrain sensitivity (reported prominently, not as a footnote)

Terrain is the main unresolved sensitivity of this evidence. The Agadir directions fail with
`peak_motor_power_exceeded` on arcs `4cdd8ccfa29a6839` (casa_agadir) and `de460fd517a844be`
(agadir_casa) under both MA30 and MA90 profiles. Under matched MA30/MA90 reoptimisation, 8 of 40
cells are OPTIMAL and 32 are INFEASIBLE. Only 1 of 23 physical keys is verified under both
profiles (robust intersection), and 8 under at least one (union). Twenty keys remain partial or
unresolved. The arc `4cdd...` uses a parent-slice profile for the child arc (documented in the Step-5 report).
The terrain source is a DEM-derived profile. No independent road-elevation or telemetry validation was
obtained, so the Agadir results are conditional sensitivity findings, not validated physical results.

## 6. Status and blockers

- **Step 10 is PARTIAL.** Mandatory gates not met:
  - S10-01: the required full-reproducibility workflow has not run remotely. The archive pin and the restore
    logic are implemented and tested locally. The release `multiroute-graph-v1` exists (published 2026-11-22) but its asset is a
    different archive (SHA-256 `8fd9bd0c...`, 45,583,144 bytes) from the pinned one
    (`9c55942a...`, 22,792,404 bytes), so a `--url` restore fails the pin. Its road CSVs hash
    identically to the pinned members. `gh` is not installed, and no push was made. Branch protection is not verified.
  - S10-02: the lock was built and tested on Windows only. Linux wheel availability is unverified
    (no WSL or Docker).
  - S10-03: the DEM and weather digest gap in section 3.
  - S10-05: the clean-checkout verification ran on a Windows clone, not on a fresh Linux checkout as
    the prompt requires. Remote CI was not run, so this is local verification only.
- The evidence and ledgers are complete, and each claim is classified with its scope.

## 7. Defects found and corrected during the revision (kept in git history)

- HOS clock key merged distinguishable clocks (Step 2 fix).
- Energy-monotone dominance was unsound (Step 3 fix: energy-equality conservative dominance).
- Lexicographic pruning tie loss (Step 3 fix: strict > pruning).
- `SKIPPED` energy status was read as infeasibility (Step 4 schema fix; legacy `energy_feasible=False`
  on 224 rows documented, not used).
- `reserve_margin` values were recorded as percentage points but held fractions (Step 4 units fix).
- Fingerprint reuse by ID (Step 4 content-addressed identity).
- Volvo casa_agadir respiration cell fingerprint defect (superseded by R-T43).
- A Step 9 inspection claim was overstated and corrected (figures D4 and R3 title clipping fixed and re-viewed).
- A physics test used a `nodes.csv` path that does not exist; the test was corrected and now runs.
- The release-manifest verifier wrote report files despite its read-only label; it now writes nothing
  unless `--report-json` is given.
- Tracking table `EXP-S4-01` appeared twice; the planned clean/warm row is marked superseded by
  `EXP-S4-02`, which is the executed prepare-only fingerprint matrix. The cache adversarial tests
  are the evidence for the clean/warm requirement.

## 8. Explicit limitations (prompt 10.4)

- Constructed, equally weighted OD scenarios. No representative freight flows.
- Hypothetical charging sites. HGV access, charging, parking, grid connection and deployment are unverified.
- Simplified single duty. Rest eligibility assumed. No legal compliance certificate.
- No matched Moroccan truck or transport-refrigeration field calibration was obtained.
- Parameter packs are not universal brand rankings. Several are assumed or from literature.
- The thermal load is a steady respiration term, not a cargo-temperature model.
- Limited weather uncertainty (one cool pilot; expanded ERA5 input sensitivity only; hourly mission
  re-optimisation not executed).
- Terrain uncertainty is large and prominent (section 5).
- The graph model is restricted and finite: exactness holds only for the implemented action, energy and
  time model. No queues, fleet coupling, depot scheduling or global optimal placement. No economic proof.
- The raw OSM PBF is absent from the workspace, so graph provenance is limited to the build manifest
  (snapshot `morocco-261106`). The grade scale was not re-audited in this step.
- Northbound PASS 2 results cannot be reproduced here: the generator is absent, and the 7 tests that depend on
  it are allowlisted skips.

## 9. Release verification

The release manifest is generated from committed blobs at the release commit and is verified by the
read-only verifier. The clean-checkout record (fresh clone, verifier, restore from archive, validators,
smoke) is in `results/final_evidence/validation/clean_checkout_verification.md`. Remote CI and Linux
checkout are not claimed.
