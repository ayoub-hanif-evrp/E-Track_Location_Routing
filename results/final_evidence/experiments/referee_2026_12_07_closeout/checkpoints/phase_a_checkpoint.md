# Phase A checkpoint — Restore reproducibility and bind actual inputs

State: **PARTIAL** (not CLOSED). Reviewed baseline and starting HEAD: `a198f0e87f5e613e612de17729864fd3242107e8` (= `origin/main` at session start). Phase A commits: `01f7a97` (implementation), `4c95d5b`/`6fa99d7` (release manifest). Current HEAD: `6fa99d71fa1ff7fc75d9f4f0f7ddb8ac65c02c57`.

## What was executed (not documentation-only)

### A1 Graph archive / pin
- Re-verified local archive `artifacts/multiroute_graph.zip`: SHA-256 `9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a`, 22,792,404 bytes.
- Members match pin: `build_manifest.json` 4,540 B; `road_edges.csv` 74,899,010 B / 397,255 rows; `road_nodes.csv` 19,528,005 B / 391,653 rows.
- Retargeted pin and packer to artifact id / URL **`multiroute-graph-v2`** (same member bytes; historical v1 retained).
- Verification log: `phase_a/archive/ARCHIVE_VERIFICATION.json`.
- Restore negative tests still pass (8) in `tests/unit/test_multiroute_graph_restore.py`.
- **BLOCKER:** `multiroute-graph-v2` release asset is **not published**. No `gh` CLI / `GITHUB_TOKEN` in this environment. No WSL/Docker for a local Linux restore-from-URL check.
- Exact publish action requested from researcher:
  ```powershell
  gh release create multiroute-graph-v2 artifacts/multiroute_graph.zip `
    --title "Multiroute graph CSVs (pinned scientific members)" `
    --notes "SHA-256 9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a; retains v1"
  ```

### A2 CI modes
- Identified exact lightweight failures by removing graph CSVs locally: reproduced **418→ now fixed path**; previously 2 failed:
  - `tests/unit/test_reserve_prepare_propagation.py::test_reserve_15_changes_emin_and_fingerprint`
  - `tests/unit/test_typed_physics_overrides.py::test_cda_override_reaches_prepared_physics`
- Added pytest marker `requires_graph`. Marked graph-dependent modules/tests. Lightweight workflow now runs `pytest -m "not integration and not requires_graph"` and logs collection counts.
- Full workflow URL updated to v2; after restore it still runs all non-integration tests including `requires_graph`, plus skip-policy enforcement.
- Local simulation without graph: **426 passed, 7 skipped, 28 deselected, exit 0**.

### A3 Resolved-input provenance
- New module `scripts/final_evidence/resolved_input_provenance.py` (schema `closeout-a3-v1`) with separate physical / infrastructure / attempt / run identity builders.
- `load_weather` now attaches `resolved_fixture_paths` at load time.
- `MultirouteMissionContext` carries `terrain_hash`, `elevation_dir`, `terrain_profile_version`, `resolved_provenance`.
- `build_path_union_routing_instance` computes DEM directory content hash via `terrain_directory_content_hash` (fail-closed if empty).
- `prepare_mission` builds fail-closed weather/terrain/graph provenance; meta now includes non-null `terrain_hash`, `weather_fixture_sha256`, `resolved_run_identity_sha256` on real preparations.
- Verified by `test_graph_member_provenance_and_prepare_nonnull_digests` (prepare cool/stored casa_rabat).

### A4 Safe reuse
- New module `scripts/final_evidence/evidence_reuse.py` (`closeout-a4-v1`): rejects case-id-only reuse, rejects LIMIT/TIMEOUT as exclusion certificates, requires matching `run_identity_sha256` and requested certificate flags; atomic JSON writer helper.
- Historical runners still contain `done={case_id}` patterns; new authoritative work must use this contract. Impact ledger records this.

### A5 Adversarial tests
- New `tests/unit/test_resolved_provenance_negative.py`: missing weather/DEM fail-closed; one-byte terrain change; ordered geometry vs unordered maps; reuse negatives; positive prepare control.
- Combined with restore tests: **19 passed**.

## Commands / results summary

| Check | Result |
|---|---|
| Lightweight sim (no graph, `not requires_graph`) | 426 passed, 7 skipped, 28 deselected, exit 0 |
| Provenance + restore unit tests | 19 passed |
| Archive member verification | pass (log written) |
| Linux restore from published v2 URL | **not run** (asset unpublished; no Linux) |
| Remote CI on Phase A commit | **pending push/publish** |

## Files changed (principal)
- `.github/workflows/tests.yml`, `.github/workflows/full-reproducibility.yml`
- `data/metadata/multiroute_graph_archive_pin.json` (v2 URL)
- `scripts/pack_multiroute_graph_artifact.py`, `scripts/publish_multiroute_graph_release.md`
- `scripts/final_evidence/resolved_input_provenance.py` (new)
- `scripts/final_evidence/evidence_reuse.py` (new)
- `scripts/final_evidence/protocol_prepare.py`
- `src/morocco_etruck/optimization/{drive_table_cache,multiroute_physics,multiroute_adapter,morocco_adapter}.py`
- `tests/unit/_multiroute_graph.py` and marked graph tests
- `tests/unit/test_resolved_provenance_negative.py` (new)
- Closeout workspace under `results/final_evidence/experiments/referee_2026_12_07_closeout/`
- `prompts/2026-12-07_final_referee_closeout_stepwise.md` (tracked instruction)
- README Start-here status / CI notes

## Acceptance A status
- Linux restoration from published asset: **BLOCKED** (publish + Linux)
- Strict pin/members verified locally: **PASSED**
- Both CI modes appropriate: **PASSED locally**; remote green **PENDING**
- New positive/negative tests: **PASSED**
- No silently missing terrain/weather digests in new real preparations: **PASSED** for `prepare_mission`
- Safe reuse contract implemented and tested: **PASSED** (wiring into every historical runner deferred / recorded)

**Phase A overall: PARTIAL.**

## Authorization needed before Phase A can pass
1. Publish `multiroute-graph-v2` with the exact local archive (command above).
2. Push the Phase A commit to `main` (or authorize) so remote CI runs.
3. Confirm full-reproduction job restores from v2 and is green on Linux.

## STOP
Waiting for researcher approval before Phase B. Do not start B until A blockers are addressed or explicitly accepted as residual with narrowed CI claims.
