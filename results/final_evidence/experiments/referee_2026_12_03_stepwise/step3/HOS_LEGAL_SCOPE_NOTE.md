# Step 3 — HOS legal scope and physical-time audit (S3-06)

Accessed sources and model scope for the single-duty continuous-break policy.
This is **not** a legal compliance certificate.

## Modelled policy (unchanged in Step 3)

| Resource | Physical threshold | Discrete rule | Code |
|---|---|---|---|
| Continuous driving | 270 min (4.5 h) | `floor(270 / ts)` steps | Art. 18 screen |
| Daily driving | 540 min (9 h) | `floor(540 / ts)` steps | Art. 17 screen |
| Qualifying break | 45 min unbroken | `ceil(45 / ts)` steps | Contiguous CHARGE+WAIT at rest nodes |
| Mission deadline | 20 h elapsed | `deadline_steps` | Search horizon, **not** daily rest |

Policy assumptions retained and documented:

- Single-duty missions; departure immediately after an assumed completed daily rest.
- Qualifying break is a **contiguous** ≥45 min CHARGE/WAIT block at a declared rest node.
- Decree 2-10-314 Art. 19 permits **split** breaks (≥15 min components); the model is therefore **conservative**, not equivalent to the full legal break options.
- Attended charging at a rest node **is credited** toward the contiguous break (explicit model assumption). A stricter no-rest-credit-for-attended-charging policy was not adopted as a production default; it remains available as a sensitivity if a central claim depends on it.
- Unattended charging / parking eligibility of hypothetical sites is assumed when the node is listed in `hos_rest_nodes`.
- No overnight (Art. 16) daily-rest reset, no weekly rest, no fleet coupling.
- The 20 h search deadline does **not** prove a 12 h daily-rest duty window.

## Source check (Decree 2-10-314)

- Official bulletin reference used by the project: BO 5878 bis,
  https://www.sgg.gov.ma/BO/bo_fr/2010/bo_5878-bis_fr.pdf
- Access date for this note: 4 December 2026 (URL recorded; PDF content not
  re-parsed in this step beyond the previously verified Art. 15–19 screening
  thresholds already encoded). Amendments after 2010 are not exhaustively
  audited here; claims remain scoped to the modelled single-duty screen.

## Physical-time vs discrete-time

- Physical HOS audit uses wall-clock DRIVE/CHARGE/WAIT durations (seconds with
  clear tolerance in `operational_schedule` when `use_physical_times=True`).
- Discrete search uses step counts under floor/ceil rounding.
- A physical **44 min** stop is **not** a qualifying break under the model:
  at `ts=5` it is only 8 discrete steps (40 min); reset requires 9 steps (45 min).
  At `ts=2`, ceil(45/2)=23 steps = 46 physical minutes for a discrete qualifying break.
- Physical witness status and discrete certification are distinct flags.

## Historical witnesses reproduced (numbers)

1. **Volvo Marrakech–Agadir** energy-optimal DRIVE arcs: physical sum
   **265.615779 min < 270**; per-arc ceil at 5 min → **285 min > 270**
   (ops infeasible under HOS-in-search); at 2 min and 1 min discrete sums
   ≤ 270 (feasibility restored). Source: `tests/unit/test_hos_time_discretization_ceil.py`
   and `experiments/volvo_ops_diagnosis/mechanism_notes.md`. Binding mechanism:
   continuous-driving / break eligibility, **not** Art. 17 daily driving.

2. **Casablanca–Tangier** I2/I3 @ 80% eActros: physical drive ≈ **266.15 min < 270**.
   WAIT-stripped frozen DRIVE+CHARGE itinerary remains a **physical schedule
   witness**; discrete replay of the stripped itinerary fails (lattice mismatch).
   Coarse-grid search still inserts CHARGE+WAIT under discrete HOS; that does
   **not** prove physically mandatory waiting.
   Source: `experiments/closure_2026_11_28/casa_tangier_hos_witness/P0_2_casa_tangier_waiting_notes.md`.

## Independent physical-second search clock

A production change to a continuous-second search clock was **not** adopted.
Reasons: (i) the corrected floor/ceil discrete policy already restores the
documented boundary witnesses at 2 min; (ii) a new solver architecture is out
of Step-3 scope; (iii) residual conservative exclusion is the ceil-break
padding (e.g. 46 vs 45 min at ts=2) and the contiguous-break restriction vs
Art. 19 splits. Documented limitation, not claimed eliminated.
