# Results — what to open

**Authoritative scientific evidence and publication figures live only under:**

[`final_evidence/`](final_evidence/)

| Start here | Path |
|---|---|
| Publication figures + tables | [`final_evidence/publication/README.md`](final_evidence/publication/README.md) |
| Provenance / QA | [`final_evidence/publication/PROVENANCE_AND_QA.md`](final_evidence/publication/PROVENANCE_AND_QA.md) |
| Registry / claims | [`final_evidence/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`](final_evidence/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json) |

## Historical folders (not current authority)

Earlier Path A campaign trees (`paper_campaign/`, `validation/`) and non-catalog legacy presentation exports were archived under:

[`../archive/historical_results/`](../archive/historical_results/)

Including: `final_evidence_presentation_figures_2026-12-15/`.

**Validator dependency:** the 16 PNGs listed in `final_evidence/tables/results/R-T00_figure_table_catalog_step9.csv` remain at their canonical `final_evidence/figures/{dataset,results}/` paths (byte-identical to the archive copies) so V14 and `test_final_validators_negative.py` stay strict. Author-facing manuscript figures live only under `final_evidence/publication/figures/`.

They remain recoverable from Git history and the archive folder. Do **not** use them for manuscript numbers or figures.

**Author-facing figures/tables only:** `final_evidence/publication/`  
**Figure design inventory (25 ideas):** [`final_evidence/publication/FIGURE_PLAN_25.md`](final_evidence/publication/FIGURE_PLAN_25.md)
