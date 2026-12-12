# Final research evidence index (Step 10 + closeout 2026-12-07 + residual corrections)

Status: **RESIDUAL CORRECTIONS COMPLETE — freeze SHA `7b62917` with both CI workflows green.**  
Phases A–F closeout retained. Post-audit residual R1–R8 executed (T11/T13 B2,
B3 independent HOS clocks, R4 identity audit, C4 fail-closed match, validators
V17–V21, figure regeneration). See
`experiments/referee_2026_12_07_closeout/residual_corrections/R_RESIDUAL_RESULTS.md`.

The manuscript in `paper/` is **not current evidence**. It was deliberately left
untouched, its conclusions may be stale, and it is not authoritative for any numerical
claim in this index.

## 1. Start here (machine-readable and ledger files)

| File | Purpose |
|---|---|
| `results/final_evidence/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json` | Canonical registry: status, exact paths, SHA-256 of committed blobs, protocol, source attempt IDs, replacement links, claim scope and reason for every family |
| `results/final_evidence/FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv` | 28 central findings with F4 dispositions (`SUPPORTED_WITHIN_RESTRICTED_MODEL`, `VERIFIED_PHYSICAL_WITNESS`, `CONDITIONAL_SENSITIVITY`, `WITHDRAWN`, `UNRESOLVED`; no `CURRENT_FINITE_MODEL_OPTIMUM`) |
| `results/final_evidence/FINAL_REFEREE_RESOLUTION_MATRIX.csv` | Requirement-level disposition (ten-step + closeout F4/F5 rows); Step10 PARTIALs updated |
| `results/final_evidence/experiments/referee_2026_12_07_closeout/phase_f/f4/F4_TECHNICAL_VALIDATION_CLOSEOUT.md` | **Current** technical validation closeout (Phase F4) |
| `results/final_evidence/FINAL_TECHNICAL_VALIDATION_REPORT.md` | **Historical / superseded** Step-10 technical validation report |
| `results/final_evidence/experiments/referee_2026_12_07_closeout/phase_f/f4/F4_SCOPE_DISTINCTIONS.md` | Mandatory F4 scientific scope distinctions |
| `results/final_evidence/experiments/referee_2026_12_07_closeout/phase_f/f5/RESEARCHER_HANDOVER.md` | Researcher handover (no manuscript text) |
| `results/final_evidence/manifests/release_manifest_sha256.json` | Release manifest (committed bytes; verified read-only) |
| `results/final_evidence/experiments/referee_2026_12_03_stepwise/` | Step-by-step evidence, checkpoints (`checkpoints/`), trackers and Step-10 run logs (`step10/`) |
| `results/final_evidence/experiments/referee_2026_12_07_closeout/residual_corrections/` | Post-635c08c residual verification corrections |

Registry status vocabulary: `active`, `historical`, `withdrawn`, `superseded`,
`conditional`, `unresolved`, `diagnostic`. Ledger claim dispositions (F4):
`SUPPORTED_WITHIN_RESTRICTED_MODEL`, `VERIFIED_PHYSICAL_WITNESS`,
`CURRENT_FINITE_MODEL_OPTIMUM` (unused; B4 `optimality_proven_current=0`),
`CONDITIONAL_SENSITIVITY`, `WITHDRAWN`, `UNRESOLVED`.

## 2. Canonical numerical basis

- Primary panel: `results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv`
  (224 scenario rows, 136 physical keys, 14 constructed OD scenarios, ts = 2 min, q = 2,
  5.3 t, cool weather, stored terrain, 10% reserve). Recount: 166 served rows / 97 served keys,
  58 infeasible rows / 39 infeasible keys (`experiments/referee_2026_12_03_stepwise/BASELINE_RECOUNT.json`).
- Energy semantics (Step 4, no overwrite of the frozen panel): `experiments/referee_2026_12_03_stepwise/step4/R-T37_energy_semantics_migrated.csv`.
- **Authoritative served-key certification (Phase B3):** `experiments/referee_2026_12_07_closeout/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv`
  (97/97 verified feasible witnesses; declared-infra authorization + independent HOS clocks).
  Step 8 `STEP8_SERVED_KEY_CERTIFICATION.csv` is historical only.
