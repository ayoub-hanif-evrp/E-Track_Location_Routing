# Residual verification corrections (post-635c08c audit)

Scope: focused acceptance fixes only. No new campaign, no `paper/` edits, no
coverage inflation.

| ID | Correction | Status |
|---|---|---|
| R1 | T11 replay + B2 AGREE requires status/objective/arrival/replay; LIMIT ≠ AGREE | DONE — T11 replay True; 38/38 AGREE |
| R2 | Binding nonlinear charging fixture (taper changes duration) | DONE — T13 arr=11 vs T13b arr=7 |
| R3 | B3 independent HOS clocks (no getattr default True) + adversarial tests | DONE — 97/97 hos_audit_ok; clocks persisted |
| R4 | 39 infeasibility identity audit | DONE — 39/39 preserve (physical match; code-hash drift only) |
| R5 | C4 fail-closed infra match | DONE — fully_matched=16, missing=4, intersection=3 |
| R6 | Validators consume B2/B3/C4/D1 (+V17–V21) | DONE — validate_final_evidence n_failed=0 |
| R7 | Stale figures (D1/D2/D3/R4/R6/R8) | DONE — E2 regenerated; catalog hashes refreshed; E3 PASSED |
| R8 | Sync index/report/handover + commit/push/CI | LOCAL DONE — tip `2f7d86b` on `residual/dec9-verification-corrections`; push to origin/main blocked pending approval UI |

## Key numbers

- B2: `n_cases=38`, `n_agree=38`, `t13_binding_taper={t13:11,t13b:7}`
- B3: 97/97 verified; `n_hos_audit_ok_current=97`; max continuous drive 265.6 min
- R4: `n_preserve=39`, `n_rerun_or_quarantine=0`
- C4 product B: fully matched three-profile 16; robust intersection 3; stored missing 4
- Validators: V01–V21 pass (catalog hash-fresh; B3 authoritative)
