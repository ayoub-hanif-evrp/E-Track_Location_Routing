# Final researcher handover — publication freeze

**Branch:** `research/final-freeze-cleanup-2026-12-14`  
**Starting commit (audited):** `cc0adaa10ac715adb61861e5ada5496efff475fa`  
**Baseline tag:** `archive/pre-final-cleanup-2026-12-14`  
**Local bundle backup:** `%TEMP%\etrack_pre_cleanup_backup\pre-final-cleanup-cc0adaa.bundle`  
**Publication package commit:** `c4cada43376f4848456ef60308856fd0fee6de55`  
**Final tip SHA:** *(updated after remanifest commit — run `git rev-parse HEAD`)*  
**Campaign solver budget:** 84 / 119 cumulative; **0 new campaign solves** in this freeze.

## 1. What to open first

| Deliverable | Path |
|---|---|
| Scientific results (tables + figures) | [`FINAL_RESULTS.md`](FINAL_RESULTS.md) |
| PNG figures | [`figures/`](figures/) |
| Provenance map | [`TABLE_FIGURE_SOURCES.csv`](TABLE_FIGURE_SOURCES.csv) |
| Cleanup ledger | [`CLEANUP_LEDGER.csv`](CLEANUP_LEDGER.csv) |
| Cleanup summary | [`CLEANUP_SUMMARY.md`](CLEANUP_SUMMARY.md) |

## 2. Housekeeping completed (Mission 1)

| Item | Outcome |
|---|---|
| Fail-closed admission | `scripts/final_evidence/fc_admission.py` strengthened; missing/NaN/bool/nonintegral `n_actions` rejected; negative certificates require explicit `hit_limit=False`, allowed termination labels, SHA-256 format |
| Unit tests | `tests/unit/test_fc_admission.py` expanded; admission + residual verification pass |
| Identity compatibility | Missing mandatory identity fields are **not** treated as compatible (`run_fc_unlock_common_protocol.py`) |
| Thermal energy export | Future export no longer uses truthy `or` pad fallback; sidecar `FC/g4_thermal/THERMAL_TS1_ENERGY_SEMANTICS.csv` marks hot-on totals `NOT_PERSISTED` (recorded 0.0 ≠ zero TRU demand) |
| Evaluated treatment sidecar | `FC/g2_unlocks/EVALUATED_TREATMENT_SIDECAR.csv` |
| HOS escalation | Documented in `FC/g2_design_mechanism/HOS_OFF_ESCALATION_PROCEDURE.md` — **not re-executed**; exact historical argv UNAVAILABLE; LIMIT + OPTIMAL escalation + failed full replay preserved |
| Authority sync | README + evidence index point to publication package |

## 3. Scientific headline (supported vs qualified)

**Supported within restricted model (R-T37 / B3 / residual G1 / FC1):**

- 14 directed ODs; 224 policy rows; 136 distinct keys; payload 5.3 t; 10% reserve; q=2 kWh; ts=2 min; cool primary weather
- I0→I3 coverage: 36/40/44/46 of 56 policy rows; 20/24/26/27 of 34 distinct keys; aggregate **166/224** and **97/136**; gains **+17.9 / +20.6 pp**
- Seven strict common-protocol unlocks (4× Benguerir CA, 2× Larache RT, 1× Benguerir AC) with verified delta-site charge
- B3 **97/97** verified feasible witnesses; residual admitted negatives **39/39**; **0** fresh primary-panel optimum proofs
- Reserve margins (unique served keys): 10 &lt;2 pp; 11 in [2,5); 76 ≥5 pp
- Independent analytical flat energy: eActros **1.167617** kWh/km; Volvo **1.173973** kWh/km (matched equations; not field accuracy)

**Qualified / conditional:**

- Terrain: DEM-derived matched reopt (3 both / 2 MA90-only / 15 neither of 20); fixed replay 8/18 pass — not pavement truth
- Thermal: cool small/non-reversing; hot off→on +2 min charge at ts=1 and ts=2 for two predeclared pairs; total TRU kWh for ts=1 **not persisted**
- HOS-off: one relaxed itinerary OPTIMAL under escalation that fails full-model certification — not mission infeasibility

**Unresolved (explicit):**

- Surveyed pavement grades; actual HGV charger access legality; matched telemetry / external simulator calibration; continuous-time global optimality; national representativeness

## 4. Cleanup (Mission 3)

| Metric | Before | After |
|---|---:|---:|
| Tracked files | 2,801 | 2,744 (−57) |
| Markdown files | 203 | 155 (−48) |
| Logical bytes removed from checkout | | ~5.1 MiB |

Removed paths are recoverable from the baseline tag (see ledger). Unique traces, B3/STEP8 certificates, R-T37/R-T44/R-T43b, negatives, and `paper/` were **not** deleted.

## 5. Methodology preservation

Unchanged: Path A, MRLS formulation/algorithm, production physical models, charging/refrigeration models, geographical dataset, experimental assumptions, primary numerical CSVs, entire `paper/` tree. **Zero new optimization campaign solves.**

## 6. Reproduction (no new science)

```powershell
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements-lock.txt; pip install -e ".[dev,dem,extract]"
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --archive artifacts/multiroute_graph.zip
pytest -q tests/unit/test_fc_admission.py tests/unit/test_pv_residual_verification.py
python scripts/final_evidence/build_final_publication_results.py
python scripts/final_evidence/validate_final_evidence.py
python scripts/final_evidence/smoke_reproduce.py
python scripts/final_evidence/verify_release_manifest.py --git
```

## 7. Ready for manuscript?

**Yes — for author-side writing**, using `FINAL_RESULTS.md` and the figure directory, provided the researcher accepts:

1. Remaining thermal total-TRU persistence gap (labeled NA)
2. HOS first-violation detail UNAVAILABLE beyond boolean replay flags
3. Graph pin / full CI must be verified on the exact final tip after push
4. This branch is **not merged to main** without explicit approval

**STOP.** No further computational research campaign is authorized by this freeze.
