# Phase A checkpoint — Restore reproducibility and bind actual inputs

State: **PASSED**  
Reviewed baseline: `a198f0e87f5e613e612de17729864fd3242107e8`  
Implementation+manifest SHA first fully inspected green: `ad5ee0d2e75564f777ba3eacb6919ffdb3852bfe`  
PASSED checkpoint+manifest SHA also green: `2d1ae3f695bd0050615c343e2f1e4eee17391ae1`  
Implementation commit (pre-manifest): `810d0587976ec518d3d614294416be3ec94e38a3`

## A1 Graph archive / pin — PASSED

- Published GitHub release **`multiroute-graph-v2`** (release_id `472892891`, asset_id `847384821`).
- Published download verified against pin:
  - SHA-256 `9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a`
  - Bytes `22792404`
  - Members match pin (`build_manifest.json`; `road_edges.csv` 397255 rows; `road_nodes.csv` 391653 rows)
  - Local restore of downloaded asset exit 0
- Historical **`multiroute-graph-v1`** retained (release_id `454653118`, 45,583,144 B); not overwritten.
- Linux full workflow restored from  
  `https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/download/multiroute-graph-v2/multiroute_graph.zip`  
  with log lines: `OK: restored and verified 3 members` and `--check-only` `OK: 3 pinned members verified`.
- Log: `phase_a/archive/ARCHIVE_VERIFICATION.json`.

## A2 CI modes — PASSED on exact commit

| Workflow | Commit | Run ID | Conclusion | URL |
|---|---|---|---|---|
| Full reproducibility | `ad5ee0d` | `47924002466` | **success** | https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/47924002466 |
| Lightweight | `ad5ee0d` | `47924002477` | **success** | https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/47924002477 |
| Full reproducibility | `2d1ae3f` | `47927988110` | **success** | https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/47927988110 |
| Lightweight | `2d1ae3f` | `47927988116` | **success** | https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/47927988116 |

### Lightweight (`ad5ee0d`; confirmed again on `2d1ae3f`)
- Pytest job: **433 passed, 7 skipped, 28 deselected**
- Collection log: `tests=440 skipped=7 failures=0 errors=0`
- Manifest job: `VERIFIED ok n=2303` (n=2304 after PASSED checkpoint entry)

### Full reproducibility (`ad5ee0d`; confirmed again on `2d1ae3f`) — all steps success
1. Restore pinned graph from **v2** URL (SHA verified before extraction)
2. Verify graph members (`--check-only`)
3. Unit tests: **458 passed, 7 skipped, 3 deselected** (`full_unit_collection tests=465 skipped=7`)
4. Integration tests: **3 passed, 465 deselected**
5. Mandatory-skip policy: unit `skipped=7 allowlisted=7 unexpected=[]`; integration `skipped=0 unexpected=[]` — **no mandatory/graph tests silently skipped after restore**
6. Adversarial validator/restore tests: **23 passed**
7. Scientific validators: **`n_failed=0`** including **V16**
8. Smoke reproduction: passed (`46 passed` in smoke unit slice)
9. Release manifest verification: `VERIFIED ok`

## A3 Resolved-input provenance — PASSED

- Schema `closeout-a3-v1`; fail-closed weather/terrain/graph digests on `prepare_mission`.
- Covered by adversarial + prepare non-null digest tests (executed in full CI unit suite / dedicated adversarial step).

## A4 Safe reuse — PASSED

- `evidence_reuse.py` (`closeout-a4-v1`) + `historical_runner_policy.py`.
- Authoritative runners fingerprint-aware: stepwise Step 6/7/8.
- Incomplete provenance quarantined; case-id alone never reuses.
- 16 historical runners classified in `inventories/RUNNER_RESUME_CLASSIFICATION.csv`; TAB/figure writes blocked.

## A5 Adversarial tests — PASSED

- Local: `test_closeout_a4_a5_cache_and_reuse.py` + provenance/restore suite **26 passed** before push.
- Remote full CI adversarial step **23 passed**; unit suite includes new cache/reuse tests in the 458 passed set.
- Validator V16 passed remotely.

## Acceptance A

| Criterion | Status |
|---|---|
| Linux restoration from published v2 | **PASSED** (run `47924002466`) |
| Strict pin/members verified | **PASSED** |
| Both CI modes appropriate execution | **PASSED** |
| Positive/negative tests | **PASSED** |
| No silently missing terrain/weather digests in new real preparations | **PASSED** |
| Safe reuse contract implemented and enforced | **PASSED** |
| No mandatory tests silently skipped in full workflow | **PASSED** (skip policy unexpected=[]) |

**Phase A overall: PASSED.**

## Phase B

Not started. Waiting for explicit researcher authorization.
