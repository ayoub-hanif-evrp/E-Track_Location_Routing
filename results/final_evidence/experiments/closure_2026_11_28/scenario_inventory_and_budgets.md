# Closure 2026-11-28 — scenario inventory and solver budgets

**Baseline commit:** `70e7bfecb5906d76aaa3938586c686be48aa2097`

## Solver budgets (uniform)

| Parameter | Value |
|---|---|
| `max_seconds` | 600 (Stage C / ablation default) |
| `max_expansions` | 2×10⁶ |
| Energy quantum `q` | 2 kWh (new experiments) |
| Time step (new) | **2 min** after P0.1 HOS correction |
| Historical baseline | **5 min** panel (`R-T02` / primary 224) — labeled historical |
| Speed policy | `_patch_realistic_speed_policy` (adapt peak) via shared helper |
| Charging model | research taper unless constant-power counterfactual |

## Finite experiment inventory

| Package | Max new evaluations | Notes |
|---|---:|---|
| P0.2 Casa–Tangier witness | ~8 | Frozen replay + corrected ts=2/1 I2/I3 |
| P0.3 Rescreen / refined subset | matched reevals | Not full 224 unless budget remains |
| P1 refrigeration | 11 | If protocol incompatible |
| P1 battery counterfactual | 6 | If incompatible |
| P1 heavier payload gap fill | ≤5 | Complete 17-key authoritative set |
| P2 direction-blind | ≤56 (+≤8 clarifying) | I1/I2 × 2 veh × 14 OD × SOC 80% |
| P3 payload envelope | ≤64 | 4 OD × 2 veh × {10,15}t × {50,80}% × {I0,install} |
| P3 SOC brackets | ≤24 | Southern corridors |

## Escalation

- `LIMIT_REACHED` retained as unresolved (not infeasible).
- Independent packages continue if one stalls.
- Negative findings preserved.
