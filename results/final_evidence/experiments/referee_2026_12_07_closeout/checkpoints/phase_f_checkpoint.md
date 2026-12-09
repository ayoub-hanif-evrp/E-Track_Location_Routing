# Phase F checkpoint — Exact-commit verification and final evidence freeze

State: **PASSED** / campaign eligible for **COMPLETE**  
Phase F content commit: `04e1d3c68bd3307fbbf04c6c455e63dd9390ef3f`  
Verified freeze SHA (both GHA green): `2e1ce419cbe17f446e33579c8a7fc81c2e1c5608`  
Parent Phase E HEAD: `8fe26b6b58fbfe36f947660a039d1f939e9fd8e5`

## F1 Final comprehensive validation — PASSED

- Local mirror (Windows, graph restored from pin): unit **477/7 skip allowlisted**; integration **3**; adversarial/closeout **48**; validators **n_failed=0** (V01–V16); smoke **passed** (HOS 46 + feasible representative I1).
- Restricted-infeasible retained via B3 review **39/39** (not re-solved in smoke).
- Commands/environment: `phase_f/f1/F1_VALIDATION_COMMANDS.md`, `F1_ENVIRONMENT.json`, `F1_SUMMARY.json`.
- Authoritative Linux suite: GHA full-reproducibility on `2e1ce41`.

## F2 Release integrity — PASSED

- Pin `multiroute-graph-v2` verified; ODbL attribution recorded; LICENSE/CITATION/DOI **not** invented.
- Manifest generate/verify separate; LF policy retained.
- Clean Linux checkout evidenced via GHA ubuntu (local WSL/Docker absent).
- Artifacts: `phase_f/f2/F2_RELEASE_INTEGRITY.md`, `F2_AVAILABILITY_INDEX.md`.

## F3 Exact public commit CI — PASSED

Exact SHA verified: `2e1ce419cbe17f446e33579c8a7fc81c2e1c5608`

| Workflow | Run | Conclusion |
|----------|-----|------------|
| Full reproducibility (required) | [48398767479](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48398767479) | success |
| Lightweight offline unit tests | [48398767429](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48398767429) | success |

Receipts: `phase_f/f3/F3_CI_RECEIPTS.md`.

## F4 Claim ledger + referee resolution — PASSED

- Explicit F4 dispositions on all claims; `CURRENT_FINITE_MODEL_OPTIMUM` unused (B4=0).
- Current report: `phase_f/f4/F4_TECHNICAL_VALIDATION_CLOSEOUT.md`; Step10 report marked historical.
- Scope distinctions: `F4_SCOPE_DISTINCTIONS.md`.

## F5 Researcher handover — PASSED

- `phase_f/f5/RESEARCHER_HANDOVER.md`; `paper/` diff vs `a198f0e` empty; stopping criteria recorded.

## Impact ledger

- `inventories/PHASE_F_IMPACT_LEDGER.csv`

## STOP

No further exploratory campaigns. Manuscript remains researcher-owned. Conditional empirical limitations retained with narrowed claims.
