# Baseline audit — publication validation 2026-12-13

**Reviewed baseline SHA:** `33dd879e8a8479bd96ac89aa5bef1912387b4730` (`main`)  
**Campaign branch:** `research/targeted-publication-validation`  
**Preservation:** Path A methodology, MRLS, physical models and principal protocol unchanged unless researcher authorizes a correction.

## Independent recount (R-T37)

| Quantity | Observed | Spec reference | Match |
|---|---:|---:|---|
| Panel rows | 224 | 224 | yes |
| Distinct physical keys | 136 | 136 | yes |
| Directional ODs | 14 | 14 | yes |
| Served rows / keys | 166 / 97 | 166 / 97 | yes |
| Infeasible rows / keys | 58 / 39 | 58 / 39 | yes |
| Refrigeration on | 224/224 | on | yes |
| Explicit respiration | 0 W (224/224) | 0 W | yes |
| Energy-only | SKIPPED 224/224 | SKIPPED | yes |
| Payload / weather / q / ts / reserve | 5.3 t / cool / 2 / 2 / 10% | same | yes |

Physical key = `vehicle_key|od_id|soc_frac|payload_kg|infra_tag`.

## Authoritative closeout evidence

| Artifact | Count |
|---|---|
| B3 verified feasible witnesses | 97/97; optimality_proven_current = 0/97 |
| B2 nonlinear oracle | 38/38 AGREE |
| R4 negative identity | 0/39 full resolved; 39/39 qualified incomplete (missing terrain/weather digests) |
| C4 three-profile | fully matched 16; stored missing 4; intersection 3 |
| C4 fixed itinerary | 18 replays: 8 pass / 10 fail |
| Graph pin multiroute-graph-v2 | SHA `9c55942a…`; local members verified |

## Gaps that motivate this campaign

1. Historical negatives lack complete terrain/weather identity → not fresh current infeasibility certificates.
2. Unlock necessity claims need paired current negative + verified positive under identical non-infra treatments.
3. Speed/adaptation semantics vs C3 terrain failures need an explicit crosswalk (no silent production change).
4. Refrigeration is enabled but respiration is zero on the primary panel; existing hot/thermal families need paired reuse audit before new solves.
5. No pavement-grade independent measurement; DEM products remain sensitivity, not surveyed road geometry.
6. External vehicle-energy validation is Level C / partial; Level A matched telemetry not in repo.

## Graph restore

`python scripts/final_evidence/restore_multiroute_graph.py --check-only` → OK (3 pinned members).

## Decision log

- Reuse existing B2/B3/C4/R4/R-T28c results; do not regenerate primary panel.
- New runs only as versioned PV treatments under the Section 9 budget cap.
- `paper/` remains untouched.
