# Unlock mechanism report (FC1)

**Generated:** 2026-12-14T13:33:55.840703+00:00  
**Git:** `9eeb55c761e0a9943356f127f7db5f0df186961c`  
**New solver invocations:** 0 (B3 witness replay only)

## Counts

| Class | n |
|---|---:|
| STRICT_INFRA_UNLOCK (residual identity continuous) | 7 |
| STRICT_COMMON_PROTOCOL_UNLOCK (fresh pred/succ compatible; residual era mismatch) | 0 |
| QUALIFIED_STRUCTURAL_PAIR | 0 |
| UNRESOLVED_PAIR | 0 |
| Total accounted | 7 |

## Method

1. Fresh `prepare_mission` for predecessor and successor under identical non-infra protocol.
2. Component crosswalk of physical digests, terrain, weather, vehicle/fridge, grids, speed.
3. Replay stored B3 discrete actions into the **fresh successor** pack via `certify_witness`.
4. FC positive admission requires auth + discrete + continuous + independent HOS + delta-site charge.
5. Residual predecessor must remain provenance-complete `current_restricted_infeasible`.
6. Prior residual digest equality to B3 `physical_preparation_sha256` is **not** used (schema mismatch).

## Necessity language

Necessity is relative to the declared predecessor station set, restricted model and mission only —
not global optimality or real-world irreplaceable infrastructure.

## Pair table

See `UNLOCK_REPLAY_CERTIFICATES.csv`.
