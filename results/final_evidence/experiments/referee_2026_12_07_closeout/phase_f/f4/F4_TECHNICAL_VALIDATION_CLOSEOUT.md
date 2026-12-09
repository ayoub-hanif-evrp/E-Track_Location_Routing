# F4 Technical validation closeout (current)

**Status:** DRAFTED at tip `8fe26b6` (Phase E complete). Campaign **COMPLETE** remains blocked until F1–F3 exact-final SHA gates pass.  
**Date:** 2026-12-09  
**Supersedes (historical):** `results/final_evidence/FINAL_TECHNICAL_VALIDATION_REPORT.md` (Step 10, PARTIAL).  
**Companions:** `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FINAL_REFEREE_RESOLUTION_MATRIX.csv`, `FINAL_RESEARCH_EVIDENCE_INDEX.md`, `FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`, `phase_f/f4/F4_SCOPE_DISTINCTIONS.md`, `phase_f/f4/F4_SUMMARY.json`.

This report is **not** a manuscript. `paper/` is non-authoritative and untouched by this campaign.

## 1. Classification schema (F4)

| Disposition | Meaning in this closeout |
|---|---|
| `SUPPORTED_WITHIN_RESTRICTED_MODEL` | Holds under the implemented finite restricted action/energy/time model |
| `VERIFIED_PHYSICAL_WITNESS` | Independent declared-infra continuous/discrete replay certifies a feasible witness |
| `CURRENT_FINITE_MODEL_OPTIMUM` | Fresh solve under corrected method proves optimality on identical effective inputs |
| `CONDITIONAL_SENSITIVITY` | Result depends on declared terrain/weather/policy/pack assumptions |
| `WITHDRAWN` | Not an active claim (invalid, out of scope, or corrected away) |
| `UNRESOLVED` | Required empirical/validation evidence unavailable after search |

**Critical:** `CURRENT_FINITE_MODEL_OPTIMUM` is **not** used for any of the 28 ledger rows. Phase B4 recorded `optimality_proven_current=0` for all 97 served keys; historical panel `OPTIMAL` labels are witness/history, not current optima.

## 2. What changed vs Step 10 (Phases A–E)

| Theme | Survived | Changed / corrected | Withdrawn / unresolved |
|---|---|---|---|
| Coverage 224/136/166/97 | Dynamic E1 recount confirms | Nested ladder unchanged | Not national coverage |
| Served certificates | 97 witnesses | B3 declared-infra auth replaces circular Step8 station-auth | No current optima |
| Infeasible 39 | Retained | Scoped as restricted_discrete_infeasible | Not physical impossibility |
| Terrain Agadir | Mechanism localized (C1) | C08 bounds corrected (C4: 3 both / 2 MA90-only / 15 neither) | C2 pavement grade UNRESOLVED |
| Settat vs Benguerir | Unlock/loss under floor-236 | D1 conservative init; D3 cost superiority WITHDRAWN | No CAPEX ranking |
| Battery CF | Step7 + D2 equal-dispatchable | D2 equalizes discrete 332 kWh | Not brand ranking |
| CI / graph pin | — | Phase A v2 pin + green remote CI | Final F SHA still pending |
| Math verification | Step2/3 | B1 diagnostic gate; B2 nonlinear 36/36 | Finite instances only |

## 3. Three verification layers (unchanged separation)

1. **Software verification** — unit/integration, HOS oracle, B2 nonlinear fixtures, dominance gates, adversarial negatives. Green tests ≠ physical validation.
2. **Scientific verification** — E1 recount from R-T37, B3 declared-infra certificates, C4 matched terrain, D1–D3 policy scopes, figure concordance (E2/E3).
3. **Byte integrity** — multiroute-graph-v2 pin, release manifest read-only verify, GHA ubuntu restore+verify on Phase A/E SHAs. Final F3 SHA still `FINAL_SHA_PENDING`.

## 4. Central counts (current)

- Panel: **224** rows / **136** keys / **14** ODs; served **166** rows / **97** keys; infeasible **58** / **39** (`E1_COVERAGE_RECOUNTS.json`).
- Coverage ladder (served ODs / 14): eActros common-80 **11/12/13/14**; stressed **9/11/12/13**; Volvo common-80 **9/10/11/11**; stressed **7/7/8/8**; nesting regressions **0**.
- B3: `verified_feasible_witness=97`, `optimality_proven_current=0`.
- C4 MA30/MA90: denominator **20**; both **3**; MA90-only **2**; neither **15**; three-profile intersection **3**.
- Margins (unique served keys): **10** / **11** / **76** in `<2` / `2–<5` / `≥5` pp bins (R-T44).
- D1: 18/18 conservative solves at `E_init=236`; 1 served under floor.
- D2: 4/4 OPTIMAL under equal discrete dispatchable 332 (I2) — sensitivity cells only.
- D3: `optimality_reopts_launched=0`; cost = feasible witness only.

## 5. Terrain sensitivity (prominent)

Agadir directions fail with `peak_motor_power_exceeded` on first-failure arcs `4cdd…` (casa_agadir; parent slice) and `de460…` (agadir_casa) under MA30 and MA90 (C1). C2 classifies pavement grade as `unresolved_real_road_grade_modeled_terrain_sensitivity`. Adaptive climb (C3) is diagnostic only (`production_adapt_flag=false`). These are **CONDITIONAL_SENSITIVITY** / **UNRESOLVED**, not validated physical impossibilities.

## 6. Step 10 PARTIAL → closeout evidence

| Step10 ID | Step10 | Closeout update |
|---|---|---|
| S10-01 | PARTIAL (no remote CI; v1 pin mismatch) | **SUPERSEDED_CLOSEOUT_PASSED** — v2 pin; Phase A/E full+light CI green (see matrix) |
| S10-02 | PARTIAL (Windows only) | **SUPERSEDED_CLOSEOUT_PASSED** — Linux via GHA ubuntu |
| S10-03 | PARTIAL (DEM/weather digest gap) | **SUPERSEDED_CLOSEOUT_PASSED** — A3 provenance + V16 + cache adversarial |
| S10-05 | PARTIAL (no Linux checkout) | **SUPERSEDED_CLOSEOUT_PARTIAL** — GHA ubuntu + manifest; final F SHA still pending |
| S10-06 | PASSED (old schema) | **PASSED_CLOSEOUT_UPDATED** — F4 explicit schema |

## 7. Explicit limitations (retained)

See `F4_SCOPE_DISTINCTIONS.md`. In short: constructed ODs; hypothetical sites; restricted finite model; DEM terrain; steady respiration TRU; limited weather; no field calibration; no queues/fleet/placement campaign; no LICENSE/CITATION/DOI without authorization.

## 8. Principal figures (Phase E)

Current scientific remaps: **R6** Agadir mechanism (C1), **R7** matched terrain (C4), **R8** mathematical verification (B). Dataset **D\*** groups reused/regenerated per `E2_FIGURE_GROUP_STATUS.csv`. Visual inspection: `phase_e/e3/`.

## 9. STOP / next gate

F4/F5 drafts do **not** complete Phase F. F1 comprehensive validation, F2 release integrity, and F3 exact-final public CI on one SHA remain mandatory before `COMPLETE`.
