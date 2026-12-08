# Phase C checkpoint — Terrain first-failure diagnosis and matched robustness

State: **PASSED**  
Phase C content commit: `14784a0d311db30bb503633e768d9dcf7227f113`  
Checklist/manifest annotation commit: `a178db46459f08756dd161def97904ed2beb6f78`  
Release-manifest commit with green CI: `ec8eb09459b8a4eece102fc8eed7df88f72b6a9e`  
Parent Phase B HEAD: `81ff69e305bb4d7dd6d3e4d774cb281692970e66`

## C1 First-failure segment localization — PASSED

- Chainage-aligned table: `phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv` (32622 rows).
- Arc verification True (`C1_ARC_ID_VERIFICATION.json`):
  - Southbound first failure: `4cdd8ccfa29a6839` (parent DEM `f3860037def5a311`)
  - Northbound first failure: `de460fd517a844be`
  - Anchor `64f3faedd8750af7` is **not** first failure
- MA30/MA90 fixed-itinerary: `peak_motor_power_exceeded`; stored replays OK.
- Control: `casa_marrakech` micros in `C1_CONTROL_SUCCESS_SEGMENTS.csv`.

## C2 Elevation / road-context search — PASSED (unresolved pavement)

- Classification: `unresolved_real_road_grade_modeled_terrain_sensitivity`
- No independent pavement grade reference; GLO-30 retained as modeled DSM sensitivity only.
- Artifacts: `C2_ELEVATION_SEARCH_LOG.csv`, `C2_CLASSIFICATION.json`.

## C3 Adaptive-climb diagnostic (non-production) — PASSED

- Protocol: `C3_ADAPTIVE_CLIMB_PROTOCOL.md`; `production_adapt_flag=false`.
- Results: **8/18** OK (`C3_ADAPTIVE_CLIMB_RESULTS.csv`).
- Agadir MA30/MA90 remain `peak_motor_power_exceeded` under adapt.
- Mode shifts: `agadir_casa` stored (fail→OK); `casa_marrakech` MA30 (fail→OK).

## C4 Matched terrain bounds + C08 — PASSED

- Product A (MA30 vs MA90, 20 keys): both=3, ma90_only=2, ma30_only=0, neither=15.
- Product B (stored+MA30+MA90): fully matched=20; intersection verified=3.
- Fixed-itinerary replay: 8/18 OK.
- Claim ledger C08 corrected to matched counts.

## C5 Exposure screen + bounded expansion — PASSED

- Screened **136** infra-tagged keys; decision `execute_12_expansion_cells`.
- Executed **12/12**; **1 served**.
- ODs: `marrakech_agadir` / `agadir_marrakech` within budget (300s/1e6; escalation allowed).

## Impact ledger

- `inventories/PHASE_C_IMPACT_LEDGER.csv`

## Remote CI (inspected logs, not badge-only)

Exact SHA verified: `ec8eb09459b8a4eece102fc8eed7df88f72b6a9e`

| Workflow | Run | Conclusion | Notes |
|----------|-----|------------|-------|
| Full reproducibility (required) | [48164017012](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48164017012) | success | Graph restore+verify; unit/integration/adversarial/validators/smoke; release-manifest-verify |
| Lightweight offline unit tests | [48164017117](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/48164017117) | success | pytest + release-manifest-verify |

No unexpected mandatory skips; all inspected job steps succeeded.

## Phase D

Not started. Waiting for researcher authorization.
