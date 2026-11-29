# P2.2 — Vehicle-specific charging envelopes (frozen independent of outcomes)

## Published intervals (not unique full SOC curves)

| Vehicle | Advertised interval | Cap | Notes |
|---|---|---|---|
| Volvo FH Electric (MA) | 20–80% ~65 min @ ≤350 kW | 350 kW | Aggregate claim; not OEM curve ID |
| eActros 600 | ~60 min @ 400 kW class | 400 kW | Model ~60.4 min under research envelope |

Referee simplified Volvo 20–80% integration ≈54.7 min at constant acceptance — **faster** than advertised 65 min; supports a **conservative** research taper relative to optimistic constant power.

## Envelope families (labeled research, not measured OEM)

| Family | Factor vs nameplate | Use |
|---|---|---|
| **Optimistic** | Constant acceptance (`apply_charge_taper=False`) | Upper-bound charge speed |
| **Nominal (baseline)** | `conservative_ccs_taper_factor` (≤60% full; 60→80%→0.70; 80→95%→0.35; ≥95%→0.20) | Frozen primary protocol |
| **Conservative** | Nominal factors × 0.85 (additional derate) | Sensitivity only |

Monotonicity and physical bounds are enforced by construction; **not** claimed OEM calibration.

## Propagation

- Baseline: `apply_charge_taper=True` in protocol_prepare.
- Historical constant-vs-taper evidence retained (`R-T23_constant_vs_taper_charging.csv`, R-Fig12).
- New envelope comparisons: ≤12 evaluations on missions that enter taper (eActros Casa–Agadir 50/80%, Volvo 80%) — sensitivity-only, not panel rewrite.
