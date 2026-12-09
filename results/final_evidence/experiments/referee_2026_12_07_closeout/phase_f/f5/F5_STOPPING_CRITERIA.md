# F5 stopping criteria vs Acceptance F

Source: `prompts/2026-12-07_final_referee_closeout_stepwise.md` Phase F Acceptance / F5.  
Draft tip: `8fe26b6`. Final SHA: `FINAL_SHA_PENDING`.

| # | Acceptance F criterion | Status at F4/F5 draft | Evidence / note |
|---|---|---|---|
| 1 | No mandatory scientific requirement unresolved in authoritative claims | **MET for A–E science** | Claim ledger F4 schema; critical method defects closed (A–E) |
| 2 | No mandatory reproducibility requirement unresolved | **OPEN** | F1 suite + F2 clean Linux checkout + F3 exact-SHA CI still pending |
| 3 | Manuscript owned by researcher; campaign does not edit `paper/` | **MET** | `paper_diff_vs_a198f0e.txt` empty vs `a198f0e` |
| 4 | A–F mandatory acceptance gates evidenced | **PARTIAL** | A–E PASSED; F1–F3 NOT_STARTED; F4/F5 DRAFTED |
| 5 | No critical scientific defect open in authoritative claims | **MET** | B4 no stale optima; D3 cost withdrawal; C08 corrected; C2 residual is conditional/unresolved sensitivity |
| 6 | Exact final SHA: full + lightweight CI + manifest pass | **OPEN** | Placeholders in `RESEARCHER_HANDOVER.md`; Phase E green on `ae2445b` is not final F |
| 7 | Every principal figure/table has correct evidence + actual inspection | **MET (E2/E3)** | R6–R8 remapped; E3 visual log; D*/R* status in E2 |
| 8 | Conditional unavailable field measurements only with search + narrowed claims | **MET** | C2/D4 search logs; C25/C27/C28 UNRESOLVED; claims narrowed |
| 9 | Unapproved release / failed test / unresolved identity / invalid certificate ⇒ BLOCKED/PARTIAL | **ACTIVE RULE** | Do not mark COMPLETE while F1–F3 open |
| 10 | No promise of perfect physical validation or journal acceptance | **MET** | Scope distinctions + handover limitations |
| 11 | STOP after final checkpoint/handover; no further campaigns | **STOP NOTICE ISSUED** | See handover; await researcher for F1–F3 authorization / final SHA |

## Eligible for `COMPLETE`?

**NO** — F1, F2, and F3 remain mandatory. F4/F5 drafts alone do not freeze the campaign.

## Checklist actions remaining

- [ ] F1: locked suites, nonlinear fixtures, validators, negatives, restore, smoke, figure/table validation recorded under `phase_f/f1/`
- [ ] F2: release integrity + Linux clean-checkout record for freeze SHA under `phase_f/f2/`
- [ ] F3: both workflows green on **same** `FINAL_SHA`; URLs recorded under `phase_f/f3/`
- [ ] Replace `FINAL_SHA_PENDING` / `CI_*_URL_PENDING` in handover
- [ ] Researcher authorization before LICENSE/CITATION/DOI
- [ ] Phase F checkpoint + STOP
