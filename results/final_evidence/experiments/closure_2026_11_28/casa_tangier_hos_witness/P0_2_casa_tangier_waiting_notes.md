# P0.2 — Casablanca–Tangier HOS waiting interpretation

## Corrected HOS discrete policy

- Continuous/daily driving steps: `floor(minutes / ts)`.
- Qualifying break steps: `ceil(45 / ts)` (ts=2 → 23 steps = 46 min).
- Historical ts=2 WAIT of 34 min (17×2) under `round` was **not** a 45-min
  qualifying break; prior notes that waiting was “mostly physically required”
  are **withdrawn**.

## Frozen itinerary witness (WAIT removed)

For I2 and I3 @ 80% SOC (eActros), physical drive ≈ **266.15 min < 270**:

| Check | With WAIT | WAIT stripped |
|---|---|---|
| Physical continuous replay | OK | OK |
| Physical 45-min schedule audit | OK | OK |
| Discrete step replay | OK | FAIL (expected: discrete CHARGE/WAIT step counts no longer match solver lattice) |

**Finding:** A WAIT-stripped frozen DRIVE+CHARGE itinerary remains a **physical
schedule witness** under the modeled 45-min wall-clock break rule because total
continuous driving never reaches 270 min. Coarse-grid search still inserts
CHARGE(10)+WAIT(35/36) under discrete HOS-in-search; that does **not** prove
legally or physically mandatory waiting. Discrete-search optimality and the
physical witness are distinct.

## Search under corrected rounding

| ts | I2 / I3 status | wait_min | note |
|---:|---|---:|---|
| 2 | OPTIMAL | 36 | ceil break → 23 steps; search still pads with WAIT |
| 1 | LIMIT_REACHED | — | unresolved (budget), not model-infeasible |

## Duty window note

Single-duty missions assume departure immediately after daily rest.
Under a 12 h daily-rest framing, available duty is not the 20 h search horizon.
This study does not implement full multi-day HOS certification.
