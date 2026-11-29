# P2.3 — Refrigerated-load parameter derivation (research scenario)

## Nominal scenario (frozen)

- Commodity: firm-ripe tomato, **9 °C** set-point, precooled closed-door linehaul.
- Config: `configs/energy/pass2_tomato_firm_ripe.yaml`.
- Guidance: UC Davis tomato postharvest + UNECE tomato handling band 8–10 °C.
- TRU → tractor battery (Config A): **assumed**, not verified fleet pairing.
- **Not** a cargo-temperature compliance / ATP certificate model.

## UA = K·A (transmission)

| Quantity | Value | Provenance |
|---|---|---|
| UA | **80 W/K** (sensitivity 50–120) | Assumed order-of-magnitude insulated semi-trailer |
| Insulation class | ATP-class **range** only | UNECE ATP documentation; **no** certified K without certificate |
| Infiltration | **0 W** | Closed-door linehaul research assumption |

Illustrative area check: if exterior A ≈ 140 m² and K ≈ 0.57 W/m²·K → UA ≈ 80 W/K (engineering consistency, not measured).

At ΔT = 15 K (ambient 24 °C, set 9 °C): Q_tx = 80×15 = **1200 W** thermal.

## Respiration heat (source-unit conversion)

UC Davis–style rate for ripe tomato near 10 °C ≈ **15 ml CO₂/kg·h** (maturity-dependent; verify sheet).

Conversion used: 1 ml CO₂/kg·h ≈ **61.2 kcal / metric-ton / day** (standard postharvest conversion).

| Payload | Rate | kcal/day | Thermal W |
|---|---|---|---|
| 5.3 t | 15 ml/kg·h | 5.3×918 ≈ 4865 | **≈235 W** |
| 10 t | same | ≈9180 | **≈444 W** |
| 15 t | same | ≈13770 | **≈666 W** |

Referee illustrative **190–280 W** band at ~5 t is **consistent** with ~12–18 ml CO₂/kg·h. Do **not** confuse ethylene with respiration. Nominal YAML currently models **transmission (+ optional infiltration)** in `heat_gain_w`; respiration is documented here for enhanced-load sensitivity (P2.4), not silently double-counted into UA.

## Electrical load

P_elec = Q_thermal / COP(ΔT). COP table: 2.8 @ ΔT=0 → 1.2 @ ΔT=40 (assumed).

Example ΔT=15 K: COP ≈ 2.8 − (15/40)×(2.8−1.2) = **2.2** → P_elec,tx ≈ 1200/2.2 ≈ **545 W** (transmission only).

Enhanced load (tx + respiration @ 5.3 t): Q ≈ 1200+235 = 1435 W → P_elec ≈ **652 W**.

## Included / excluded

| Term | Disposition |
|---|---|
| Transmission UA·ΔT | Included (primary) |
| Respiration | Documented; add only in labeled enhanced P2.4 cells |
| Solar / fan baseline | Bound/exclude without evidence |
| Infiltration / doors | Excluded (closed-door) |
| Pull-down / defrost / cycling | Excluded |

## Experimental consequence

Rebuilt off/on family shows E_refrig = 0 off and >0 on under cool weather; optimized feasibility may remain equal. Off is a counterfactual, not valid refrigerated transport.
