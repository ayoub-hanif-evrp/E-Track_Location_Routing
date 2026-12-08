# D4 Provenance Audit — Physical / Geographical Credibility
State: **PASSED (analytical)**  
Scope: Step 7 artifacts under `referee_2026_12_03_stepwise/step7/`.  
New optimization solves: **0**.

## Method
Bounded evidence audit distinguishing observations, manufacturer statements, literature, modeled results, engineering assumptions, and unavailable evidence. Unavailable items stay limitations; nothing is fabricated.

## Refrigeration (UC Davis)
- Retain corrected UC Davis respiration derivation (7–8 mL CO2/kg/h near 10°C; 122 kcal/tonne/day per unit; midpoint ~234.84 W @ 5.3 t).
- Thermal W ≠ electrical W (apply COP).
- No cargo-temperature / ATP / quality / ePTO certification.

## Charging
- 85% derate confirmed as assumption (Step7 derate preservation), not OEM curve.
- Trace energy/duration reconciliation reused where present.
- No new broad charging campaign.

## Weather (ERA5)
- Raw hashes and assignment audit verified when present.
- Pilot vs expanded mode and hourly sensitivity remain labeled.
- No annual/seasonal reliability claim from two dates.

## Speed / HOS
- Modeled driven speed and segment times documented separately from caps.
- Physical and discretized clocks kept distinct.
- Simplified rest policy — not universal legal compliance.

## Geography / Access / Freight
- OSM stage counts and OD cargo context audited when present.
- Unknown HGV tags remain unknown.
- Hypothetical directional installs; no national coverage / 40 t fleet claim.

## Artifacts
- `D4_SOURCE_LEDGER.csv`
- `D4_CONDITIONAL_LIMITATIONS.json`
- `D4_STEP7_ARTIFACT_INVENTORY.csv`

## Disposition
All adverse / unavailable outcomes retained as limitations.
