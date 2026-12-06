# Clean-checkout verification record (Step 10, S10-05 / EXP-S10-06)

Release commit: `fc9e77dfc3db566fb1622360b1f34813fa58dbaf` (after the cleanup; previous release commit `eb955a4a907a14f301f83d0eb51df4edd6c36095`)
Release manifest: `results/final_evidence/manifests/release_manifest_sha256.json` (2292 artifacts, generated from commit `79000bb0d4663dff7b3c0356f321ccdaf6f8ec73`, the commit before the manifest commit)

Cleanup between `eb955a4` and `fc9e77d`: removed the byte-identical duplicate `experiments/referee_2026_11_28/hgv_access_edge_audit.csv` (22.4 MB; the copy in `tables/dataset/` remains), removed the unreferenced `scripts/final_evidence/lf_normalize_status.py` and `normalize_scientific_lf.py`, and commented out 15 dead commands in the README historical section. A fresh clone at `fc9e77d` with a new locked venv re-checked: manifest verify (exit 0, 2292 artifacts), restore from archive (0), check-only (0), negative and restore tests (23 passed), validators (15 of 15), smoke reproduction (pass), 447 non-integration tests collected, clean status. The full unit and integration suites were not re-run after the cleanup; they last ran at `b50f760`, and neither test nor source files changed since.

Full test, validator and smoke run: at `b50f7600ab24af5ed07b2dfc255f4b86436d7d8c`. Between `b50f760` and `eb955a4` the only changed files are documentation, trackers, the validation records and the manifest (`git diff --name-only b50f760 eb955a4` lists no scripts or source). The release-asset correction that produced `eb955a4` is documented below.

This record is excluded from the manifest because it is written after the release commit. The machine-readable form is `clean_checkout_verification.json` in the same folder.

## Scope and limits

- Platform: Windows 11 (NT 10.0.26300), Python 3.12.10. A Windows clone is not a Linux checkout.
- Linux clean checkout: **not run** (no WSL or Docker on this machine).
- Remote CI (`.github/workflows/full-reproducibility.yml`): **not run** (no push; `gh` unavailable).
- Release `multiroute-graph-v1` exists (published 2026-11-22) but its asset is a different archive (SHA-256 `8fd9bd0cd1671a2b10e623846269c24cf4bf4e6e14ab97648860594907bc2598`, 45,583,144 bytes). The pinned archive is **not published**. This clone restored from the local pinned archive `artifacts/multiroute_graph.zip` (SHA-256 `9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a`).
- Remote repository is public (`private=false`). Nothing was pushed.

## Procedure

1. `git clone` of the local repository into a temporary directory, then `git checkout --detach b50f760...`.
2. `git status` empty.
3. `python -m venv .venv`; `pip install -r requirements-lock.txt`; `pip install -e ".[dev,dem,extract]"`. `morocco_etruck` resolves inside the clone.
4. Copy the archive into `artifacts/`; `verify_release_manifest.py --git` (read-only).
5. `restore_multiroute_graph.py --archive` then `--check-only`.
6. Tamper test: append one line to `README.md`; `verify_release_manifest.py --git` must exit nonzero; revert with `git checkout`; verify exits 0 again.
7. Unit suite, integration suite, each with `check_test_skips.py`.
8. Negative validator and restore tests; `validate_final_evidence.py`; `smoke_reproduce.py`.
9. `git status` after each stage.

## Results

| Check | Exit | Result |
|---|---|---|
| Clean at checkout | - | 0 entries |
| Manifest verify (`--git`) | 0 | VERIFIED ok, 2295 artifacts, git blob comparison |
| Restore from archive | 0 | 3 pinned members restored and verified |
| Restore `--check-only` | 0 | OK |
| Status after verify and restore | - | 0 entries |
| Tamper (README append) verify | 1 | byte_count_mismatch and hash_mismatch reported |
| Verify after revert | 0 | VERIFIED ok |
| Unit suite | 0 | 440 passed, 7 skipped (allowlisted `generator_absent`), 3 deselected, 0 unexpected skips |
| Integration suite | 0 | 3 passed, 0 skipped |
| Negative validator + restore tests | 0 | 23 passed |
| Validators V00-V15 | 0 | 15 of 15 checks, 0 failed |
| Smoke reproduction | 0 | HOS oracle 46 passed; representative replay `replay_ok` true; min SOC diff 8.3e-17 |
| Status after tests and smoke | - | 0 entries (test and smoke outputs are under the git-ignored `artifacts/`) |
| Tracked files with CRLF | - | 0 |
| Re-check at `eb955a4` (fresh clone): clean at checkout | - | 0 entries |
| Re-check: manifest verify (`--git`) | 0 | VERIFIED ok, 2295 artifacts |
| Re-check: live `--url` restore from release `multiroute-graph-v1` | 3 | Archive SHA-256 mismatch (`8fd9bd0c...`, not the pin); nothing extracted; tree clean |
| Re-check: restore from local archive, then `--check-only` | 0 | 3 pinned members verified; tree clean |

## Status

S10-05 is **PARTIAL**. The Windows fresh-clone check passed. The Linux clean checkout and remote CI are still required by the spec.
