# Campaign checklist (2026-11-29) — every prompt requirement

## P0 instruments
- [x] P0.1 Diagnose warm→synthetic mechanism (instrumented, `P0_1_weather_root_cause.json`)
- [x] P0.1 Reject unknown weather; load real hot/cool (`test_weather_historical_load.py`)
- [x] P0.1 Reproduce 3 failed keys with real hot (via P1.2: 8/9 verified, 1 replay_failed)
- [x] P0.2 Withdraw invalid R-T34 adverse rows (`withdrawn/`)
- [x] P0.2 Typed prep: soc_min / charge_derate / respiration / weather before tables
- [x] P0.2 Reserve positive control (E_min 60→90, fingerprint change, 10/15/10)
- [x] P0.3 Failed-replay null metrics + certification_status; persist solver traces
- [x] P0 gate: weather/reserve/respiration/replay tests pass (validators 15/15)

## P1 experiments
- [x] P1.1 Reserve 10/15 (8 cells; 15% serves 1/4 vs 4/4) + R-T34 renamed reserve sensitivity
- [x] P1.2 Corrected respiration (234.8 W) + hot off/tx/tx+resp (9 cells)
- [x] P1.3 Charge derate ≤6 (charge time rises, all served)
- [x] P1.4 Combined uncertainty 4 adverse + 4 controls (8/8 verified, margins shrink)

## P2 dataset
- [x] P2.1 Acquire expanded ERA5 (16/16, hashes) + old/new overlap identical (~0.00 °C)
- [x] P2.1 Fixed-route energy disposition: unchanged on pilot corridors by construction; expanded reopt deferred_with_scope_restriction
- [x] P2.2 DEM predeclared protocol + identical-geometry raw/windowed stats + arc investigation; resampled reopt deferred_with_scope_restriction
- [x] P2.3 Executed-edge HGV audit (13,251 edges / 473 ways; 19→11→9 reconciliation)

## P3 panel
- [x] Freeze protocol post-P0/P1 (ts=2, q=2, cool pilot, nominal taper/thermal)
- [x] Matched corrected 224 scenario rows / 136 physical, 0 missing, 166 verified feasible
- [x] v1 wrong-registry panel superseded and refused in registry

## P4–P5
- [x] Source registry (15 families, 4 refuse_as_active); R-T27e = 2 unlocks regenerated
- [x] Figures R-Figure15–19 from new sources (PNG+PDF)
- [x] Treatment-aware executable validators (15/15)
- [x] LF remanifest (771 artifacts verified locally) + executable validation 42/42 + scientific validators 15/15
- [ ] GitHub Actions green on exact final commit (checked after push; URL in final delivery message)

<!-- MANDATORY_COMPLETION_2026_12_02 -->
## Mandatory completion checklist (2026-12-02)

- [x] M1 expanded ERA5 points integrated + matched solver comparison + assignment map/stats
- [x] M2 30/90 m processed DEM profiles generated + paired mission reoptimization (9 ≤ 12)
- [x] M3 first-failure diagnosis: stale-table fingerprint defect; corrected reruns (R-T43)
- [x] M4 CdA/Crr/eta/aux/cruise + terrain/weather typed inputs; toy reserve + negative replay tests
- [x] M5 escalation merge, Settat/Benguerir reconciliation, canonical workflows, negative validators, verified refs
- [ ] Optional cool tx+resp cells (deferred_with_scope_restriction)
<!-- MANDATORY_COMPLETION_2026_12_02 -->