- Operating margins (Step 9): `tables/results/R-T44_operating_margins.csv`.
- Figure and table catalog (Step 9): `tables/results/R-T00_figure_table_catalog_step9.csv`.

## 3. Historical, superseded and withdrawn material (kept, labelled)

The registry lists each one with a replacement link. Nothing is deleted.

- Prior registry `experiments/referee_2026_11_29/AUTHORITATIVE_SOURCE_REGISTRY.json` (baseline `cb860a3`): superseded by the final registry.
- Ts = 5 min coverage `tables/results/R-T02_infrastructure_coverage.csv`: historical.
- Uncorrected reserve table `tables/results/R-T34_reserve_sensitivity.csv`: units superseded; use `step4/R-T34_reserve_sensitivity_corrected.csv`.
- Pre-correction respiration cells (`R-T35`, `R-T38`): superseded by `R-T43b_merged_thermal_adverse_step8.csv`.
- Earlier final reports and ledgers in `validation/` (`FINAL_NUMERICAL_VALIDATION_REPORT.md`, `FINAL_SCIENTIFIC_RESULTS_REPORT.md`, `claim_to_evidence_ledger*.csv`, `SCIENTIFIC_CLOSURE_STATUS.md`): superseded by the Step-10 files above.
- Withdrawn treatments (refuse as active): direction-blind closure, ts = 2 refrigeration closure, joint adverse R34 table, and the 2026-11-28 wrong OD/SOC registry.
- Withdrawn claims: global best-at-cardinality placement and cost-effective investment selection (512-subset campaign not run).

## 4. Reproduction (verified commands, see README "Start here")

```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements-lock.txt; pip install -e ".[dev,dem,extract]"
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --archive artifacts/multiroute_graph.zip
python scripts/final_evidence/validate_final_evidence.py
python scripts/final_evidence/smoke_reproduce.py
python scripts/final_evidence/verify_release_manifest.py
```

The release asset URL and the remote CI status are recorded in the release verification record,
not here, because they change after the release commit.

## 5. Not provided (see Step 10 limitations)

No LICENSE or CITATION.cff was created: author and institution rights and approvals are not
confirmed. No DOI, Zenodo deposit or legal clearance is claimed. Third-party data terms
(OSM ODbL, Copernicus, ERA5/Open-Meteo, ADM, operator and OEM data) apply separately from
any code licence.

## 6. Referee closeout 2026-12-07 + residual corrections

Closeout root: `results/final_evidence/experiments/referee_2026_12_07_closeout/`.

- Phase A–E checkpoints: `checkpoints/phase_a_checkpoint.md` … `phase_e_checkpoint.md`.
- Phase E1 table reconciliation: `phase_e/e1/` (`E1_TABLE_SUCCESSOR_MAP.json`, `E1_COVERAGE_RECOUNTS.json`, `E1_SEMANTIC_RECONCILIATION.md`).
- Phase E2 figures: `phase_e/e2/` (R6 Agadir terrain both directions, R7 matched terrain, R8 math verification with T13 binding + HOS clocks).
- Phase E3 visual inspection: `phase_e/e3/`.
- Current witness station-auth + HOS: Phase B3 declared-infra certification (Step8 cert historical).
- R-T37 remains the frozen stored baseline under `legacy_round`; conservative_floor_q Volvo 50% evidence is Phase D1/D3.
- Phase F4: `phase_f/f4/` (current technical closeout, scope distinctions, summary); claim ledger + referee matrix updated.
- Phase F5: `phase_f/f5/` (researcher handover, paper diff vs `a198f0e`, Acceptance F checklist).
- Residual corrections: `residual_corrections/` (R1–R8; B2 38/38 AGREE; B3 97/97 with HOS clocks; R4 39/39 preserve).
