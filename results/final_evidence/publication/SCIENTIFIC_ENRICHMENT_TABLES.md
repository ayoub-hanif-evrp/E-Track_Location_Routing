# Scientific enrichment tables

Authoritative reconstructions from certified traces and corrected experimental tables.
No new optimization solves.

## Matched U2 / U4 energy and operations

Casablanca → Agadir · departure SOC 80% · I1 · payload 5.3 t · identical driving-arc sequence · 445.616 km.

| Quantity | eActros U2 | Volvo U4 |
| --- | ---: | ---: |
| Traction (kWh) | 590.505 | 594.296 |
| Regeneration credit (kWh) | 41.080 | 41.847 |
| Auxiliaries total (kWh) | 16.070 | 16.412 |
|   · driving | 14.153 | 14.162 |
|   · stationary | 1.917 | 2.250 |
| Refrigeration total (kWh) | 0.768 | 0.798 |
|   · driving | 0.679 | 0.680 |
|   · stationary | 0.089 | 0.118 |
| Net accounted (kWh) | 566.263 | 569.659 |
| Charged energy (kWh) | 158.000 | 250.000 |
| Intensity (kWh/km) | 1.271 | 1.278 |
| Driving (min) | 339.676 | 339.876 |
| Charging (min) | 30.000 | 54.000 |
| Waiting (min) | 16.000 | 0.000 |
| Balance residual (kWh) | 0.000 | 0.000 |

- Trace SHA256 (U2): `316ff46a421a508bd542c7fcb7c843d48d0605cfcd6d89f99d5a97390fc6c6bd`
- Trace SHA256 (U4): `e5b6eeb6f15f1997f846f755100d2c848ea207e40f8e183ccbbe51497272fe82`

## Corridor energy intensity (I3 · 80% · 5.3 t)

Jointly served directional ODs: **11**; certified rows: **22**.

| OD | eActros (kWh/km) | Volvo (kWh/km) |
| --- | ---: | ---: |
| agadir → marrakech | 1.190 | 1.198 |
| casa → agadir | 1.271 | 1.278 |
| casa → marrakech | 1.051 | 1.059 |
| casa → rabat | 1.240 | 1.246 |
| fes → rabat | 0.927 | 0.932 |
| marrakech → agadir | 1.249 | 1.075 |
| marrakech → casa | 1.086 | 1.091 |
| rabat → casa | 1.066 | 1.074 |
| rabat → fes | 1.454 | 1.463 |
| rabat → tangier | 1.301 | 1.308 |
| tangier → rabat | 1.070 | 1.077 |

## Charging-power derate (STEP7 / R-T36)

| Mission | Nominal charge (min) | 85% charge (min) | Wait nom/der (min) | Served |
| --- | ---: | ---: | ---: | --- |
| eActros · 50% | 64 | 74 | 0/0 | yes |
| eActros · 80% | 30 | 36 | 16/10 | yes |
| Volvo · 80% | 54 | 62 | 0/0 | yes |

## Reserve sensitivity (R-T34 corrected)

- 10% reserve: **4/4** selected boundary missions served
- 15% reserve: **1/4** selected boundary missions served

## Step-6 15% reserve: reopt vs fixed itinerary

- Reoptimization served: **2/8**
- Fixed-itinerary replay pass: **0/8**

## Settat vs Benguerir (Phase D3 conservative floor — categorical only)

Volvo · 50% SOC · effective initial energy 236 kWh · `conservative_floor_q`.

| Directional mission | Benguerir | Settat | Jointly served |
| --- | --- | --- | --- |
| casa → marrakech | Not served | Served | no |
| casa → agadir | Not served | Not served | no |
| marrakech → agadir | Not served | Not served | no |

Jointly served pairs: **0**. No paired journey-time, energy or cost deltas are reported.

Do not revive withdrawn placement-superiority claims. See `D3_COST_CLAIM_SCOPE.json`.

## Claim restrictions

- Direction-blind ablation: qualified historical diagnostic only (not strict current-protocol claim).
- Battery 600 kWh: hypothetical counterfactual pack, not a commercial Volvo model.
- Intensities and energy totals are modeled engineering quantities, not manufacturer validation.
