# P2.4 — Refrigeration replacement family and joint uncertainty

## Ambient and electrical load (derived, not tuned)

| Weather | Mean T (°C) | Q_tx @ UA=80 (W) | P_elec (W) |
|---|---|---|---|
| cool | 13.3 (3 sites) | ≈344 | ≈131 |
| warm | 20.0 (1 site) | 880 | ≈373 |

Cool off/on protocol fingerprints differ; cool ΔT is small. Over ~5.7 h drive, cool TRU ≈0.74 kWh — **below the q=2 kWh discrete quantum**, so identical discrete objectives for cool off/on are physically plausible under this quantization, not a prepare no-op.

Warm TRU ≈2.1 kWh over the same duration — large enough to matter.

## Refrigeration family (`R-T35`, 9 cells)

| Result | Disposition |
|---|---|
| Cool off / cool on | OPTIMAL + operationally_served; identical objectives; fingerprints distinct |
| Warm on | Solver `status=OPTIMAL` but **physical_replay_valid=False**, empty action trace, `operationally_served=False` |

Warm rows are **not** certified operational successes and are **not** certified infeasibilities. Label: `solver_optimal_physical_replay_failed` — unresolved instrument/replay issue under warm weather. Do not claim a warm feasibility effect from these rows alone.

`pad_refrig_kwh=0` on cool served rows reflects no HOS pad injection (audit-only), not zero drive thermal energy.

## Joint adverse uncertainty (`R-T34`, 8 cells)

- Nominal vs post-prepare `soc_min=0.15` mutation: all 8 OPTIMAL / served.
- **Limitation:** mutating `soc_min` after prepare does **not** rebuild discrete energy tables; treat reserve-15 results as **incomplete treatment** unless reserve is passed into prepare. Do not claim proven robustness to 15% reserve from this family.
- Envelope table (`R-T33`) remains the authoritative frozen charging-envelope artifact.

## Stop

No further stacking of adverse parameters to force failures. Document incomplete treatments honestly.
