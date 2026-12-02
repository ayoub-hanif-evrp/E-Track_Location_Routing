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

<!-- MANDATORY_COMPLETION_2026_12_02 -->
## Mandatory completion addendum (2026-12-02)

This addendum executes the remaining mandatory points of the 2026-11-29
corrective campaign. All treatments are typed pre-prepare inputs; no
post-prepare mutation is used anywhere.

### M1 — Expanded ERA5 weather in the solver (was: dataset only)

Eight sampling points (pilot 3 + Rabat, Tangier, Fes, Settat-approx,
Benguerir-approx; same frozen dates 2025-01-15 / 2025-07-15, ERA5 via
Open-Meteo, surface pressure, vector-mean wind in m/s) are loaded through
`weather_points_mode="expanded"` (`configs/energy/pilot_scenarios_expanded.yaml`),
and the solver assigns the nearest point per arc midpoint. Matched
pilot-vs-expanded missions (eActros, hot, 5.3 t, I3 installed):

| od_id | weather_points_mode | certification_status | min_soc | charge_min_phys |
|---|---|---|---|---|
| casa_tangier | pilot | verified_feasible | 0.1283 | 4 |
| casa_tangier | expanded | verified_feasible | 0.1351 | 4 |
| tangier_casa | pilot | verified_feasible | 0.142 | 0 |
| tangier_casa | expanded | verified_feasible | 0.1382 | 0 |
| fes_rabat | pilot | verified_feasible | 0.4794 | 0 |
| fes_rabat | expanded | verified_feasible | 0.4559 | 0 |
| casa_agadir | pilot | verified_feasible | 0.1149 | 28 |
| casa_agadir | expanded | verified_feasible | 0.116 | 24 |

Assignment/coverage statistics (`m1_weather_assignment_stats.csv`): under the
pilot set, northern/eastern routes bind almost entirely to Casablanca; under
the expanded set the dominant assigned point follows the route geography and
the mean distance to the assigned point drops on every northern route.
Feasibility is unchanged on the four tested routes; min-SOC margins move by
at most ~2.4 pp (largest: Fes–Rabat). Table `R-T39`, Figures R-Figure20/21.

### M2 — Processed GLO-30 terrain in the solver (was: geometry only)

All 247 stored macro-arc profiles were resampled from cached COP-DEM GLO-30
tiles at 30 m densification with the predeclared distance windows
(`terrain_profile_version="glo30_ma30" | "glo30_ma90"`; new directories, the
stored 150 m baseline is untouched; zero NaN fills required). Nine paired
missions (Casa–Marrakech, Casa–Agadir, Agadir–Casa × 3 versions).
**Result:** Casa–Marrakech stays verified feasible under all three terrain
versions (margins −0.03 to +0.27 pp), but both Agadir-corridor directions
flip from verified feasible (stored) to restricted discrete infeasible
under both processed profiles. Terrain processing is therefore a
first-order sensitivity on the Agadir corridor: the fine DSM structure
(junction/bridge artefacts identified in P2.2, retained because the frozen
protocol forbids grade clipping) raises discrete arc energies beyond the
50%/80% SOC envelopes. This is reported as a processing sensitivity, not
as proof the corridor is physically infeasible; the stored-baseline claims
remain conditioned on the 150 m MA5 terrain input.

| od_id | terrain_profile_version | certification_status | min_soc | charge_min_phys |
|---|---|---|---|---|
| casa_marrakech | stored | verified_feasible | 0.1146 | 16 |
| casa_marrakech | glo30_ma30 | verified_feasible | 0.1144 | 18 |
| casa_marrakech | glo30_ma90 | verified_feasible | 0.1173 | 18 |
| casa_agadir | stored | verified_feasible | 0.1182 | 64 |
| casa_agadir | glo30_ma30 | restricted_discrete_infeasible |  |  |
| casa_agadir | glo30_ma90 | restricted_discrete_infeasible |  |  |
| agadir_casa | stored | verified_feasible | 0.1131 | 16 |
| agadir_casa | glo30_ma30 | restricted_discrete_infeasible |  |  |
| agadir_casa | glo30_ma90 | restricted_discrete_infeasible |  |  |

### M3 — Volvo hot + respiration failure: diagnosed and corrected

Root cause was an instrument defect, not vehicle physics: DRIVE-table
fingerprints hashed the vehicle/fridge YAML files, so typed overrides
(respiration) silently reused tables built without them while the audit
re-simulated with the effective fridge. Fingerprints now digest the effective
parameter dataclasses (`effective_params_digest`); certification also records
`audit_failure_reason` and names the true blocker. Rerun: Volvo Casa–Agadir
hot transmission+respiration is **verified feasible** (min SOC 0.1192).
All respiration-override cells published earlier (P1.2 remainder, P1.4
adverse) were rerun into `R-T43`; see `M3_volvo_hot_resp_diagnosis.md`.

| vehicle_key | od_id | thermal_tag | certification_status | min_soc |
|---|---|---|---|---|
| volvo_475 | casa_agadir | hot_tx_resp | verified_feasible | 0.1192 |
| volvo_475 | casa_agadir | hot_tx_on | verified_feasible | 0.1166 |
| eactros_600 | casa_agadir | hot_tx_resp | verified_feasible | 0.1122 |

### M4 — Typed vehicle-physics inputs completed

`cda_override`, `crr_override`, `eta_prop_override`, `eta_regen_override`,
`p_aux_w_override`, `cruise_mps_override` (plus `weather_points_mode`,
`terrain_profile_version`) are applied before DRIVE-table construction and
are covered by the preparation fingerprint; unit tests assert a raised
reserve invalidates a formerly feasible toy action and that tampered
fixed traces fail replay (`tests/unit/test_typed_physics_overrides.py`).

| vehicle_tag | certification_status | min_soc | charge_min_phys | drive_min_phys |
|---|---|---|---|---|
| baseline | verified_feasible | 0.3852 | 0 | 229 |
| cda_x1p10 | verified_feasible | 0.3713 | 0 | 229 |
| crr_x1p20 | verified_feasible | 0.3447 | 0 | 229 |
| eta_prop_x0p95 | verified_feasible | 0.3637 | 0 | 229 |
| paux_plus1000w | verified_feasible | 0.3788 | 0 | 229 |

### M5 — Consolidation

- LIMIT-escalation records merged key-wise (escalated budgets take
  precedence) into `R-T42_limit_escalation_merged.csv`; the Settat-vs-Benguerir
  reversal is a budget artifact: LIMIT at the standard budget, OPTIMAL under
  escalation, coverage tie thereafter — not a physics preference.
- Canonical workflows (`.sh` / `.ps1`) now run the current registry/stages
  with explicit `fresh` vs fingerprint-`resume` modes and never call
  withdrawn campaigns by default.
- Validator negative tests (wrong reserve, unknown weather, missing trace,
  no-op treatment) all pass: True.
- Verified references: Plaza et al. 2026 (TR-C 186:105598,
  doi:10.1016/j.trc.2026.105598); Alonso-Villar et al. 2025 (eTransportation
  24:100414, doi:10.1016/j.etran.2025.100414); Montoya et al. 2017 (TR-B
  103:87–110, doi:10.1016/j.trb.2017.02.004); Bank et al. 2025 (Int. J.
  Refrigeration 176:425–436, doi:10.1016/j.ijrefrig.2025.04.026).
  See `M5_verified_references.md`.

Remaining disposition: the three optional cool/transmission+respiration
cells stay `deferred_with_scope_restriction` (not gate-relevant).
<!-- MANDATORY_COMPLETION_2026_12_02 -->
