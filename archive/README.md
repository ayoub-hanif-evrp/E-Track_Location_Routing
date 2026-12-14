# Archive — recovery index

Historical scripts and reports under this folder are **not** current Path A authority. For the full pre-cleanup tree, use the immutable Git tag.

## Pinned baseline (pre final-freeze cleanup)

| Item | Value |
|------|--------|
| Tag | `archive/pre-final-cleanup-2026-12-14` |
| Commit | `cc0adaa10ac715adb61861e5ada5496efff475fa` |

### Restore a single removed file

```powershell
git checkout archive/pre-final-cleanup-2026-12-14 -- path/from/CLEANUP_LEDGER.csv
```

### Inspect bytes without checkout

```powershell
git show archive/pre-final-cleanup-2026-12-14:results/final_evidence/validation/SCIENTIFIC_CLOSURE_STATUS.md
```

### Restore entire tree at baseline (new worktree)

```powershell
git worktree add ../E-Track_pre_cleanup archive/pre-final-cleanup-2026-12-14
```

## Active authority after cleanup

- Primary results: `results/final_evidence/publication/README.md`
- Provenance / QA: `results/final_evidence/publication/PROVENANCE_AND_QA.md`
- Machine-readable registry: `results/final_evidence/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`
- Cleanup ledgers: `results/final_evidence/manifests/`

## This folder

| Path | Contents |
|------|----------|
| `historical_results/` | Former `results/paper_campaign/` and `results/validation/` (not current authority) |
| `historical_scripts/` | Early benchmark / sensitivity runners (superseded) |
| `historical_reports/` | Pre–Path A campaign writeups |