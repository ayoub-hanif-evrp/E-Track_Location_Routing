# Final researcher handover — publication validation 2026-12-13

**Branch:** `research/targeted-publication-validation`  
**Campaign tip (green Linux CI):** `137cde9075ec8f364c69f9a7adbe2981225947cb`  
**Baseline compared:** `33dd879e8a8479bd96ac89aa5bef1912387b4730` (`main`)  
**Preservation:** Path A formulation, MRLS, physical models and production protocol were **not** changed. `paper/` was **not** edited. No merge to `main`.

This campaign strengthens evidence and claim discipline. It does **not** make the study field-validated or submission-ready by itself.

## Implemented changes (code)

| Item | Role |
|---|---|
| `scripts/final_evidence/run_pv_g0_g2_inventories.py` | Design recount, unlocks, direction/SOC pairs, negative inventory |
| `scripts/final_evidence/run_pv_g1_negative_recert.py` | Fresh negative solves under frozen current protocol |
| `scripts/final_evidence/run_pv_g1_g2_paired_unlocks_and_bounds.py` | Pair G1 negatives with B3 positives; coverage bounds |
| `scripts/final_evidence/run_pv_g3_speed_terrain_audit.py` | Speed/grade identity; pavement unresolved |
| `scripts/final_evidence/run_pv_g4_thermal_prior_map.py` | Thermal reuse map |
| `scripts/final_evidence/run_pv_complete_remaining.py` | Remaining G2–G8 artifacts from reuse |
| `scripts/final_evidence/run_pv_g7_publication_exhibits.py` | Manuscript-ready figures (outside `paper/`) |
| `tests/unit/test_pv_publication_validation.py` | Derived-count and LIMIT-semantics tests |

## Experiments executed

| Package | Solver invocations | Outcome |
|---|---:|---|
| G1 negative recertification | **39** | All `INFEASIBLE` → `current_restricted_infeasible`. No LIMIT. No new feasible recoveries. No escalations. |
| Sentinels / terrain / thermal / grid | **0 new** | Reused R-T10, R-T11, R-T17, R-T43b, C3–C5, B2, HOS 142, D1 |
| **Total new solves** | **39 / 119 cap** | |

Wall times are in `RUN_BUDGET_ACCOUNTING.csv`.

## Before vs after (scientific)

| Item | Before (`33dd879`) | After (this campaign) |
|---|---|---|
| 39 negatives | Historical qualified; 0 full identity | **39 current restricted-infeasible** on frozen current protocol (still not historical same-input recert) |
| Unlocks | Historical ladder only | **7/7 paired** current negative + B3 positive |
| Coverage bounds on 136 keys | Implicit 97 served + 39 historical | **F=97, N=39, U=0 → [97/136, 97/136]** within declared model |
| Terrain | C4 16/4/3; pavement unresolved | Unchanged science; explicit `UNRESOLVED_PAVEMENT_GRADE` |
| Refrigeration | Cool TRU ~0.3/0.8 kWh | Confirmed **no cool feasibility reversal** on R-T17 eActros pairs |
| External validation | Weak | Levels **A/B unavailable**; C plausibility only |
| B2 / B3 / HOS | 38/38; 97/97; 111 AGREE | Unchanged (reused) |

## Mathematical / physical validation findings

- Conservative energy-equality dominance remains the production rule; energy-monotone dominance stays unsafe (B2 T13 taper; quantum headroom).
- G1 INFEASIBLE is **restricted-model absence** under current conservative search, **not** physical impossibility and **not** a dual/lower-bound proof on every instance.
- Speed identity: C3 `production_adapt_flag=false` vs `prepare_mission(speed_patch=True)` is documented; **no silent production change**.
- Peak motor power on arcs `4cdd8ccfa29a6839` and `de460fd517a844be` remains a **modeled DEM sensitivity**.
- Refrigeration on the primary panel: enabled, **0 W respiration**; cool controlled TRU energy is small and does not reverse status.

