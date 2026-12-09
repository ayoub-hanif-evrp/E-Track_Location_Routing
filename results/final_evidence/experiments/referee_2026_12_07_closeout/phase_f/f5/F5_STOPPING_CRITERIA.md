# F5 stopping criteria vs Acceptance F

Source: `prompts/2026-12-07_final_referee_closeout_stepwise.md` Phase F Acceptance / F5.  
Residual tip: post-635c08c residual R1–R8. Final SHA: filled after residual commit + green CI.

| # | Acceptance F criterion | Status | Evidence / note |
|---|---|---|---|
| 1 | No mandatory scientific requirement unresolved in authoritative claims | **MET** | A–E + residual R1–R7; B3 HOS clocks; B2 binding taper |
| 2 | No mandatory reproducibility requirement unresolved | **PENDING exact SHA CI** | Prior freeze green; residual commit must re-verify both workflows |
| 3 | Manuscript owned by researcher; campaign does not edit `paper/` | **MET** | `paper/` untouched |
| 4 | A–F mandatory acceptance gates evidenced | **MET pending residual CI** | Residual corrections closed scientific gaps from Dec-9 audit |
| 5 | No critical scientific defect open in authoritative claims | **MET** | T11/T13 repaired; HOS not getattr-default; C4 fail-closed |
| 6 | Exact final SHA: full + lightweight CI + manifest pass | **PENDING** | Record URLs after residual push |
| 7 | Every principal figure/table has correct evidence + actual inspection | **MET** | D1/D2/D3/R4/R6/R8 regenerated; E3 PASSED |
| 8 | Conditional unavailable field measurements only with search + narrowed claims | **MET** | Unchanged |
| 9 | Unapproved release / failed test / unresolved identity / invalid certificate ⇒ BLOCKED/PARTIAL | **ACTIVE RULE** | R4 preserved 39 physical-compatible infeas certificates |
| 10 | No promise of perfect physical validation or journal acceptance | **MET** | Unchanged |
| 11 | STOP after residual corrections; no further campaigns | **STOP AFTER CI** | No exploratory campaign |

## Eligible for `COMPLETE`?

**YES after both workflows succeed on the residual commit SHA.**

## Checklist actions remaining

- [x] Residual R1–R7 scientific corrections
- [ ] Residual commit + release manifest
- [ ] Both workflows green on exact residual SHA; URLs in handover
- [ ] Researcher authorization before LICENSE/CITATION/DOI
- [ ] STOP
