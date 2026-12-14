# Cleanup summary

## Freeze cleanup (2026-12-14, pre-viz)

| Metric | Value | Notes |
|---|---|---|
| Gross removals (cleanup ledger) | **57** paths | See `CLEANUP_LEDGER.csv` |
| Publication package (then) | FINAL_RESULTS + F01–F10 | Superseded by visualization pass |
| Recovery | `archive/pre-final-cleanup-2026-12-14` | `cc0adaa` |

Authoritative numerical CSVs, unique traces, B3/STEP8 certificates, R-T37/R-T44/R-T43b/R-T28c, residual negatives, and `paper/` were **not** deleted.

## Publication visualization cleanup (2026-12-14)

| Metric | Value | Notes |
|---|---|---|
| New author-facing figures | **17** PNG @ 600 dpi | D01–D06, M01–M02, R01–R09 |
| New tables | **4** Markdown docs | DT/MT/RT + verification |
| Superseded F01–F10 + FINAL_RESULTS | deleted from `publication/` | See `PUBLICATION_VIZ_CLEANUP_LEDGER_2026-12-14.csv` |
| PDF/SVG presentation exports | removed from active `figures/` | Recover via `archive/pre-publication-viz-2026-12-14` |
| Validator-required PNGs | retained | e2/e3 closeout still hash legacy PNG paths |
| Recovery tag | `archive/pre-publication-viz-2026-12-14` | tip before viz rebuild (`cd57873`) |

No solver campaigns; no scientific CSV/JSON evidence edits intended by this pass.
