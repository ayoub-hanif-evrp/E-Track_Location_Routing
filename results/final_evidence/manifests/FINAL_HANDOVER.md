# Final researcher handover — publication visualization package

**Branch:** `research/publication-visualization-final` (do not merge without authorization)  
**Pre-viz recovery tag:** `archive/pre-publication-viz-2026-12-14` → `cd57873`  
**Prior freeze baseline:** `archive/pre-final-cleanup-2026-12-14` → `cc0adaa`  
**Campaign solver budget:** unchanged; **0 new optimization solves** in this visualization pass.

## 1. What to open first

| Deliverable | Path |
|---|---|
| Figure index + captions | [`../publication/README.md`](../publication/README.md) |
| Dataset / methodology / results / verification tables | [`../publication/DATASET_TABLES.md`](../publication/DATASET_TABLES.md) … [`VERIFICATION_TABLES.md`](../publication/VERIFICATION_TABLES.md) |
| Provenance + visual QA | [`../publication/PROVENANCE_AND_QA.md`](../publication/PROVENANCE_AND_QA.md) |
| Publication PNGs (D01–D06, M01–M02, R01–R09; 600 dpi) | [`../publication/figures/`](../publication/figures/) |
| Historical cleanup ledger | [`CLEANUP_LEDGER.csv`](CLEANUP_LEDGER.csv), [`PUBLICATION_VIZ_CLEANUP_LEDGER_2026-12-14.csv`](PUBLICATION_VIZ_CLEANUP_LEDGER_2026-12-14.csv) |

Author-facing `publication/` contains **PNG + Markdown only**. Machine-readable ledgers live under `manifests/`.

## 2. Visualization pass (presentation only)

| Item | Outcome |
|---|---|
| Figures | 17 regenerated PNGs from authoritative CSVs/GIS; F01–F10 removed |
| Tables | 22 logical tables in four grouped Markdown files |
| Legacy PDF/SVG figure exports | Removed from active `figures/`; recover via `archive/pre-publication-viz-2026-12-14` |
| Required PNG diagnostics | Retained under `figures/dataset|results/` for e2/e3 validators |
| Numerics | Unchanged (224/136; 166/97 served; seven unlocks; B2 38/38; B3 97/97) |

## 3. Scientific headline (unchanged)

166/224 rows; 97/136 keys; I0→I3 coverage gains; seven strict unlocks; reserve bins 10/11/76; analytical flat 1.167617 / 1.173973 kWh/km.

## 4. Methodology preservation

Path A, MRLS, production models, geography, experimental assumptions, primary CSVs, and entire `paper/` unchanged. **No new optimization solves.**

## 5. Reproduction

```powershell
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements-lock.txt; pip install -e ".[dev,dem,extract]"
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --archive artifacts/multiroute_graph.zip
pytest -q tests/unit/test_fc_admission.py tests/unit/test_pv_residual_verification.py
python scripts/final_evidence/build_final_publication_results.py
python scripts/final_evidence/validate_final_evidence.py
python scripts/final_evidence/verify_release_manifest.py --git
```

## 6. Ready for manuscript

**Yes.** Use `publication/README.md` and the 17 PNGs. Remaining labeled gaps (pavement grades, charger access, telemetry, ts=1 total TRU persistence, HOS first-violation detail) are explicit — not invented.

**STOP.** No further computational research campaign. Do not merge this branch without authorization.
