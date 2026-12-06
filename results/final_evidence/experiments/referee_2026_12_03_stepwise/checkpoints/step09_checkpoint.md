# Step 9 — Operating margins + final figures/tables
State: PASSED (closed 2026-12-06 after correction)
Baseline and current commit:
  - Prior Step-5 HEAD `5fb6681` (Steps 6–9 artifacts uncommitted at write time).
Requirements completed (IDs):
  - S9-01: PASSED
  - S9-02: PASSED — all 13 registered PNGs were opened and reviewed. Correction: the first version of this checkpoint claimed inspection of D3/D4/D5/R3/R4/R6/R7 that had not actually been viewed. On re-review, D4 (`D-Figure5_elevation_profiles`) and R3 (`R-Figure5_casa_marrakech_operational_profile`) had clipped titles. Both were regenerated and re-viewed:
      - D4 via `scripts/final_evidence/plot_d_figure5_elevation.py` (figsize 13.5x7.6, title fontsize 8.5).
      - R3 via `scripts/final_evidence/redraw_r_figure5_from_cache.py`. The original `plot_r_figure5_multipanel.py` needs `data/processed/multiroute` inputs that are absent from this workspace, so the figure was rebuilt from saved results artifacts; panel (b) elevation gain/loss matches the original (+1147/−834 m).
  - S9-03: PASSED (catalog 19 rows, 0 missing; content checks 6/6)
Operational warning: do not run `stepwise_step9_margins_and_figures.py inspect` or `all`; it overwrites the human-review log with AUTO statuses.
Implementation changes and changed files:
  - Added `scripts/final_evidence/stepwise_step9_margins_and_figures.py`
  - New canonical table `tables/results/R-T44_operating_margins.csv`
  - Regenerated figures: `R-Figure1_*_step9`, `R-Figure2_*_step9`, `R-Figure5_operating_margins_step9` (PDF+PNG)
  - Catalog: `R-T00_figure_table_catalog_step9.csv` + step9 inspection/content-check artifacts
Tests / analyses executed:
  - `python scripts/final_evidence/stepwise_step9_margins_and_figures.py all`
  - Image review of principal figures R1/R2/R5 and D1/D2/R8; spot-check remaining reused groups
  - Content checks: 6/6 pass (pp units, 97/166 counts, no unserved zero placeholders, Volvo I3 not energy-only)
Key numerical findings:
  1. Operating margins (unique served physical keys n=97):
     - Near-boundary bins: **<2pp = 10**, **2–<5pp = 11**, **≥5pp = 76** (exact denominator 97).
     - Scenario-row bins (n=166): <2pp=11, 2–<5pp=15, ≥5pp=140.
     - Reserve margins use corrected units (fraction / pp / kWh); unserved rows keep nulls (no zero placeholders).
     - Deadline slack labeled elapsed-deadline (not legal duty); daily slack labeled physical HOS assumption.
  2. Figures:
     - R1 regenerated from R-T37b (14-OD denominator; ts=2; stored/cool).
     - R2 regenerated from Step-8 Volvo matched (stressed 8 vs 9; common80 11 vs 10).
     - R5 new margin distributions + bins.
     - D1–D5 and R3/R4/R6/R7/R8 reused with inspection.
  3. Catalog: 19 tracked artifacts; 0 missing paths; content checks all pass.
Independent checks:
  - Unique vs scenario aggregates separated.
  - No probability language on deterministic bins.
  - Hypothetical installations labeled on geography figures.
Changed/withdrawn claims:
  - None new beyond Step-8 withdrawals already recorded.
Remaining issues / limitations:
  - Continuous-drive max from traces may be incomplete when action duration fields are sparse; panel drive/charge/wait remain authoritative for those columns.
  - Steps 6–9 working-tree artifacts may still be uncommitted.
Artifacts:
  - `step9/STEP9_OPERATING_MARGINS.csv`, `STEP9_MARGINS_SUMMARY.json`
  - `tables/results/R-T44_operating_margins.csv`
  - `step9/STEP9_FIGURE_REGISTRY.json`, `STEP9_FIGURE_INSPECTION_LOG.csv`, `STEP9_INSPECTION_REPORT.json`
  - `step9/STEP9_FIGURE_TABLE_CATALOG.csv`, `STEP9_CONTENT_CHECKS.csv`, `STEP9_CATALOG_SUMMARY.json`
  - `figures/results/R-Figure{1,2,5}_*_step9.{pdf,png}`
Next step and prerequisites:
  - **STOP.** Do not start Step 10 until explicitly requested.
