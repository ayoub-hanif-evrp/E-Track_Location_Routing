# Referee final corrective campaign — technical report (2026-11-29)

**Baseline:** `cb860a3` · **Campaign root:** `results/final_evidence/experiments/referee_2026_11_29/`
**Registry:** `AUTHORITATIVE_SOURCE_REGISTRY.json` · **Checklist:** `CAMPAIGN_CHECKLIST.md`

## P0 instruments (executed_passed)

- **Weather root cause confirmed instrumented** (`P0_1_weather_root_cause.json`): `weather_id="warm"` is not configured (`cool`/`hot` only in `pilot_scenarios.yaml`). Old loader swallowed the KeyError and substituted synthetic 20°C weather; search could return OPTIMAL while continuous replay rejected `weather_assumed_not_historical`. Fix: `load_weather` raises on unknown keys; `load_weather_for_multiroute(allow_synthetic=False)` raises `INPUT_FAILED` instead of substituting synthetic weather. Synthetic allowed only when explicitly labeled. Tests: `tests/unit/test_weather_historical_load.py` (4 passed).
- **Typed preparation**: `prepare_mission(..., soc_min, charge_power_derate, respiration_w, weather_id)` applied **before** drive-table construction in Stage C → `prepare_multiroute_placement_context` → `build_physics_od_instance`. Post-prepare mutation path removed from authoritative use. Reserve control: `E_truck_min` moves 60→90 kWh (eActros, q=2) and full-SHA preparation fingerprint changes; 10/15/10 order test passes (`test_reserve_prepare_propagation.py`).
- **Status/trace correctness**: solver status kept independent; new `certification_status` in {`verified_feasible`, `restricted_discrete_infeasible`, `limit_unresolved`, `replay_failed`, `input_failed`, `not_evaluated`}. Failed continuous replay returns null physical metrics (no zero-energy journey), `audit_ok=None`, and persisted solver action traces. All P1/P3 runners write trace JSON files under `traces/` (hash-named).
- **Withdrawn**: R-T34 `joint_adverse_uncertainty` (post-prepare `soc_min` mutation) moved to `withdrawn/` with withdrawal note; authoritative R-T34 is now the real reserve sensitivity. Old closure direction-blind / refrigeration files are refused as active inputs in the registry.

## P1 controlled physics (executed)

| Family | Cells | Result |
|---|---|---|
| P1.1 Reserve 10% vs 15% (`R-T34_reserve_sensitivity`) | 8 | 10%: 4/4 served. 15%: **1/4 served** (Volvo Casa–Agadir only). Real coverage loss; `E_min` 60→90 / 48→72 kWh |
| P1.2 Hot thermal (`R-T35_hot_thermal_family`) | 9 | Hot (2025-07-15) off/tx/tx+resp: 8 verified feasible, 1 replay_failed (Volvo tx+resp). Respiration **234.8 W @5.3 t** (UC Davis `r·122·m·4184/86400`, r=7.5). No forced feasibility effect |
| P1.3 Charge derate (`R-T36_charge_envelope_derate`) | 6 | All served; charge time rises under ×0.85: eActros 64→74, 30→36 min; Volvo 54→62 min (positive control) |
| P1.4 Combined adverse (`R-T38_combined_adverse`) | 8 (4+controls) | 8/8 verified; min-SOC margins shrink (e.g. Volvo Marrakech–Agadir 14.5%→12.1%), charge 54→58–70 min on charged keys. Deterministic stress only, no reliability probability |

The three previously failed warm keys now run under real hot weather: eActros Casa–Agadir and Casa–Marrakech are verified feasible in all three thermal modes; Volvo Casa–Agadir tx+respiration is `replay_failed` (honest unresolved physical replay, not input error).

## P2 dataset (executed / bounded)

- **P2.1 Weather**: ERA5 via Open-Meteo archive acquired for 8 points × 2 dates (16/16, SHA-256 in `weather_raw/`). Overlap points (Casablanca/Marrakech/Agadir) match pilot fixtures to ~0.00 °C, proving the pilot derives from the same product. Expanded points add Tangier/Rabat/Fes/Settat/Benguerir coverage. Because overlapping temperatures are identical, fixed-route energy on pilot corridors is unchanged by construction; reoptimization under expanded assignment is `deferred_with_scope_restriction` (solver weather loader remains the 3-point pilot; expanded data are the coverage/assignment evidence).
- **P2.2 DEM**: Predeclared 30 m/90 m protocol written before outcomes. Arc `343a5225681579e5`: 23% spike is 0.60 m over 2.61 m at a junction (DSM sampling artifact), ~0.065 kWh gravity scale at 40 t; max grade ≥5 m segments is 3.2%. Route raw-vs-windowed stats for Casa–Marrakech / Casa–Agadir / Marrakech–Casa in `P2_2_dem_route_elevation_compare.csv`. Mission reoptimization on resampled profiles is `deferred_with_scope_restriction`: solver consumes stored smoothed profiles; existing DEM-vs-flat (`R-T09*`) remains the terrain mechanism evidence. No global clipping, no surveyed-grade claim.
- **P2.3 HGV audit**: Fixed to executed routes: **13,251 micro-edges / 473 OSM ways** (not 58k motorway edges), all `unknown_missing` in processed tags; extended raw-tag enrichment attempted and recorded. 10 site rows = 5 facilities × 2 directions; 19→11→9 reconciliation documented; zero service-road edges on facility paths; missing tags ≠ legal permission.

## P3 authoritative panel (executed_passed)

Corrected registry (exact historical 14 ODs, stressed SOC = 0.5 only for Casa–Agadir / Casa–Marrakech / Marrakech–Agadir, else 0.8; common 80%):

- **224 scenario rows, 136 unique physical evaluations, 0 missing keys, 0 LIMIT.**
- Verified feasible: **166 scenario rows** (101 unique physical cells in the earlier uniform-50/80 diagnostic run are preserved separately).
- Coverage (served / 14): eActros stressed 9/11/12/13, common80 11/12/13/14; Volvo stressed 7/7/8/8, common80 9/10/11/11 (I0–I3).
- Historical ts=5 ladders were eActros 9/11/12/13 & 11/12/13/14, Volvo 7/7/8/8 & 8/9/10/10 — corrected Volvo common80 is +1 per rung under ts=2; not tuned to match.
- Discrete INFEASIBLE (58) is model/grid-relative; no continuous upper-bound claim.
- v1 panel with wrong Fes ODs (casa_fes/fes_casa INPUT_FAILED) superseded; extra uniform-50% cells remain diagnostic only.

## P4–P5 validation and figures

- Treatment-aware validators: `scientific_validation_report.json` **15/15 passed**.
- Figures R-Figure15–19 (reserve, hot/respiration, charge derate, combined, corrected-224 coverage) generated from the new CSVs (PNG+PDF).
- `R-T27e` regenerated: 2 unlocks (eActros Agadir→Casa I1/I2), matching pinned expectation.
- Claim ledger and issue matrix updated below; executable validation + LF remanifest run last; GitHub Actions must be green on the exact final commit before COMPLETE is claimed.

## Limitations (explicit)

No national demand inference; hypothetical chargers; no ATP/cargo-temperature claim; no OEM charging-curve identification; independent physical-second HOS resource not deployed; expanded-weather reoptimization and DEM-resampled reoptimization deferred with scope restriction as above; Volvo hot tx+resp replay_failed unresolved.
