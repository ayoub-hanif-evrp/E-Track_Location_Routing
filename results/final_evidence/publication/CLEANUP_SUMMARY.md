# Safe cleanup summary — 2026-12-14 (final tip sync)

**Branch:** `main`  
**Baseline tag (remote + local):** `archive/pre-final-cleanup-2026-12-14` → `cc0adaa10ac715adb61861e5ada5496efff475fa`  
**Final tip after publication consistency correction:** see `git rev-parse HEAD` / handover.

## Counts (Git tracked tree)

| Metric | Pre-cleanup (`cc0adaa`) | After cleanup removals + publication package | Notes |
|--------|------------------------:|---------------------------------------------:|-------|
| Tracked files | 2,801 | **2,764** (at freeze tip `516d925`; remanifest may +1) | Net after package additions |
| Markdown (`.md`) | 203 | **160** | Net |
| Gross removals (cleanup ledger) | — | **57** paths | See `CLEANUP_LEDGER.csv` |
| Logical bytes removed (gross) | — | **5,106,203** (~4.9 MiB) | Checkout clutter reduction |
| Publication package additions | — | FINAL_RESULTS + 10 PNGs + sidecars + builder | Offsets part of gross removal |

**Gross vs net:** cleanup removed 57 redundant paths (~5.1 MiB logical). Publication packaging then added the author-facing results package and housekeeping sidecars. Net tracked-file reduction vs `cc0adaa` is **37 files** (2,801 → 2,764), not 57 — do not equate gross ledger rows with net tip delta.

## Recovery

```powershell
git fetch origin tag archive/pre-final-cleanup-2026-12-14
git show archive/pre-final-cleanup-2026-12-14:<old_path>
git checkout archive/pre-final-cleanup-2026-12-14 -- <old_path>
```

Local bundle (researcher machine): `%TEMP%\etrack_pre_cleanup_backup\pre-final-cleanup-cc0adaa.bundle`

## Removed / retained

See `CLEANUP_LEDGER.csv`. Unique traces, B3/STEP8 certificates, R-T37/R-T44/R-T43b/R-T28c, residual negatives, and `paper/` were **not** deleted.
