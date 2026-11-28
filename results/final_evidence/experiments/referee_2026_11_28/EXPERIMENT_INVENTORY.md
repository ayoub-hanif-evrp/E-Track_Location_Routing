# Referee major-revision campaign — experiment inventory

**Baseline HEAD:** `d63bcbfb12a3075d2e64de3abc756531e6045c44`  
**Evidence root:** `results/final_evidence/`  
**New work root:** `results/final_evidence/experiments/referee_2026_11_28/`  
**Historical closure (immutable labels):** `experiments/closure_2026_11_28/` — withdraw invalid treatments; do not overwrite silently.

## Stopping / escalation rules

| Family | Max new solves | Escalation | Stop |
|---|---:|---|---|
| P0.1 direction-blind matched | ≤48 + ≤8 clarifying | 120s/500k → 600s/2M central only | Positive control must change access |
| P0.2 refrigeration rebuild | ≤12 | same | Warm positive-load energy difference required |
| P0.3 LIMIT/witness | ≤12 central | 120→600→1200s / 0.5→2→5M | Keep peripheral LIMIT |
| P0.4 HOS clock compare | ≤12 | — | Disposition if unproven |
| P1 weather/DEM | ≤12 paired | — | Sparse pilot if data fail |
| P2 charging/thermal/uncertainty | ≤12 + ≤16 | — | No outcome-tuned envelopes |
| P3 primary panel | ≤224 | decisive only | Matched subset + bounds if budget fails |

## Metrics (predeclared)

- Feasibility: OPTIMAL / verified witness / discrete-infeasible / LIMIT / audit-failed / not-evaluated (never collapse LIMIT→INF)
- Effective installed station keys after clone+mask
- Energy components (traction/aux/refrig/regen/charge), physical vs discrete HOS clocks
- Paired coverage unlocks only when treatment actually differs

## Priority order

P0.1 → P0.2 → P0.3 → P0.4 → P1 → P2 → P3 → P4 → P5. No manuscript.
