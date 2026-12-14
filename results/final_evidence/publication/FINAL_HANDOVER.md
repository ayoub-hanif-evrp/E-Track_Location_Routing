# Final researcher handover — publication freeze

**Single branch:** `main`  
**Starting audited commit:** `cc0adaa10ac715adb61861e5ada5496efff475fa`  
**Baseline recovery tag (remote):** `archive/pre-final-cleanup-2026-12-14` → `cc0adaa`  
**Publication consistency tip:** filled after remanifest (`git rev-parse HEAD`)  
**Campaign solver budget:** 84 / 119 cumulative; **0 new campaign solves** in freeze or consistency correction.

## 1. What to open first

| Deliverable | Path |
|---|---|
| Scientific results (tables + figures) | [`FINAL_RESULTS.md`](FINAL_RESULTS.md) |
| PNG figures (F01–F10, ≥300 dpi) | [`figures/`](figures/) |
| Provenance map | [`TABLE_FIGURE_SOURCES.csv`](TABLE_FIGURE_SOURCES.csv) |
| Cleanup ledger / summary | [`CLEANUP_LEDGER.csv`](CLEANUP_LEDGER.csv), [`CLEANUP_SUMMARY.md`](CLEANUP_SUMMARY.md) |

## 2. Consistency corrections (presentation only)

| Item | Outcome |
|---|---|
| T02 capacities | Nominal / usable / effective discrete: eActros **621 / 600 / 600**; Volvo **540 / 475 / 474** (YAML + panel `E_truck_cap_kwh`) |
| T05 | All **seven** bidirectional OD pairs × 2 packs at I3 / 80% SOC |
| T07 | B3 97/97 witnesses + HOS audit; **B2 38/38** oracle AGREE; residual 39/39; **0** fresh optimum proofs |
| T10 | Cool (R-T17) + hot off/on/respiration + combined-adverse (R-T43b); NA energy + derate separated |
| T13 | Full claim ledger + 16 reviewer objections; WITHDRAWN retained as audit, not current findings |
| F10 | Embedded with R-T28c payload-envelope interpretation |
| Registry | Stale cleaned paths annotated with recovery tag + canonical replacements |
| Cleanup stats | Gross removals **57**; net tracked **2801 → 2764** (−37) after package additions |

## 3. Scientific headline (unchanged numerics)

166/224 rows; 97/136 keys; I0→I3 +17.9/+20.6 pp; seven strict unlocks; reserve bins 10/11/76; analytical flat 1.167617 / 1.173973 kWh/km.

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

**Yes.** Use `FINAL_RESULTS.md` and `figures/`. Remaining labeled gaps (pavement grades, charger access, telemetry, ts=1 total TRU persistence, HOS first-violation detail) are explicit — not invented.

**STOP.** No further computational research campaign.
