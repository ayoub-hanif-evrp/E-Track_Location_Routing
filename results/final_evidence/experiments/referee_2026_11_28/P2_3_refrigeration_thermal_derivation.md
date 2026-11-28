# P2.3 — Refrigerated-load parameter derivation (research scenario)

## Nominal scenario (frozen for rebuilt experiments)

- Commodity: firm-ripe tomato, **9 °C** set-point, precooled closed-door linehaul.
- Guidance: UC Davis tomato postharvest facts (maturity-dependent; not a compliance certificate).
- Electrical connection of TRU to tractor battery: **assumed** (document; not verified fleet practice).

## UA = K·A

- Derive from representative refrigerated-trailer exterior area and UNECE ATP insulation class **range**.
- **Do not claim certified insulation** without a certificate for the modeled trailer.
- Document selected K (W/m²·K) band and A (m²); report UA (W/K) used in the fridge YAML.

## Respiration

- Use source-specific CO₂ / heat of respiration at cargo temperature and maturity.
- UC Davis provides kcal/metric-ton/day style conversions — convert carefully to W for 5.3 / 10 / 15 t.
- Cross-check referee illustrative **190–280 W** band; do not accept automatically.
- Do not confuse ethylene production with respiration heat.

## Included / excluded terms

| Term | Disposition |
|---|---|
| Transmission UA·ΔT | Included (primary) |
| Respiration | Included when sourced; maturity noted |
| Solar / fan baseline | Include only with evidence; else bound/exclude |
| Infiltration / door openings | Excluded for closed-door linehaul (stated) |
| Pull-down / defrost / cycling | Excluded unless evidence added |

## COP

- Use a credible COP range; avoid double-counting fans already in aux.
- Electrical load = thermal load / COP (document).

## Experimental consequence

Off/on rebuilt family (`refrigeration_controlled_rebuilt.csv`) shows strictly positive DRIVE `E_refrig` when on and zero when off under cool weather; optimized feasibility may remain equal.
