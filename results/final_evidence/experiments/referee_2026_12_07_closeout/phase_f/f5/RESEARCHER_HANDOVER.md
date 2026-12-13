# Researcher handover (Phase F5)

**Prior residual scientific tip (green CI):** `7b62917bdb3169f40acbbb3aacc1f5b644994ae2`.  
**Packaging freeze tip (green CI):** `efc6008e965ffb0ffe3fb68717ceb8e4734ef705`.  
**Reviewed baseline:** `a198f0e87f5e613e612de17729864fd3242107e8`.  
**Manuscript:** not authored here; `paper/` untouched.

### Packaging corrections (post-review)

- Authoritative payload envelope `R-T28c` (2 LIMIT→OPTIMAL; 1 unresolved LIMIT).
- R4 identity: 39/39 qualified incomplete-identity preserve (terrain/weather digests absent).
- Registry regenerated with residual B2/B3/C4/R4/payload paths and refreshed hashes.
- Validators V17–V23 strengthened against underlying records.

## CI links

Exact packaging SHA receipts on `efc6008`:

| Workflow | Run URL | Status |
|---|---|---|
| Full reproducibility @ `efc6008` | `https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49039462116` | success |
| Lightweight offline tests @ `efc6008` | `https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49039462142` | success |

Prior residual tip `7b62917`:

| Workflow | Run URL | Status |
|---|---|---|
| Full reproducibility @ `7b62917` | `https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49004065729` | success |
| Lightweight offline tests @ `7b62917` | `https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49004065518` | success |

Prior freeze receipts:

| Workflow | Run URL | Status |
|---|---|---|
| Full reproducibility @ `2e1ce419cbe17f446e33579c8a7fc81c2e1c5608` | `https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48398767479` | success |
| Lightweight offline tests @ `2e1ce419cbe17f446e33579c8a7fc81c2e1c5608` | `https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48398767429` | success |

Last green Phase E exact HEAD (`ae2445b`):

| Workflow | Run |
|---|---|
| Full | https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48367078535 |
| Light | https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48367078717 |

Phase A first green (`ad5ee0d`): full `47924002466`, light `47924002477`.

## Method changes A–E (summary)

| Phase | Change |
|---|---|
| A | Published `multiroute-graph-v2` matching pin; both CI modes; fail-closed terrain/weather provenance; safe reuse; V16 + adversarial cache tests |
| B | `compare_energy` diagnostic-only (B1); nonlinear oracle 38/38 with T13 binding taper (B2 residual); declared-infra + independent HOS clocks 97/97 (B3 residual); `optimality_proven_current=0` (B4) |
| Residual | T11 replay fixed; AGREE requires arrival+replay; C4 fail-closed; R4 39/39 physical-identity preserve; validators V17–V21; figures D1/D2/D3/R4/R6/R8 regenerated |
| C | Agadir first-failure localization (C1); pavement grade unresolved (C2); adaptive-climb diagnostic only (C3); matched terrain bounds corrected (C4); bounded exposure expansion (C5) |
| D | Conservative init `E_init=236` vs legacy 238 (D1); equal-dispatchable battery control (D2); cost superiority WITHDRAWN (D3); provenance/limitations audit (D4) |
| E | Table successor map + dynamic recount (E1); principal figures R6–R8 remapped (E2); actual visual inspection (E3) |

## Coverage / certificates / terrain / reserve / math

- **Coverage (R-T37 / E1):** 224 rows, 136 keys, 14 ODs; served 166/97; infeasible 58/39; nesting 0. Ladder (served ODs/14): eActros 80% 11/12/13/14; stressed 9/11/12/13; Volvo 80% 9/10/11/11; stressed 7/7/8/8.
- **Certificates (B3/B4):** 97/97 `verified_feasible_witness`; `optimality_proven_current=0`. Step8 station-auth historical.
- **Terrain (C1/C4/C2):** Agadir first-failure arcs `4cdd…` / `de460…` (`peak_motor_power_exceeded`). Matched MA30/MA90 on 20 keys: both 3, MA90-only 2, neither 15; three-profile intersection 3. Road-grade validation unresolved.
- **Reserve / rounding:** 15% first-failure retained (C09). Volvo 50% floor-236 (D1) not mixed into legacy_round panel. Margins: 10 / 11 / 76 unique keys in `<2` / `2–<5` / `≥5` pp.
- **Math (B1/B2 + Step2/3):** Dominance gated; nonlinear oracle 36/36 agree; HOS oracle suite retained.

## Principal figures / tables

Prioritize closeout **R6** (Agadir mechanism), **R7** (matched terrain), **R8** (mathematical verification), plus dataset **D\*** groups per `phase_e/e2/E2_FIGURE_GROUP_STATUS.csv`. Visual log: `phase_e/e3/`. Canonical panel R-T37; margins R-T44; claim ledger / F4 report.

## Remaining empirical limitations

Constructed ODs; hypothetical sites; restricted finite model; DEM terrain without pavement validation; steady respiration TRU; limited weather (no hourly reopt); no matched field calibration; no queues/fleet/global placement; LICENSE/CITATION/DOI unauthorized; final F SHA CI green on 2e1ce41.

## Clean reproduction commands

```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements-lock.txt
pip install -e ".[dev,dem,extract]"
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --url "https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/download/multiroute-graph-v2/multiroute_graph.zip"
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --check-only
python scripts/final_evidence/validate_final_evidence.py
python scripts/final_evidence/smoke_reproduce.py
python scripts/final_evidence/verify_release_manifest.py --git
pytest -q -m "not integration"
pytest -q -m integration
pytest -q tests/unit/test_final_validators_negative.py tests/unit/test_multiroute_graph_restore.py
```

Do **not** run `stepwise_step9_margins_and_figures.py inspect|all` (overwrites visual review).

## STOP

**STOP after final checkpoint and handover.** No more exploratory campaigns, no manuscript edits, no additional geography, no new algorithm, no publication claims beyond verified scope. Fill `2e1ce419cbe17f446e33579c8a7fc81c2e1c5608` / CI placeholders only after F1–F3 succeed on one public commit. Ask the researcher only for the next authorized phase or a concrete blocker.
