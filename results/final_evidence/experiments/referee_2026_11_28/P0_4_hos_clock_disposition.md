# P0.4 — Physical HOS clocks vs discrete charging-time rounding

## Preserved policy

- Historical comparator: corrected **floor** drive/daily caps + **ceil** break steps (`hos_step_limits_from_minutes`).
- Witnesses retained: Volvo Marrakech→Agadir physical ~265.62 min recovers at ts=2/1; Casa→Tangier WAIT-removed physical schedule can pass while discrete replay fails.

## Independent physical-second HOS resource

**Disposition for this campaign phase:** implement comparison harness and regression tests; **do not deploy** an unverified replacement search resource as the authoritative baseline until dominance/deadline proofs are complete.

Rationale (referee): if independent-clock integration cannot be proved correct within a bounded effort, keep the conservative discretized policy and physical witnesses, label explicitly, and withdraw claims of eliminating artifacts.

## Comparison plan (≤12 cells)

| Case | Policies |
|---|---|
| Volvo Marrakech→Agadir 80% I0–I2 | ts=5 historical label; ts=2 floor/ceil; physical-second audit on fixed itinerary |
| Casa→Tangier 80% I2 | same + WAIT-removed physical witness already in closure |
| Matched controls (≤6) | short corridors / already OPTIMAL |

Record actual resource increments, objective vs physical duration separately.

## Legal scope (Decree 2-10-314)

- Continuous ≤270 min; daily ≤540 min; qualifying break ≥45 uninterrupted (conservative vs Art.19 split ≥15).
- 20 h search horizon ≠ legal duty window; 12 h daily-rest departure assumption needs explicit single-duty elapsed boundary if claimed.
- Charging as rest only under driver-relieved assumption.
