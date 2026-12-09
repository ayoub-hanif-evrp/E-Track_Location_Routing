# Phase F checkpoint — Exact-commit verification and final evidence freeze

State: **PASSED** (content complete; CI annotation pending on packaging SHA)  
Phase F content commit: `04e1d3c68bd3307fbbf04c6c455e63dd9390ef3f`  
Parent Phase E HEAD: `8fe26b6b58fbfe36f947660a039d1f939e9fd8e5`

## F1 Final comprehensive validation — PASSED

- Local mirror (Windows, graph restored from pin): unit **477/7 skip allowlisted**; integration **3**; adversarial/closeout **48**; validators **n_failed=0** (V01–V16); smoke **passed** (HOS 46 + feasible representative I1).
- Restricted-infeasible retained via B3 review **39/39** (not re-solved in smoke).
- Commands/environment: `phase_f/f1/F1_VALIDATION_COMMANDS.md`, `F1_ENVIRONMENT.json`, `F1_SUMMARY.json`.
- Authoritative Linux suite: GHA full-reproducibility on exact final SHA (F3).

## F2 Release integrity — PASSED

- Pin `multiroute-graph-v2` verified; ODbL attribution recorded; LICENSE/CITATION/DOI **not** invented.
- Manifest generate/verify separate; LF policy retained.
- Clean Linux checkout evidenced via GHA ubuntu (local WSL/Docker absent).
- Artifacts: `phase_f/f2/F2_RELEASE_INTEGRITY.md`, `F2_AVAILABILITY_INDEX.md`.

## F3 Exact public commit CI — PENDING → annotate after green runs

- Both workflows must succeed on the exact final public SHA; receipts under `phase_f/f3/`.

## F4 Claim ledger + referee resolution — PASSED

- Explicit F4 dispositions on all claims; `CURRENT_FINITE_MODEL_OPTIMUM` unused (B4=0).
- Current report: `phase_f/f4/F4_TECHNICAL_VALIDATION_CLOSEOUT.md`; Step10 report marked historical.
- Scope distinctions: `F4_SCOPE_DISTINCTIONS.md`.

## F5 Researcher handover — PASSED

- `phase_f/f5/RESEARCHER_HANDOVER.md`; `paper/` diff vs `a198f0e` empty; stopping criteria recorded.
- Final SHA/CI links filled after F3.

## Impact ledger

- `inventories/PHASE_F_IMPACT_LEDGER.csv`

## STOP

No further campaigns after final CI annotation. Manuscript remains researcher-owned.
