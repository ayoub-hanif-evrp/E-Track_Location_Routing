# Phase A checkpoint — Restore reproducibility and bind actual inputs

State: **IN_PROGRESS toward PASSED** (final PASS requires exact-commit remote CI below).  
Reviewed baseline: `a198f0e87f5e613e612de17729864fd3242107e8`.  
Prior Phase A HEAD before this closeout completion: `e14053b6dc5723cb216f21ff2d421917784c0657`.

## A1 Graph archive / pin — PASSED (publish + hash verify)

- Published GitHub release **`multiroute-graph-v2`** (release_id `472892891`, asset_id `847384821`).
- Published download verified against pin:
  - SHA-256 `9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a`
  - Bytes `22792404`
  - Members: `build_manifest.json`, `road_edges.csv` (397255 rows), `road_nodes.csv` (391653 rows) — all member hashes match pin
  - `restore_multiroute_graph.py` exit 0 on downloaded asset
- Historical **`multiroute-graph-v1`** retained (release_id `454653118`, 45,583,144 B) and not overwritten.
- Log: `phase_a/archive/ARCHIVE_VERIFICATION.json`.

## A2 CI modes — PENDING exact-commit remote inspection

- Lightweight excludes `requires_graph`; full workflow restores from v2 URL then runs unit+integration path, validators, smoke, manifest.
- Local no-graph simulation previously: 426 passed / 7 skipped / 28 deselected.
- Remote workflow URLs and counts: **filled after push** in the final PASSED revision of this checkpoint.

## A3 Resolved-input provenance — PASSED

- Schema `closeout-a3-v1`; fail-closed weather/terrain/graph digests on `prepare_mission`.
- Adversarial + prepare non-null digest tests green.

## A4 Safe reuse — PASSED (contract + enforcement)

- `evidence_reuse.py` (`closeout-a4-v1`) + `historical_runner_policy.py`.
- Authoritative active runners wired to `decide_resume` / `attach_reuse_metadata`:
  - `stepwise_step6_matched_terrain_and_reserve.py`
  - `stepwise_step7_physical_geo.py`
  - `stepwise_step8_reconcile_evidence.py`
- Incomplete provenance → quarantine; case-id alone never yields reuse.
- 16 historical case-id resume runners classified in `inventories/RUNNER_RESUME_CLASSIFICATION.csv` and blocked from writing under `results/final_evidence/tables/` and `figures/` via `guard_authoritative_write`.

## A5 Adversarial tests — PASSED locally

- `tests/unit/test_closeout_a4_a5_cache_and_reuse.py`: stale terrain/weather/graph/vehicle/solver cache miss; same case-id changed identity rejects resume; LIMIT not certificate; historical write guard; tampered-trace identity.
- Combined with provenance/restore suite: **26 passed**.
- Validator **V16** incomplete-provenance admission check: **passed**.

## Acceptance A (interim)

| Criterion | Status |
|---|---|
| Linux restore from published v2 | pending remote full workflow |
| Pin/members verified (local + published download) | PASSED |
| Both CI modes | pending remote |
| Positive/negative tests | PASSED locally |
| Non-null digests on new real preparations | PASSED |
| Safe reuse enforced on authoritative runners + historical blocked | PASSED |

**Do not declare Phase A PASSED until remote workflow section below is filled with green runs on the exact commit.**

## Remote CI (to be completed after push)

- Exact commit SHA: _pending_
- Full reproducibility workflow URL: _pending_
- Lightweight tests workflow URL: _pending_
- Mandatory test skip audit: _pending_

## Phase B

Not started. Waiting for researcher authorization after Phase A PASSED.
