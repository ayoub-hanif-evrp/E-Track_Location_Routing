# P3 — Matched corrected primary subset

## Design

- Protocol: `PROTOCOL_FREEZE.md` (ts=2, q=2, taper on, speed patch, refrig before prepare).
- Cells: 2 vehicles × 2 SOC (50/80%) × 4 infra (I0–I3) × 4 ODs = **64**.
- ODs: `casa_agadir`, `agadir_casa`, `casa_marrakech`, `casa_rabat`.
- Historical 224-cell ts=5 panel remains separate; this is a labeled corrected subset.

## Bounds (authoritative)

| Quantity | Value |
|---|---|
| n | 64 |
| Verified feasible (lower) | **37** |
| LIMIT unresolved | **0** |
| Infeasible | **27** |
| Possible upper (feas+LIMIT) | **37** |

Artifact: `P3_matched_subset_bounds.json`, `R-T31_matched_corrected_primary_subset.csv`.

## Mechanism observations (not coverage targets)

- **Agadir→Casa** direction-aware: I1/I2 invest CA but effective install is empty (CA off northbound template); only **I3 AC** installs. eActros @80% I3 OPTIMAL (1/16 on this OD). Consistent with repaired blind surrogate unlocks.
- **Casa→Agadir**: eActros needs Benguerir CA at both SOC; Volvo needs CA at 80% (50% infeasible even with I1–I3 under this subset).
- **Casa→Rabat**: all 16 cells OPTIMAL (short corridor).
- Corrected outcomes may be **worse** than historical ladder headlines; do not force historical 9/11/12/13 targets.

## Budget

Routine 300 s / 1e6 expansions; no LIMIT in this subset at that budget.
