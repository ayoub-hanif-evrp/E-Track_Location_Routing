# Scientific closure status (final gates)

Baseline experimental depth: `4af9259e66b8db5537ca676ae7ab7012c81efd87`.  
Reference HEAD for 2026-11-28 closure start: `70e7bfecb5906d76aaa3938586c686be48aa2097`.  
No manuscript writing; no geo/algorithm expansion.

| Gate | Status | Authoritative evidence |
|---|---|---|
| P0 10 t Casa–Agadir conflict | **RESOLVED** | Speed-policy patch mismatch; patched OPTIMAL matches P6 (`payload_conflict_p0/`) |
| P0.1 HOS floor/ceil | **CLOSED** | `hos_step_limits_from_minutes`; ts=2 → (135, 23, 270); unit tests ts∈{1..7} |
| P0.2 Casa–Tangier waiting | **REINTERPRETED** | WAIT-stripped physical itinerary schedule-ok; withdrawn “mostly physical mandatory WAIT”; see `P0_2_casa_tangier_waiting_notes.md` |
| P0.3 / P1 time discretization | **CLOSED** | Historical ts=5 `R-T02` labeled; corrected rescreen + Volvo MA recovery @ ts=2/1 |
| P1 protocol drift | **CLOSED** | `protocol_prepare.py`; `experiment_protocol_compatibility.csv`; ts=2 refrig/battery/payload reruns |
| P2 direction-blind | **BOUNDED ≤56** | `direction_blind_missions.csv` / R-T27*; surrogate ≠ real charger |
| P3 payload/SOC envelope | **BOUNDED ≤64+≤24** | R-T28*; tested points only; LIMIT_REACHED ≠ bound |
| P2 constant vs taper charging | **CLOSED** | 3 missions; Volvo discrete 45 vs 55 min; continuous offline table; R-Fig12; net≠grid labels |
| P3 geometry / DEM | **CLOSED** | 45/45 itineraries; 0 missing geom; steep 23%/2.61 m documented |
| P4 Settat–Benguerir paired | **CLOSED** | Coverage ≠ efficiency; paired ties; SOC preference reverse @ ts5 |
| P5 release integrity | **PASSED** | LF remanifest; local verify n=377; Linux CI `release-manifest-verify` **success** on `fd1832c` |
| P6 figures/tables package | **CLOSED** | D1–D6 + R1–R14 regenerated; R-Fig10b corrected; R-Fig13b A/B access map; catalog `R-T00` |
| P7 literature / claims | **UPDATED** | `P9_literature_comparison_matrix.*`; `claim_to_evidence_ledger.csv` |

Executable validation (2026-11-28): **ALL_PASSED**. Manifest verify: **PASSED** (n=363).

Epistemic rule: do not force favorable results; label historical ts=5 vs corrected ts=2 separately.  
Casa–Tangier: do **not** claim waiting is legally/physically mandatory merely because coarse search inserted WAIT.
