# E-Track Morocco — publication figure inventory

**Status:** author-facing package after scientific enrichment (reviews reconciled with authoritative evidence).  
**Evidence freeze:** Path A / MRLS / R-T37 / B3 / unlocks / Step-6–7 / D2–D3 — **no new solves**.  
**Audited enrichment tip:** `e9b030b`. Follow-up fixes restore V14 catalog PNG dependencies under `results/final_evidence/figures/` (hash-matched archive copies) while author-facing plots remain in `publication/figures/`.

## Classification

| Role | Figures |
| --- | --- |
| Recommended main paper | F01–F28, F31 (energy, intensity, payload matrix, derate/scheduling, reserve) |
| Supplementary | F29 battery controls; F30 physical-parameter sensitivity |
| Author-owned (not AI-generated) | Vehicle architecture illustration |
| Qualified table only | Direction-blind ablation; Settat vs Benguerir D3 (no jointly served pairs) |

## Enrichment additions (this campaign)

| ID | Scientific question | Authoritative sources |
| --- | --- | --- |
| F25 | Full payload–SOC–infra tested matrix | R-T28c (15 OPT / 48 INFEAS / 1 LIMIT) |
| F26 | Matched energy decomposition + balance | U2/U4 B3 traces |
| F27 | Corridor net kWh/km | B3 I3 · 80% · 5.3 t jointly served |
| F28 | Charge derate + stationary substitution | R-T36 / STEP7_CHARGING_DERATE_PRESERVED |
| F29 | Battery capacity controls | STEP7 equal controls / D2 |
| F30 | Unequal physical perturbations | R-T41 |
| F31 | Reserve 10→15% and reopt≠fixed | R-T34 corrected / STEP6 |

## Claim restrictions (do not over-claim)

- Direction-blind: qualified historical diagnostic only (C06/C20); not two independent ODs.
- Settat vs Benguerir D3: categorical only; **0** jointly served pairs under conservative_floor_q @ 236 kWh.
- 600 kWh pack is a **hypothetical** counterfactual, not a commercial Volvo model.
- Intensities are modeled engineering quantities, not OEM validation.

## Reproduce

```bash
python scripts/final_evidence/publication_viz/build_all.py
```

See [README.md](README.md), [SCIENTIFIC_ENRICHMENT_TABLES.md](SCIENTIFIC_ENRICHMENT_TABLES.md), [PROVENANCE_AND_QA.md](PROVENANCE_AND_QA.md).
