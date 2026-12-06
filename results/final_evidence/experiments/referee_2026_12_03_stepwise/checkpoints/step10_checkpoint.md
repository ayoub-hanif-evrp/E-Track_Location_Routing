# Step 10 - Reproducibility, clean release, final closure

State: **PARTIAL** (not closed). Steps 1-9 remain PASSED. Step 10 cannot be marked PASSED: the required remote CI has not run, the release `multiroute-graph-v1` serves a different archive from the pinned one, the clean checkout was verified on Windows only, and branch protection has no evidence.

Commits in this step (in order):
- `fa023d9` graph archive packer builds members from committed blobs; pin regenerated.
- `49da7ca` registry refreshed for the new archive pin.
- `72c8730` release manifest (superseded; see below).
- `8f398a7` verification outputs moved to git-ignored `artifacts/verification/`; unit count corrected to 440; S10-05 partial clean-clone record.
- `b50f760` release manifest regenerated from committed blobs at `8f398a7`. Full suites, validators and smoke were run in a fresh clone at this commit.
- `4b54ac9` correction of release-asset status (README, report, index, trackers). No code change.
- `79000bb` cleanup: removed the byte-identical 22.4 MB `hgv_access_edge_audit.csv` duplicate under `experiments/referee_2026_11_28/`, two unreferenced LF-normalizer scripts, and annotated 15 dead README commands. Registry unchanged.
- `fc9e77d` release manifest regenerated at `79000bb` (2292 artifacts). **Current release commit.** Re-checked in a fresh clone (manifest, restore, negatives, validators, smoke, status); full suites not re-run since `b50f760` (no test or source file changed).
- `eb955a4` release manifest regenerated from committed blobs at `4b54ac9`. Superseded by `fc9e77d`. `git diff --name-only b50f760 eb955a4` lists only documentation, trackers, validation records and the manifest. A fresh clone at `eb955a4` re-verified the manifest, ran the live `--url` restore (exit 3), and restored from the local archive (exit 0, check-only 0).
- Later commits in this step only change excluded files (checkpoint, trackers, `validation/clean_checkout_verification.*`). They are checked with `verify_release_manifest.py --git`.

Superseded: release commit `72c8730` (manifest at `49da7ca`) was verified in a first clean clone and then superseded, because the README/report counts and the smoke output path were corrected after it. Release commit `b50f760` was superseded by `eb955a4` because the release-asset status in the documents was wrong.

## Requirement status

| ID | Status | Basis | Blocker / gap |
|---|---|---|---|
| S10-01 | PARTIAL | `.github/workflows/full-reproducibility.yml` (`full-reproduction` job) written; YAML parses. Local restore tests pass (8). | No remote run. Release `multiroute-graph-v1` asset (45,583,144 bytes, SHA-256 `8fd9bd0c...`) is not the pinned archive, so `--url` restore fails with exit 3. `gh` unavailable. |
| S10-02 | PARTIAL | `requirements-lock.txt` (47 pins) installed in a fresh venv in two clones; one-command smoke passes; skips classified. | Windows only. Linux wheel availability not verified. |
| S10-03 | PARTIAL | Validators V01-V15 pristine 15/15; adversarial tests 15/15; V15 single-protocol check added. | Stale DEM/weather digest validation not implemented. |
| S10-04 | PASSED | `FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json` (48 entries), `FINAL_RESEARCH_EVIDENCE_INDEX.md`, README Start-here section. `paper/` untouched. | CITATION.cff and LICENSE not created (rights and approval not confirmed). |
| S10-05 | PARTIAL | Release manifest generated from committed blobs (2295 artifacts) at `b50f760`; fresh Windows clone verified: manifest read-only verify, restore, clean status, tamper nonzero exit, unit/integration, validators, smoke. | No Linux checkout; no remote CI. |
| S10-06 | PASSED | `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv` (28 claims), `FINAL_REFEREE_RESOLUTION_MATRIX.csv` (63 rows), `FINAL_TECHNICAL_VALIDATION_REPORT.md`, index. Limitations explicit. | None for the ledger deliverables. |

## Verification at the full-suite commit (`b50f760`, Windows, locked env; code unchanged at `eb955a4`)

- Unit suite (not integration): 440 passed, 7 skipped (all allowlisted `generator_absent`), 3 deselected, 0 unexpected skips.
- Integration suite: 3 passed, 0 skipped.
- Negative validator and restore tests: 23 passed.
- Validators V00-V15: 15/15 checks, 0 failed.
- Smoke reproduction: HOS oracle 46 passed; representative replay (eActros 600, casa_marrakech, 50%, I1) `replay_ok` true; min SOC diff 8.3e-17.
- Record: `results/final_evidence/validation/clean_checkout_verification.md` and `.json`.

## Corrections made in this step

- The unit count in the README and technical report was 425. The collected count is 447 non-integration tests, with 440 passed. The 425 predates the 15 negative-validator tests.
- The smoke script and test commands wrote tracked files or repo-root files. Outputs now go to git-ignored `artifacts/verification/`. The committed smoke log under `step10/` is the record of the Step 10 run and is not overwritten.
- The old `validation/clean_checkout_verification.*` (838 artifacts) referred to an earlier manifest and was replaced.
- `artifacts/multiroute_graph.json` is an untracked sidecar with no writer in the repo. Its content matches the pin. It is not part of the release and sits under the git-ignored `artifacts/`.

## Operational notes

- Re-running `smoke_reproduce.py` or the test commands writes only under `artifacts/` and does not change the tree.
- The release manifest must be regenerated only from a clean committed tree (`generate_release_manifest.py` refuses otherwise). Verify with `verify_release_manifest.py --git`.
- Do not run `stepwise_step9_margins_and_figures.py inspect` or `all`; these overwrite the Step 9 human-review log.

## Blockers to closing Step 10

1. Remote CI (`full-reproduction` job, lightweight CI) has not run. Requires push, which needs authorization.
2. The pinned archive (SHA-256 `9c55942a...`, 22,792,404 bytes) is not what the `multiroute-graph-v1` release URL serves (`8fd9bd0c...`, 45,583,144 bytes). The workflow's `--url` restore therefore fails with exit 3 until the pinned archive is published. Publishing replaces or adds a public release asset, so it needs author approval.
3. Linux clean checkout not run. No WSL or Docker on this machine.
4. Branch protection not applied or evidenced.
5. S10-03 gap: stale DEM and weather digest validation not implemented.
6. Northbound PASS 2 generators absent: 7 allowlisted skips.
7. Author and institution confirmation for LICENSE, CITATION.cff and DOI. Not created.

## Limitations carried into the final ledgers

See the README "Known limitations" section and `FINAL_TECHNICAL_VALIDATION_REPORT.md`. In summary: constructed equally weighted OD scenarios; hypothetical charging sites; simplified single duty; no legal compliance; no Moroccan truck or refrigeration calibration; steady respiration heat load; large terrain sensitivity (matched MA30/MA90 gives 8 OPTIMAL / 32 INFEASIBLE of 40 cells); restricted finite graph; raw OSM PBF absent; northbound PASS 2 generators absent.

## Manuscript

`paper/` was not edited. The manuscript is non-authoritative and may be stale.

## Next action for the user

Decide two things. (a) Whether to push: the repository is public (`private=false`), and `origin/main` is 17 commits behind this branch, so pushing publishes the Step 5-10 work. I did not push, because that exposure was not clearly authorized. A branch push would trigger CI, and the `--url` restore step would then fail until (b) is done. (b) Whether to publish the pinned archive as a release asset, which changes a public asset. Without these, Step 10 remains PARTIAL.
