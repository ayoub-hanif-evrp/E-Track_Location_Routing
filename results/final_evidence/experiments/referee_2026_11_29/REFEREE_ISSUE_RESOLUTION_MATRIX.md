# Referee issue-resolution matrix (2026-11-29 corrective campaign)

Dispositions: `executed_passed` / `executed_negative` / `unresolved` / `withdrawn` / `deferred_with_scope_restriction`.

| Issue | Correction | Evidence | Disposition |
|---|---|---|---|
| Warm weather → synthetic fallback → OPTIMAL + replay fail | Reject unknown keys; use configured `hot` (2025-07-15); synthetic only if labeled | `P0_1_weather_root_cause.json`; `test_weather_historical_load.py`; P1.2 hot family 8/9 verified | executed_passed (1 Volvo tx+resp replay_failed = unresolved physical) |
| Post-prepare reserve mutation (R-T34 invalid) | Withdraw family; typed `soc_min` before tables; E_min/fingerprint controls | `withdrawn/P0_2_R-T34_withdrawal.md`; `test_reserve_prepare_propagation.py`; P1.1 8 cells (15% loses 3/4) | withdrawn (old) + executed_negative (new reserve loss) |
| Failed replay audited as zero journey | `certification_status`; null metrics on replay fail; persist solver traces | `run_final_operational_correction.py`; `traces/` | executed_passed |
| Respiration factor 61.2 & rate 15 wrong | UC Davis `r·122·m·4184/86400`, r=7.5 midpoint → 234.8 W @5.3t | `P1_2_respiration_derivation.json`; `test_respiration_heat.py`; P1.2 | executed_passed |
| Charging envelope wording / derate untested in missions | Matched nominal vs ×0.85 reoptimization, charge-time positive control | `R-T36_*`; R-Figure17 (64→74, 54→62 min) | executed_passed |
| Joint adverse = reserve-only mislabel | Predeclared combined hot+resp+derate, reserve held; reserve reported separately | `p14_combined_adverse.csv`; `P1_4_combined_predeclaration.md` | executed_passed |
| Weather pilot not representative | Acquire ERA5 8 pts × 2 dates; overlap identical to pilot | `P2_1_weather_acquisition_report.json`; `D-T_weather_old_vs_expanded_compare.csv` | executed_passed (data); reopt deferred_with_scope_restriction |
| DEM grade spike / raw vs processed | Predeclared 30/90 m protocol; identical-geometry stats; arc investigation | `P2_2_dem_processing_protocol.md`; `P2_2_*` tables | executed_passed (geometry); mission reopt deferred_with_scope_restriction |
| HGV audit counted 58k non-executed edges | Join executed traces → 13,251 micro-edges / 473 ways; site reconciliation | `hgv_executed_edge_audit.csv`; `P2_3_hgv_access_summary.json` | executed_passed |
| Corrected panel used wrong ODs/SOC registry (v1) | Exact historical 14 ODs + stressed registry; run missing Fes physical cells; 224 scenario rows / 136 physical | `matched_corrected_224_authoritative.csv`; `P3_corrected_224_bounds.json` | executed_passed |
| R-T27e header only | Derive unlocks from repaired pairs | `R-T27e_*` = 2 unlocks | executed_passed |
| Validators checked row counts only | Treatment-aware validators (weather/reserve/derate/trace/registry) | `scientific_validation_report.json` 15/15 | executed_passed |
| Manifest CI failed on exact commit (bytes/LF) | `.gitattributes` LF already present; regenerate outputs, manifest last, verify read-only, require GH Actions green | remanifest + CI (see final report addendum) | pending CI at writing; gate enforced before COMPLETE |

<!-- MANDATORY_COMPLETION_2026_12_02 -->
## Mandatory completion (2026-12-02)

| Point | Disposition |
|---|---|
| M1 expanded weather in solver | executed_passed (R-T39, R-Fig20/21) |
| M2 processed DEM in solver | executed_passed (R-T40, R-Fig22) |
| M3 Volvo hot+resp diagnosis | executed_passed — instrument defect corrected (R-T43) |
| M4 typed physics inputs | executed_passed (R-T41, unit tests) |
| M5 consolidation (escalation/workflows/validators/refs) | executed_passed (R-T42, R-Fig24) |
| Optional cool tx+resp cells | deferred_with_scope_restriction |
<!-- MANDATORY_COMPLETION_2026_12_02 -->
