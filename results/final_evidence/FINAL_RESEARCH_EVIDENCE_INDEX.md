# Final research evidence index (Step 10, referee revision of 3 December 2026)

Status: **PARTIAL**. Revision Steps 1-9 are PASSED. Step 10 is PARTIAL because the
required remote CI has not run, the release `multiroute-graph-v1` serves a different archive
from the pinned one, and the clean-checkout check ran on Windows, not Linux. See
`FINAL_TECHNICAL_VALIDATION_REPORT.md` section 6 and the release verification record
`validation/clean_checkout_verification.md` (outside the hashed manifest).

The manuscript in `paper/` is **not current evidence**. It was deliberately left
untouched, its conclusions may be stale, and it is not authoritative for any numerical
claim in this index.

## 1. Start here (machine-readable and ledger files)

| File | Purpose |
|---|---|
| `results/final_evidence/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json` | Canonical registry: status, exact paths, SHA-256 of committed blobs, protocol, source attempt IDs, replacement links, claim scope and reason for every family |
| `results/final_evidence/FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv` | 28 central findings, each with denominator, classification, evidence path, mechanism, protocol, verification and limitations |
| `results/final_evidence/FINAL_REFEREE_RESOLUTION_MATRIX.csv` | Requirement-level disposition of the review (from `REVIEW_REQUIREMENTS_MATRIX.csv`) |
| `results/final_evidence/FINAL_TECHNICAL_VALIDATION_REPORT.md` | Technical validation report: layers of verification, results, terrain sensitivity, limitations |
| `results/final_evidence/manifests/release_manifest_sha256.json` | Release manifest (committed bytes; verified read-only) |
| `results/final_evidence/experiments/referee_2026_12_03_stepwise/` | Step-by-step evidence, checkpoints (`checkpoints/`), trackers and Step-10 run logs (`step10/`) |

Classification vocabulary for every claim and registry entry: `active`, `historical`,
`withdrawn`, `superseded`, `conditional`, `unresolved`, `diagnostic` (ledger uses
`supported_within_model`, `conditional`, `unresolved`, `withdrawn`, `unsupported`, `superseded`).

## 2. Canonical numerical basis

- Primary panel: `results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv`
  (224 scenario rows, 136 physical keys, 14 constructed OD scenarios, ts = 2 min, q = 2,
  5.3 t, cool weather, stored terrain, 10% reserve). Recount: 166 served rows / 97 served keys,
  58 infeasible rows / 39 infeasible keys (`experiments/referee_2026_12_03_stepwise/BASELINE_RECOUNT.json`).
- Energy semantics (Step 4, no overwrite of the frozen panel): `experiments/referee_2026_12_03_stepwise/step4/R-T37_energy_semantics_migrated.csv`.
- Served-key certification (Step 8): `experiments/referee_2026_12_03_stepwise/step8/STEP8_SERVED_KEY_CERTIFICATION.csv` (97/97 `cert_pass`).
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

## 6. Referee closeout 2026-12-07 (Phases A–E)

Closeout root: `results/final_evidence/experiments/referee_2026_12_07_closeout/`.

- Phase A–D checkpoints: `checkpoints/phase_a_checkpoint.md` … `phase_d_checkpoint.md`.
- Phase E1 table reconciliation: `phase_e/e1/` (`E1_TABLE_SUCCESSOR_MAP.json`, `E1_COVERAGE_RECOUNTS.json`, `E1_SEMANTIC_RECONCILIATION.md`).
- Phase E2 figures: `phase_e/e2/` (R6 Agadir terrain, R7 matched terrain, R8 math verification).
- Phase E3 visual inspection: `phase_e/e3/`.
- Current witness station-auth: Phase B3 declared-infra certification (Step8 cert historical for circular station-auth).
- R-T37 remains the frozen stored baseline under `legacy_round`; conservative_floor_q Volvo 50% evidence is Phase D1/D3.
