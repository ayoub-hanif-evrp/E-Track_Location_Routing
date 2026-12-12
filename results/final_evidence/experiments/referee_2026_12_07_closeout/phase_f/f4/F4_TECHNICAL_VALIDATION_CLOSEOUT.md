# F4 Technical validation closeout (current)

**Status:** RESIDUAL PACKAGING COMPLETE — freeze tip after remanifest (see handover).  
**Supersedes (historical):** `results/final_evidence/FINAL_TECHNICAL_VALIDATION_REPORT.md` (Step 10, PARTIAL).  
**Companions:** `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FINAL_REFEREE_RESOLUTION_MATRIX.csv`, `FINAL_RESEARCH_EVIDENCE_INDEX.md`, `FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`, `phase_f/f4/F4_SCOPE_DISTINCTIONS.md`, `phase_f/f4/F4_SUMMARY.json`.

This report is **not** a manuscript. `paper/` is non-authoritative and untouched.

## 1. Classification schema (F4)

| Disposition | Meaning |
|---|---|
| `SUPPORTED_WITHIN_RESTRICTED_MODEL` | Holds under the implemented finite restricted model |
| `VERIFIED_PHYSICAL_WITNESS` | Declared-infra continuous/discrete replay + independent HOS clocks |
| `CURRENT_FINITE_MODEL_OPTIMUM` | Fresh optimality proof on identical inputs (**unused**; 0/97) |
| `CONDITIONAL_SENSITIVITY` | Depends on terrain/weather/policy/pack assumptions |
| `WITHDRAWN` | Not an active claim |
| `UNRESOLVED` | Required empirical evidence unavailable after search |

## 2. Central counts (authoritative)

- Panel: **224** rows / **136** keys / **14** ODs; served **166** / **97**; infeasible **58** / **39**.
- Coverage ladder (served ODs/14): eActros 80% **11/12/13/14**; stressed **9/11/12/13**; Volvo 80% **9/10/11/11**; stressed **7/7/8/8**.
- **B2:** **38/38 AGREE** (status+objective+arrival+replay); T13 taper slower than T13b; LIMIT ≠ AGREE.
- **B3:** **97/97** `verified_feasible_witness`; **97/97** independent HOS clocks; `optimality_proven_current=0`.
- **C4:** three-profile fully matched **16**; stored missing **4**; robust intersection **3**.
- **R4:** **39/39** scalar/protocol compatible; **0** full resolved-identity verified (missing terrain/weather digests); preserved as `preserve_qualified_incomplete_identity`.
- **Payload envelope:** authoritative `R-T28c` — **2** LIMIT→OPTIMAL replacements (eActros 10 t, 80% SOC, casa_agadir & casa_tangier); **1** unresolved LIMIT preserved.

## 3. Verification layers

1. Software — unit/integration, B2 fixtures, dominance gates, adversarial negatives, V17–V23.
2. Scientific — E1 recount, B3 certificates, C4 matched terrain, D1–D3, authoritative payload merge.
3. Byte integrity — multiroute-graph-v2 pin, release manifest, Linux GHA on the packaging tip.

## 4. Terrain sensitivity (prominent)

Agadir first-failure arcs under MA30/MA90 exhibit `peak_motor_power_exceeded`. Pavement grade remains unresolved (C2). Results are **CONDITIONAL_SENSITIVITY**, not calibrated physical impossibilities.

## 5. Explicit limitations

Constructed ODs; hypothetical sites; restricted finite model; DEM terrain without pavement validation; steady respiration TRU; limited weather; no field calibration; no queues/fleet/global placement; no LICENSE/CITATION/DOI without authorization; R4 certificates lack terrain/weather digests.

## 6. STOP

Residual packaging corrections only. No further research campaign. Manuscript writing is reserved for the researcher.
