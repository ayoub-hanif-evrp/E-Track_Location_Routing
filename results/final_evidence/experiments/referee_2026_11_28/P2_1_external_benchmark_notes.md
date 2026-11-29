# P2.1 — External benchmark comparability (engineering plausibility)

## Parameter provenance

Canonical tables: `R-T15_parameter_provenance.csv`, `R-T30_parameter_provenance.csv`, vehicle YAMLs.

Key separations retained:

- Volvo usable **475** (MA) vs **460** variant vs **600** mass-fixed counterfactual.
- eActros usable **600** vs installed **~621**.
- Technical GCW vs Moroccan legal mass; propulsion vs regen power assumptions.
- Integer SOC/capacity quantization recorded in preparation fingerprints (do not inflate energy).

## Candidate external references (not claimed matched validation)

| Source | What it offers | Compatibility |
|---|---|---|
| Daimler eActros 600 testing tour (~1.03 kWh/km @ 40 t — verify conditions) | Aggregate energy intensity | Route/grade/speed/weather not matched to Moroccan missions |
| ICCT 2025 ZET tractor-trailer use cases | EU real-world envelopes | Different geographies/duty cycles |
| NACFE Run on Less / depot | Fleet operational charging | Depot-centric; not Moroccan refrigerated linehaul |
| Volvo MA page 20–80% ~65 min @ ≤350 kW | Charging interval claim | Aggregate; not unique SOC curve |

## Campaign disposition

Measured prediction error against a fully specified external cycle is **unavailable** with current public inputs. Retain labeled **40 t engineering reference / plausibility ranges** in `R-T16_external_benchmarks.csv`. Do **not** tune CdA/Crr to a single published average and call that independent validation. Separate traction, net battery, charger delivery and grid energy in accounting tables.
