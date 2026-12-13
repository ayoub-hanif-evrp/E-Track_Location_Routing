# Mathematical method note (author-ready draft; implementation-scoped)

Campaign: `publication_validation_2026_12_13`. This note describes the **implemented** restricted finite model. It is not a claim of continuous-problem exactness or novel general theory.

## Decision setting

- Directed OD missions on a reduced motorway decision graph (198 nodes / 293 arcs historically) derived from a larger OSM extract.
- Infrastructure treatments are nested installed site sets I0⊂I1⊂I2⊂I3 (canonical IDs: none; Benguerir CA; +Larache RT; +Benguerir AC).
- Single-vehicle, single-duty daily scope with a wall-clock deadline (20 h at the baseline time quantum).

## Label state (MRLS)

At each label: node, discrete time, tractor energy quantum, optional trailer energy, charge eligibility flag, continuous-driving clock, daily-driving clock, stationary-accumulation clock; path cost tracked separately for the objective.

Actions: DRIVE / CHARGE / WAIT under HOS and battery bounds, with nonlinear charging taper when enabled.

## Dominance (conservative production rule)

Production dominance uses **energy equality** (not energy monotone order) together with cost and HOS/charge-opportunity resources (`src/morocco_etruck/optimization/dominance.py`).

Energy-monotone dominance is unsafe when:

1. a lower-energy label may still admit a CHARGE quantum that a higher-energy label cannot (headroom / quantum interaction), and/or
2. SOC-dependent taper makes the same ΔE slower at higher SOC.

Diagnostic `compare_energy=True` is gated and not the production default. B2 fixtures (38/38 AGREE) and the binding taper fixture (T13 vs T13b) support implementation verification on finite instances — not a general theorem.

## Optimality language

- A verified feasible witness is an **existence** certificate (objective is a feasible value / upper bound for minimization).
- `current_finite_model_optimum` requires fresh identical-input proof; baseline served keys: **0/97**.
- Finite-grid exactness ≠ continuous-problem exactness.

## Initialization / grids

Baseline: q = 2 kWh, ts = 2 min, legacy rounding for initial energy. Conservative floor (D1) is a sensitivity treatment; do not mix with legacy baseline without versioning.

## Scope limits

No claim that WAIT always replicates every continuation; no claim that charging automatically qualifies as legal rest under Moroccan law (declared simplified HOS model).
