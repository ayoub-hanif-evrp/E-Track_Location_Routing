# Safe cleanup summary — 2026-12-14

**Branch:** `research/final-freeze-cleanup-2026-12-14`  
**Baseline tag:** `archive/pre-final-cleanup-2026-12-14` → `cc0adaa10ac715adb61861e5ada5496efff475fa`

## Tracked file counts

| Metric | Before | After | Δ |
|--------|-------:|------:|--:|
| All tracked files | 2,801 | 2,744 | −57 |
| Markdown (`.md`) | 203 | 155 | −48 |

Logical bytes removed from active checkout (sum of removed file sizes at removal): **5,106,203** (~4.9 MiB). Git object storage is unchanged for identical blobs still referenced elsewhere.

## Recovery

Every path in `CLEANUP_LEDGER.csv` with `status=REMOVED_REDUNDANT` is restorable byte-for-byte from the baseline tag:

```powershell
git show archive/pre-final-cleanup-2026-12-14:<old_path> > restored.txt   # example
git checkout archive/pre-final-cleanup-2026-12-14 -- <old_path>           # restore into tree
```

See also `archive/README.md`.

## Removed (this batch)

57 paths — full list with SHA-256 in `CLEANUP_LEDGER.csv`. Categories:

- Obsolete agent prompts (2026-11-28 … 2026-12-13), kept 2026-12-14 specs
- Superseded validation narratives (4), kept items required by `executable_validation.py`
- Exact duplicate CSV aliases (R-T37, D-T HGV, R-T44/STEP9, terrain C4/STEP6 copies, SCENARIO_TO_KEY, E2 R7 table)
- Redundant thermal/handover Markdown (publication + FC handover own narrative)
- Unused step/closeout checkpoint trackers (kept `step04` and `step07` for claim ledger refs)
- Figure `*_description.md` sidecars (catalog: `TABLE_FIGURE_SOURCES.csv` + publication figures)

## Kept — uncertain or live dependency

| Path | Reason |
|------|--------|
| `REPOSITORY_CLEANUP_REPORT.md` | Referenced by `finalize_campaign_packaging.py`, `generate_remaining_figures_tables.py` |
| `results/final_evidence/validation/FINAL_SCIENTIFIC_RESULTS_REPORT.md` | Required artifact in `executable_validation.py` |
| `results/final_evidence/validation/AUDIT_CORRECTIONS_STATUS.md` | Required by `executable_validation.py` / R-T13 checks |
| `STEP/checkpoints/step04_checkpoint.md` | C18 withdrawal evidence in claim ledgers |
| `STEP/checkpoints/step07_checkpoint.md` | Cited in `EXPERIMENT_INVENTORY.csv` |
| `RES/g3_terrain_speed/TERRAIN_FIXED_ITINERARY_MATRIX.csv` | `tests/unit/test_pv_residual_verification.py` primary path |
| `FC/g3_terrain/TERRAIN_*.csv` | `build_final_publication_results.py` consumers |
| Identical JSON trace families under I0–I3 | Certificate provenance — no auto-dedup |
| `PV/g6` / `RES/g6` `MATHEMATICAL_METHOD_NOTE.md` duplicates | `run_fc_package_closeout.py` reads RES copy on regen |
| `prompts/2026-12-14_FINAL_FOCUSED_REVIEWER_CLOSURE_CURSOR.md` | Latest campaign spec (retained) |

## Not done here

- Release manifest regeneration (separate step)
- `README.md` full rewrite (another agent)
- `paper/`, `src/`, configs unchanged