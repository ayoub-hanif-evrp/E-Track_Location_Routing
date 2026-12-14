# Focused closure baseline and plan — 2026-12-14

**Branch:** `research/focused-closure-2026-12-14`  
**Audited reference HEAD:** `9eeb55c761e0a9943356f127f7db5f0df186961c`  
**Freeze UTC:** recorded at campaign start  
**Preservation:** Path A / MRLS / physical models / production protocol / `paper/` untouched. No merge to `main` without authorization.

## Evidence hierarchy (recounted from raw records at freeze)

| Item | Value |
|---|---|
| Panel | 224 rows, 136 distinct keys; 166 served rows / 97 served keys |
| Residual negatives | 39/39 provenance-complete INFEASIBLE; termination `infeasible_frontier_exhausted` |
| Residual unlocks (prior) | 7/7 structural paired; 0/7 digest-equal (schema+era mismatch) |
| B3 positives | 97 verified_feasible_witness |
| Budget used | PV 39 + residual 39 = **78**; remaining ceiling **41** of 119 |

## Known audit findings to verify (not assumed true)

1. Residual compared `resolved_physical_identity_sha256` to B3 `physical_preparation_sha256` (= preparation fingerprint) — different constructions.
2. Residual `_evaluated_run_identity` used empty `effective_station_powers_kw` / `hos_rest_nodes`.
3. Prior energy “independence” imported production `compute_forces`; Volvo yaml path wrong.
4. Residual adversarial tests partially tautological (`or True`).
5. Terrain fixed-itinerary already corrected in residual; do not relabel.

## Predeclared work order

1. FC1 seven unlock common-protocol identity + witness replay (0 solves preferred).
2. FC2 certification semantics + real adversarial tests (0 solves).
3. FC3 independent analytical energy both vehicles (0 solves).
4. FC4 matched thermal + optional finer grid (≤8+6 if needed).
5. FC5 terrain/access/external (0 solves).
6. FC6 sentinel ablations + math note (≤9 if needed).
7. Referee matrix + final handover.

## Sentinel keys (frozen before new outcomes)

1. `eactros_600|agadir_casa|0.8|5300.0|I3`
2. `volvo_475|rabat_tangier|0.8|5300.0|I2`
3. `eactros_600|casa_marrakech|0.5|5300.0|I1`
4. Control: largest verified reserve margin, no charge, from B3/panel (selected by explicit rule in `SENTINEL_SELECTION.json`)

## Budget policy

Hard remaining: **41**. Prefer reuse/replay. Log every solver call. No third 39-negative blanket rerun. No 97-optimality campaign.
