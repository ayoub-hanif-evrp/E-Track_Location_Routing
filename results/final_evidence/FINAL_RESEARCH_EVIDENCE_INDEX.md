# Final research evidence index (publication freeze)

Status: **PUBLICATION FREEZE** — consolidated author-facing results under `publication/`. B2 **38/38**, B3 **97/97**, residual G1 negatives **39/39**, seven strict infra unlocks, C4 matched **16** / missing **4** / intersection **3**, payload envelope `R-T28c`. Pre-cleanup baseline: tag `archive/pre-final-cleanup-2026-12-14` (`cc0adaa`). Active `results/` contains only `final_evidence/` (historical Path A trees under `archive/historical_results/`).

The manuscript in `paper/` is **author work in progress** and was deliberately left untouched.

## 1. Start here

| File | Purpose |
|---|---|
| `publication/README.md` | **Primary author-facing index** (17 figures + table links) |
| `publication/DATASET_TABLES.md` … `VERIFICATION_TABLES.md` | Grouped Markdown tables DT01–DT07, MT01–MT05, RT01–RT10 |
| `publication/PROVENANCE_AND_QA.md` | Figure/table provenance and visual QA log |
| `publication/figures/` | Publication PNGs (600 dpi; D/M/R ids) |
| `manifests/TABLE_FIGURE_SOURCES.csv` | Machine-readable provenance (moved from publication/) |
| `manifests/CLEANUP_LEDGER.csv` | Removed/retained paths and recovery |
| `FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json` | Canonical registry with current hashes/status/replacements |
| `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv` | Central findings and F4 dispositions |
| `FINAL_REFEREE_RESOLUTION_MATRIX.csv` | Requirement-level dispositions |
| `experiments/referee_2026_12_07_closeout/phase_f/f4/F4_TECHNICAL_VALIDATION_CLOSEOUT.md` | Technical closeout (historical campaign) |
| `manifests/release_manifest_sha256.json` | Release manifest |

## 2. Canonical numerical basis

- Primary panel: `tables/results/R-T37_matched_corrected_224_panel.csv` (224/136; served 166/97; infeasible 58/39).
- Served certification: `phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv` (**97/97**, independent HOS clocks). Step8 cert is historical.
- Nonlinear oracle: `phase_b/oracle/` (**38/38 AGREE**).
- Terrain match: `phase_c/c4/` (fully matched **16**, missing **4**, intersection **3**).
- Infeas identity: `residual_corrections/r4/` (39 qualified incomplete-identity preserves).
- Payload envelope: `tables/results/R-T28c_authoritative_payload_envelope.csv` (+ R-Figure14).

## 3. Historical / superseded material

Retained and labelled (do not delete for audit): prior referee campaigns, Step8 station-auth, `validation/` legacy reports, withdrawn cost/placement claims.

## 4. Reproduction

```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements-lock.txt; pip install -e ".[dev,dem,extract]"
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --url "https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/download/multiroute-graph-v2/multiroute_graph.zip"
python scripts/final_evidence/validate_final_evidence.py
python scripts/final_evidence/smoke_reproduce.py
python scripts/final_evidence/verify_release_manifest.py
```

## 5. Limitations

Constructed ODs; hypothetical sites; restricted model; DEM terrain without pavement validation; steady TRU; limited weather; no field calibration; R4 missing terrain/weather digests; no placement/CAPEX campaign; no LICENSE/CITATION/DOI without authorization.
