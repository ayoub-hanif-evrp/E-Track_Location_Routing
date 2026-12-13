# Residual scientific verification evidence report

**Audited baseline:** `2740a7e`  
**Residual branch:** `research/pv-residual-verification`  
**Generated:** 2026-12-13T22:57:36.845270+00:00  
**Residual tip (green Linux CI):** `8c84796`  
**Release manifest commit:** `8c84796` (generated from science tip `91e1581`)

## Scope discipline

Preserved Path A, MRLS, physical models, production protocol and manuscript (`paper/` untouched).
No methodology redesign. Negatives preserved. No fabricated digests/termination stats.

## Item outcomes

| # | Item | Outcome |
|---|---|---|
| 1–2 | G1 provenance repair | 39/39 provenance-complete residual certificates (digests + termination + expansions) |
| 3 | Unlock certificates | 7/7 paired with auth+replay+HOS+delta-site charge; 0/7 physical digests equal |
| 4 | Fail-closed witness | Missing actions / missing verified_feasible_witness never certify; no hos_ok default True |
| 5 | Coverage bounds | F=97, N=39, U=0 from unique records |
| 6 | Terrain matrix | Fixed-itinerary = STEP6 cross-profile replay; reopt kept separate |
| 7 | Thermal | Reuse R-T17/R-T43b; no forced refrigeration feasibility reversal |
| 8 | Independent energy | Flat road-load physics executed; FASTSim UNAVAILABLE; production energy model unmodified |
| 9 | Simplified models / math | Ablation reused; method/dominance notes copied; HOS-off primary not forced |
| 10 | Adversarial validators | `tests/unit/test_pv_residual_verification.py` |
| 11 | Ledger / handover sync | Residual CLAIM_TO_EVIDENCE_SUCCESSOR + this report |

## Budget

- Original PV G1: 39
- Residual G1 repair solves: 39
- Residual other packages: 0 new solves
- Cap remaining: 41 of 119

## Remaining limitations (not resolved)

1. Residual G1 is **frozen current-protocol** re-solve with complete provenance, not historical same-input R4 identity recovery.
2. Physical digests may differ across prepare eras for unlock pairs; qualified when unequal.
3. Pavement-validated grade still unresolved.
4. FASTSim / Level A telemetry still unavailable.
5. Cool refrigeration remains non-reversing; not a calibrated TRU claim.
6. INFEASIBLE ≠ physical impossibility / dual certificate.
7. Reports documenting unresolved status are **not** scientific resolution.

## Successful reproducibility workflows

See `g8_integrity/REPRODUCTION_COMMANDS.md`. Primary checkable artifacts under
`results/final_evidence/experiments/publication_validation_2026_12_13/residual_2026_12_13/`.