## Claims now defensible (narrow)

1. **Verified feasible witnesses:** 97/97 B3 (declared infra + replay + independent HOS clocks). Not current finite-model optima (0/97).
2. **Current restricted infeasibility:** 39/39 G1 INFEASIBLE on the frozen current protocol.
3. **Nested infrastructure ladder** (two estimands): 36/40/44/46 of 56 rows; 20/24/26/27 of 34 keys; 7 unlocks; 0 regressions.
4. **Necessary charger within the declared model:** 7 paired unlocks (Benguerir CA, Larache RT, Benguerir AC as specified historically).
5. **Matched directional 80% SOC asymmetry** persists for Casablanca–Agadir and eActros Casablanca–Tangier; some other pairs are binary-symmetric at common SOC.
6. **Software verification:** B2 38/38; HOS oracle 111 AGREE / 29 MRLS-on LIMIT carryover.

## Claims that remain not defensible

- Real-road impossibility; pavement-validated grade; field energy calibration; FASTSim cross-check (not run).
- National coverage, freight-flow probabilities, global placement/CAPEX optimality.
- Refrigeration as a demonstrated feasibility driver on the primary cool panel.
- Legal Moroccan HOS compliance; certified public HGV charging at ADM aires.
- Historical R4 same-input identity (terrain/weather digests still missing).

## Remaining limitations / researcher-side actions

1. Acquire surveyed pavement / ADM alignment if stronger terrain claims are required.
2. Optional FASTSim pin + matched cycles (Level B) — not done.
3. Optional measured BEV/TRU telemetry (Level A) — not in repo.
4. Authorize any production default change (e.g. conservative init, speed flag) before broad rerun.
5. Write the manuscript from PV exhibits + correction map; do not copy stale `paper/` numbers blindly.
6. Linux CI on exact tip `137cde9` is green (software reproducibility only, not physical validation):
   - Full: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49155710816
   - Light: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49155710822

## Publication-ready files (outside `paper/`)

- `figures/PV_Fig_infra_ladder.{png,pdf}`
- `figures/PV_Fig_direction_matched_I3.{png,pdf}`
- `figures/PV_Fig_dispatch_soc_paired.{png,pdf}`
- `figures/PV_Fig_reserve_margins.{png,pdf}`
- `g7_synthesis/MANUSCRIPT_CORRECTION_MAP.md`
- `g7_synthesis/CLAIM_TO_EVIDENCE_SUCCESSOR.csv`
- `g7_synthesis/PUBLICATION_RESULTS_REPORT.md`

## Reproducibility

Local: G1 39/39 executed; inventory/pairing/exhibits scripts; `tests/unit/test_pv_publication_validation.py`.  
`python scripts/final_evidence/validate_final_evidence.py` still audits the frozen main evidence tree (V01–V23), which this campaign does not replace.

**STOP.** No further research expansion. No merge to `main` without authorization.


---


---


---

## Residual verification (post-audit `8c84796`)

See `residual_2026_12_13/RESIDUAL_EVIDENCE_REPORT.md`.

- Branch: `research/pv-residual-verification` tip **`8c84796`** (audited baseline `2740a7e`)
- G1 provenance-complete: **39/39**
- Unlocks paired (auth+replay+HOS+delta charge): **7/7** (digest-equal **0/7**, qualified)
- Bounds from unique records: F=97, N=39, U=0
- Terrain fixed-itinerary matrix corrected to STEP6 replay (reopt separate)
- Independent flat-road energy physics executed; FASTSim still UNAVAILABLE
- Fail-open `hos_ok` default removed from residual/G1 witness paths
- Adversarial residual validators added
- New residual solves: **39** (overall 78/119; residual accounting in `RUN_BUDGET_ACCOUNTING_SUMMARY.csv`)
- Linux CI green (software reproducibility only):
  - Full: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49176821715
  - Light: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/49176821735

Unresolved items above remain unresolved; this residual campaign stops after authorized corrections.
