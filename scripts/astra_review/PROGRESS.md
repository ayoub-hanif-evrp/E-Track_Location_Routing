# ASTRA review progress

**Branch:** `astra_review`  
**Base tip:** `b217ec370e509928e494a627c1a9ada25efeacc5`  
**Spec:** `prompts/ASTRA_REVIEW_REPO.md`  
**Status:** brief executed on this branch. Nothing committed or pushed.

## Completed

- Branch `astra_review` from current tip `b217ec3`. No reset. `paper/` and `results/final_evidence/` unchanged.
- Phase 0 recount and graph pin. Historical preview in `artifacts/astra_review/historical_preview/`.
- Phase 1 speed, grade, charging, HOS and refrigeration audits in `artifacts/astra_review/phase1/`.
- Manufacturer 20–80% fixture: Volvo 54.67 min vs advertised 65; eActros 60.42 min vs about 60 at 400 kW; Stage C 350 kW eActros 69.05 min.
- Exact-departure audit: Volvo 50% is 237.5 kWh physical, 238 `legacy_round`, 236 `conservative_floor_q`. All 12 Volvo 50% primary keys stayed I under the conservative treatment.
- Speed modes: prescribed, peak-adaptive and continuous-only are distinct. Floor raise count 0; no 1 km/h fallback; min commanded speed 50 km/h. Prescribed speed loses eActros Agadir→Casablanca 80% I3 and Volvo Casablanca→Agadir 80% I1.
- Primary 136-key panel: F=97, I=39, U=0; I0–I3 = 20/24/26/27 of 34. Independent HOS audit 97/97.
- Reserve zero-delay: U2/U5/U7 reach ≥15%; U1/U3/U4/U6 do not. Delay allowances: U1/U4/U6 reach ≥15%; U3 stays at 0.1385 through 20 min.
- 15% reserve panel: F=87, I=49, U=0; I0–I3 = 19/21/23/24 of 34.
- Departure six-case table: 50% 0/6→2/6; 80% 4/6→6/6.
- Balanced 14-direction extension: 224 distinct scenarios, F=121, I=103, U=0. At 50%, I0→I3 is eActros 3→7 of 14 and Volvo 2→3 of 14.
- Thermal cohort: 88 cells, 26 pairs, both=18, neither=8, no feasibility reversal.
- Panel-wide cooling-off: 136 keys, both=97, neither=39, no feasibility reversal.
- Synthetic 10/20/30/40 °C: 28/28 F. Production respiration remains 0 W; UC Davis proxy 234.84 W is a labeled check.
- Portfolio: original triple 27/34 tied with 15 other triples; 2 unresolved local Volvo Casablanca→Agadir 50% settings, upper bound 28/34.
- Leave-one-out remaining scores 23/25/26 of 34. Six addition orders all finish at 27/34.
- Leading triples under stored prescribed and glo30_ma90 peak: original triple 22/34 and 19/34; best verified scores 24/34 and 21/34. Casa–Agadir two-site locals remain unresolved after escalation.
- Terrain × speed: 816/816 rows, U=0. Stored peak 20→27; stored prescribed 17→22; MA30 peak 8→9; MA30 prescribed 1→1; MA90 peak 17→19; MA90 prescribed 5→6.
- Ablations on seven transitions: cooling-off 7/7 both; taper-off 7/7 both; HOS-off 7/7 both by relaxation after search limit; prescribed speed loses Volvo Casablanca→Agadir 80% and eActros Agadir→Casablanca 80%. Fixed-route U3 is I while the flexible solve is F. Constant 1.2 kWh/km mean absolute disagreement 33.75 kWh.
- Numerical grids: transition (1,1) leaves U5 unresolved. Full (1,1) panel F=98, I=37, U=1. Volvo Rabat→Tangier 80% I0 and I1 move from I to F.
- 85% charger power: 7/7 transitions remain served.
- Prior payload envelope: 64 cells, 15 served, 48 not served, 1 historical limit. Oracle 38/38.
- Figures A01–A07 and S01–S08 rebuilt, inspected at print size and in grayscale. Plot-data hashes matched on a second rebuild.
- Release: `artifacts/astra_review/release/index.html` and `artifacts/astra_review/astra_review_release.zip`.
- Tests: 542 unit passed, 7 allowlisted skips; 3 integration passed, 0 skips.

## Unresolved

- Two local portfolio settings for Volvo Casablanca→Agadir 50% after 600 s / 5e6 expansions.
- Leading-triple Casa–Agadir two-site locals under stored prescribed (Volvo 50% and 80%) and glo30_ma90 peak (eActros and Volvo, 50% and 80%).
- Numerical cell U5 at q=1 kWh, t=1 min. Do not repeat unchanged.
- HOS-off search optimality on transitions verified by relaxing a HOS-on witness.
- Pavement grade without a surveyed alignment. No licensed field telemetry.

## Resume commands

```powershell
git switch astra_review
$env:PYTHONPATH="scripts;src;scripts/final_evidence;scripts/astra_review"
python scripts/astra_review/run.py figures
python scripts/astra_review/build_release.py
python scripts/astra_review/verify_release.py
```

Do not rerun completed panels unless a checkpoint is missing. `prepare_mission` must not run in parallel. Do not repeat unchanged timeouts.

## Evidence

- `artifacts/astra_review/phase2/panel_results.csv`
- `artifacts/astra_review/phase3/reserve/reserve_flexibility.csv`
- `artifacts/astra_review/phase3/departure/six_case_interventions.csv`
- `artifacts/astra_review/phase3/departure_balanced/balanced_coverage.csv`
- `artifacts/astra_review/phase3/thermal_panel/cooling_off_panel_summary.json`
- `artifacts/astra_review/phase3/portfolio/portfolio_summary.json`
- `artifacts/astra_review/phase3/portfolio_terrain/leading_triples_terrain_scores.csv`
- `artifacts/astra_review/phase3/terrain/terrain_speed_summary.json`
- `artifacts/astra_review/phase3/numerical_panel/numerical_panel_summary.json`
- `artifacts/astra_review/phase4/figures/`
- `artifacts/astra_review/release/index.html`
- `artifacts/astra_review/astra_review_release.zip`
