# Referee final corrective campaign — experiment inventory

**Baseline commit:** `cb860a37476801fcf2a7475b4dede9fe212919bd`  
**Campaign root:** `results/final_evidence/experiments/referee_2026_11_29/`  
**Prompt:** `prompts/2026-11-29_referee_final_corrective_campaign.md`

## Solver budget (frozen before expensive runs)

| Tier | Wall | Expansions | Cap |
|---|---|---|---|
| Routine | 300 s | 1e6 | all new cells |
| Escalation | 600 s | 2e6 | central unresolved |
| Max | 1200 s | 5e6 | ≤8 central cases |
| Aggregate CPU | **24 h** wall budget | — | stop when exhausted |

## Protocol freeze (post-P0)

- ts=2 min, q=2 kWh, floor/ceil HOS, realistic speed patch
- Nominal research charging taper; tomato transmission-only unless enhanced labeled
- Valid historical **cool** / **hot** only (never `warm`)
- Reserve via typed pre-prepare `soc_min` (0.10 baseline / 0.15 sensitivity)
- Independent physical-second HOS resource: **not** deployed

## Scenario families (finite keys)

| Family | Keys | Budget cells | Reuse |
|---|---|---|---|
| P0.1 hot weather diagnosis + fix | 3 failed warm keys → hot | instrument + ≤3 | — |
| P1.1 reserve 10/15 | 4 OD/vehicle × 2 | 8 | cool controls |
| P1.2 hot thermal ladder | 3 missions × (off/tx/tx+resp) | 9 (+opt 3 cool) | — |
| P1.3 charge derate | 3 profiles × 2 | ≤6 | — |
| P1.4 combined adverse | ≤4 + controls | ≤8 | after P0/P1 prop |
| P2.1 weather expand | ≤4 fixed-route + ≤4 reopt | ≤8 | if API ok |
| P2.2 DEM raw/processed | ≤12 | ≤12 | — |
| P3 corrected 224 | missing/incompatible only | ≤224 | verified overlap |

## Withdrawals (immediate)

- R-T34 / `joint_adverse_uncertainty.csv` adverse rows: **invalid post-prepare soc_min mutation**
- Prior `weather_id=warm` rows: **input_failed / synthetic fallback**, not physical findings

## Assertions (P0 gate)

1. Unknown weather rejected before solve
2. Real hot fixtures load (2025-07-15)
3. Reserve 0.15 changes E_min / fingerprints before tables
4. Failed continuous replay cannot look like zero-energy served journey
5. Treatment positive/negative controls pass
