# Phase D checkpoint — Targeted numerical and physical comparison corrections

State: **PASSED**  
Phase D content commit: `d52d5cd2ab097e050e0c8eebf97fe4a0fed1e52a`  
Checklist/manifest annotation commit: `d7196a6aa430c745d4f184197e20fa40bf5b263f`  
Release-manifest commit with green CI: `b052b1b809a1544b56333717d71403664431d5d2`  
Parent Phase C HEAD: `56f5b1d50a723eaf6aee15a018b758879f3d305d`

## D1 Conservative init policy — PASSED

- Explicit `init_energy_policy`: `legacy_round` (production default) vs `conservative_floor_q`.
- Unit tests: q=1/2/5, fractional SOC, cap/reserve, noninteger battery, boundary; prepared Volvo 50% → **E_truck_init=236**.
- Predeclared **18** keys (3 ODs × I0–I3 + V_settat_larache + V_benguerir_larache).
- Conservative solves: **18/18** with E_init unique `{236}`; **1/18 served** (`casa_marrakech` × `V_settat_larache` unlock retained).
- Legacy 238 historical references documented separately (`D1_LEGACY_REFERENCE.csv`); policies not mixed.

## D2 Equal dispatchable energy — PASSED

- Discrete equality on q=2: volvo_475 @ 80% → 380−48=**332**; CF 600 @ 65.4167% → 392−60=**332**.
- **4/4** OPTIMAL under I2 (Benguerir+Larache); Step7 equal-init / equal-SOC referenced.
- Interpretation: capacity/headroom/taper/regen conditional — not brand superiority.

## D3 Cost claim scope — PASSED

- Reused D1 conservative paired V_* results; **0** optimality reopts (prefer withdraw).
- Unlock: `casa_marrakech` by Settat; **0** jointly served → no paired cost deltas.
- `D3_COST_CLAIM_SCOPE.json`: freeze material claims; **WITHDRAW** minimum-cost superiority; cost = feasible witness only.
- Claim ledger C05/C19/C26 updated.

## D4 Provenance audit — PASSED (analytical)

- Step7 inventory **19/19** present; **0** new solves.
- `D4_SOURCE_LEDGER.csv`, `D4_CONDITIONAL_LIMITATIONS.json` (7 items), `D4_PROVENANCE_AUDIT.md`.
- Refrigeration UC Davis, charging 85% derate assumption, ERA5 hashes, speed/HOS, geography/access covered; unavailable stays limitation.

## Impact ledger

- `inventories/PHASE_D_IMPACT_LEDGER.csv`

## Remote CI (inspected logs, not badge-only)

Packaging SHA verified: `b052b1b809a1544b56333717d71403664431d5d2`  
Final HEAD (post CI-annotation remanifest): `278aa3b0f49e96bae0edcc1ae82cc7c79d47fcc7`

| Workflow | Run | Conclusion | Notes |
|----------|-----|------------|-------|
| Full reproducibility (required) @ b052b1b | [48185131120](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48185131120) | success | Graph restore+verify; unit/integration/adversarial/validators/smoke; release-manifest-verify |
| Lightweight offline unit tests @ b052b1b | [48185130919](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48185130919) | success | pytest + release-manifest-verify |
| Full reproducibility (required) @ 278aa3b | [48190403192](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48190403192) | success | Final HEAD |
| Lightweight offline unit tests @ 278aa3b | [48190403286](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48190403286) | success | Final HEAD |

No unexpected mandatory skips; all inspected job steps succeeded.

## Phase E

Not started. Waiting for researcher authorization.
