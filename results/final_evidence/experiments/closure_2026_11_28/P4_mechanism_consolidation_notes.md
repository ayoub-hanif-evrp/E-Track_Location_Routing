# P4 — Mechanism consolidation (2026-11-28)

No broad new campaigns. Verify existing mechanism families under corrected protocol fingerprints where P0/P1 touch them.

## Charging taper (R-T23 / R-Fig12)

- Instance flag `apply_charge_taper` is set in `protocol_prepare.prepare_mission` and re-asserted in `evaluate_prepared` mutate hook.
- Energy accounting labels: **net storage gain** (SOCΔ × capacity) ≠ **grid energy delivered** ≠ **traction+aux+fridge drain**. R-Fig12 / R-T23b must keep these three columns distinct; do not report “charge kWh” as interchangeable with SOC gain under taper.
- Existing taper comparison CSVs remain authoritative for the six feasible matched cases; coverage effect is **not** claimed.

## Terrain / DEM

- Preserve Casa–Marrakech DEM vs flat / route-flexibility findings (`experiments/dem_vs_flat/`, R-T09*).
- Coverage reported separately from paired efficiency ties.
- No re-solve required unless a row is reused in a cross-family claim under corrected ts=2 protocol.

## Refrigeration

- Authoritative rows: `closure_2026_11_28/refrigeration_controlled_ts2.csv` → `R-T17_refrigeration_controlled.csv` after P1 rerun.
- Journal unpatched refrigeration CSV labeled **historical / non-authoritative** for cross-family use (see `experiment_protocol_compatibility.csv`).

## Volvo Settat vs Benguerir

- Preserve R-T24* / P4 notes: coverage preference can reverse by SOC; paired efficiency ties when both serve.
- Historical ts=5 labeling retained; not a journey-time objective claim.

## Payload / speed-policy conflict

- 10 t Casa–Agadir conflict resolved by realistic speed patch (`payload_conflict_p0/`).
- Authoritative heavier-payload keys under corrected ts=2: `heavier_payload_authoritative_ts2.csv` → `R-T18_*`.
