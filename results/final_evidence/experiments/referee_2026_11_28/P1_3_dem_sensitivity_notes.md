# P1.3 — DEM processing and terrain sensitivity

## Source

- Copernicus **GLO-30** (~30 m digital **surface** model), not surveyed road elevation.
- Provenance: Copernicus DEM product family (dataspace.copernicus.eu).
- Preserve raw elevation profiles; processed profiles are a **sensitivity representation**.

## Documented uncertainty example (retained)

- Arc `343a5225681579e5`: ~23% gradient over 2.61 m (~0.6 m height difference).
- Interpretable as bridge/ramp/connector or DSM artifact — **not** empirical road grade without survey.

## Processing policy (frozen for sensitivity; not forced into baseline)

| Choice | Disposition |
|---|---|
| Raw DEM samples along ordered geometry | Retain |
| Distance-based resampling window (nominal) | Predeclared; independent of feasibility |
| Sensitivity window | Second predeclared window for paired compare |
| Global grade clip | **Not** applied without evidence |
| Endpoints | Preserve where justified for junction continuity |

## Required comparisons (budget ≤12 paired mission evaluations)

1. Raw vs processed energy on **identical geometry** (fixed path) first.
2. Then reoptimize on critical corridors: Casa–Marrakech, Casa–Agadir, reverse or mountainous control.
3. Report: net energy, traction, regen, power/speed adaptation, duration, reserve, feasibility.

## Campaign decision

- Existing DEM vs flat experiments (`R-T09*`, R-Fig9b) remain the authoritative terrain mechanism evidence.
- No baseline graph/DEM rewrite in this campaign without material input correction justified by geometry inspection.
- Dataset elevation figures must use **ordered** executed/parent-slice geometry (existing D-Fig5 family).
