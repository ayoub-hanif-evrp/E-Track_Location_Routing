# C3 — Predeclared adaptive climbing-speed diagnostic (non-production)

**Date frozen:** 2026-12-08  
**Status:** diagnostic-only. Production `configs/optimization/multiroute_pilot.yaml` keeps `adapt_speed_to_peak_power: false`.

## Vehicle envelope assumptions (audited)

| Pack | Peak motor (kW) | Continuous (kW) | Regen cap | Notes |
|------|-----------------|-----------------|-----------|-------|
| eActros 600 | 600 (manufacturer peak) | 400 | assumed = peak | Peak≠continuous |
| Volvo 475 usable | 400 | 400 (=peak assumed) | 400 assumed | Peak=continuous is an engineering assumption, not proven field curve |

Wheel-side feasibility uses `P_wheel` vs peak/continuous. Battery discharge is `P_wheel/eta_prop` and is **not** the peak-power gate.

## Bounded adaptive rule (predeclared)

Reuse the existing physics path behind `adapt_speed_to_peak_power=True` with:

- `min_adapt_speed_kmh = 40` (same floor as pilot config / Step 7)
- Speed reduction only when instantaneous required wheel power would exceed the assumed peak at the nominal segment speed
- Feasible speed solved from tractive/grade/aero balance (existing `feasible_speed_under_peak` machinery); **not** a blanket corridor slowdown chosen for feasibility
- No thermal/duration derate (no evidence)
- No post-preparation mutation of tables; policy applied only via prepare-time / replay flags already supported by the stack

## Experiment matrix

1. Fixed stored Agadir itineraries under `{stored, glo30_ma30, glo30_ma90}` × `{no_adapt, adapt_40}`
2. Matched control: `casa_marrakech` under MA30/MA90 with same policies
3. Compatible 70/90 km/h segment-policy caps referenced from Step 7 (`STEP7_SPEED_POLICY.csv`) — not re-claimed as MA30/MA90 power cures

## Reporting

Record for each cell: replay/solve status, first violation type, actual speeds on failing micros, energy/regen, min SOC, HOS clocks. A shift from `peak_motor_power_exceeded` to SOC/HOS failure is meaningful even if still infeasible.

## Production impact

Any adoption into production physical policy requires a separate researcher approval and impact decision **before** expanded panel reruns. This Phase C run does **not** change the primary stored-terrain baseline.
