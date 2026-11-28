# Final scientific evidence closure report (2026-11-28)

**Baseline HEAD:** `70e7bfecb5906d76aaa3938586c686be48aa2097`  
**New-experiment protocol:** realistic speed patch + `q=2` + **`time_step_min=2`** + HOS `floor(270/ts)` / `floor(540/ts)` / `ceil(45/ts)`  
**Historical ladder:** ts=5 `R-T02` / primary 224 retained as **labeled historical only**  
**Solver budget (new cells):** 120 s ops-only (`include_energy_only=False`); `LIMIT_REACHED` is first-class

## Changed findings

| Topic | Change |
|---|---|
| HOS rounding | Drive/daily caps use **floor**; qualifying break / `wait_max_steps` use **ceil** (ts=2 → 23 steps = 46 min) |
| Casa–Tangier waiting | **Withdrawn** claim that coarse-grid WAIT is legally/physically mandatory; WAIT-stripped physical itinerary remains schedule-ok (drive≈266 &lt; 270) |
| Protocol drift | Shared `protocol_prepare.py` + `experiment_protocol_compatibility.csv`; journal unpatched rows labeled historical/non-authoritative for cross-family use |
| Direction-blind | Bounded 48-cell panel (≤56) under corrected protocol; surrogate CA/AC ≠ real charger; zero-transfer assumption labeled |
| Payload/SOC envelope | ≤64 tested points + ≤24 SOC brackets; no interpolated continuous thresholds |

## Unchanged findings (preserved)

- Speed-policy resolution of 10 t Casa–Agadir conflict (`payload_conflict_p0/`)
- Charging taper lengthening on matched feasible cases (R-T23 / R-Fig12); net storage ≠ grid energy
- DEM / terrain mechanism on Casa–Marrakech (R-T09*)
- Volvo Settat vs Benguerir coverage preference vs paired efficiency ties (R-T24*)
- Geometry QA context (steep 23% / 2.61 m)

## Negatives / unresolved

- Casa–Tangier corrected ts=2 search may hit `LIMIT_REACHED` within budget; physical witness ≠ discrete optimality
- Direction-blind unlocks are optimistic accessibility counterfactuals, not siting certificates
- SOC bracket `LIMIT_REACHED` rows are **unresolved**, not feasibility bounds
- Full 224 @ ts=2 not required when matched subsets + witness bound suffice

## Assumptions

- Single-duty window under 12 h daily-rest assumption; 20 h horizon ≠ legal duty window
- Uninterrupted 45 min break is conservative vs Decree 2-10-314 Art. 19 split breaks
- Tomato 9 °C precooled refrigeration case only

## Figure shortlist (main candidates)

R-Fig1 coverage · R-Fig2 geography · R-Fig5 CM profile · R-Fig9b terrain · R-Fig12 taper · R-Fig13 direction-blind · R-Fig14 payload envelope

## Commands

```text
python scripts/final_evidence/run_closure_2026_11_28_campaign.py
python scripts/final_evidence/plot_closure_p2_p3_panels.py
python scripts/final_evidence/build_closure_figure_catalog.py
python scripts/final_evidence/executable_validation.py
python scripts/final_evidence/verify_release_manifest.py
# or: scripts/final_evidence/canonical_regenerate_workflow.ps1
```

## Gap-closure addendum (same day)

| Gap | Resolution |
|---|---|
| R-Fig10b | Regenerated from corrected `R-T14b` (+ alias `R-Figure10b_corrected_hos_segment_screen`) |
| P2 A/B map + OD×site | `R-T27d_*`, `R-Figure13b_*`, `S-Figure_direction_blind_access_ab.*` |
| Volvo 600 mass-fixed CF | Casa–Marrakech 50%: **475 INF → 600 OPT** under corrected ts=2; YAML `configs/vehicles/_counterfactual_volvo_usable600.yaml` |
| Geometry QA notes | `P5_geometry_qa_new_witnesses.md` (coverage plots ≠ route polylines; audit reused) |
| D/R figure package | Regenerated D1–D6 and R1–R12 family scripts + P2/P3 panels |

## Artifact roots

- `results/final_evidence/experiments/closure_2026_11_28/`
- `results/final_evidence/tables/results/R-T17*`, `R-T18*`, `R-T21*`, `R-T27*`, `R-T28*`
- `results/final_evidence/validation/claim_to_evidence_ledger.csv`
- `results/final_evidence/literature/P9_literature_comparison_matrix.*`
