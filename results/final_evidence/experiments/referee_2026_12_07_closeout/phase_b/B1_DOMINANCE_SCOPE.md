# B1 — Conservative dominance scope (closeout 2026-12-07)

## Production default

- `solve_mrls(..., use_dominance=True, compare_energy=False, diagnostic_mode=False)`
- Same `(node, t)` labels only.
- Energies must be **equal** (tractor and trailer).
- Weakly better in: cost, charge opportunity (`can_charge`), continuous-drive clock, daily-drive clock, stationary accumulation; at least one strict improvement.
- Exact state+cost deduplication always applies (safe under complete `label_state_key`).

## Explicitly out of production

- Energy-monotone pruning (`compare_energy=True`) requires `diagnostic_mode=True`.
- Without that flag, `solve_mrls` raises `ValueError`.
- Unsound under charge quantum/headroom, SOC taper, regeneration interactions.

## Reference state identity

`Label` / `label_state_key`: node, time, E_truck, E_trailer, can_charge, drive_since_break_steps, daily_drive_steps, stationary_accum_steps.
