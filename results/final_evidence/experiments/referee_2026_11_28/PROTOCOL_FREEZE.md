# Frozen scientific protocol (post-P0)

**Freeze date:** 2026-11-28  
**Baseline code:** post-`2513576` referee P0 repairs  

## Adopted as corrected baseline

| Factor | Choice | Rationale |
|---|---|---|
| Speed policy | Realistic peak/continuous patch | Resolves known 10 t conflict |
| Time step | **2 min** | Corrected floor/ceil HOS |
| HOS rounding | floor drive/daily; ceil break | P0.1 closure; Art.19 conservative |
| Energy quantum | q=2 | Matches primary scientific runs |
| Taper | `apply_charge_taper=True` | Research envelope (not OEM curve) |
| Refrigeration | Passed **before** prepare | P0.2 fix |
| Direction-blind | CA↔AC surrogate when invest off-template | P0.1 fix |
| Solver budget (routine) | 300 s / 1e6 expansions | Avoid false LIMIT seen at 120 s |
| Escalation (central) | 600 s / 2e6 (then 1200/5e6) | P0.3 |

## Sensitivity-only (not baseline)

- Independent physical-second HOS search resource (not deployed unproven)
- Expanded weather network (pending acquisition; pilot remains sparse)
- DEM smoothing windows (compare raw vs processed before adopting)
- Charging envelope optimistic/conservative families (P2.2) — table frozen in `R-T33`
- Enhanced thermal / warm-adverse refrigeration family (P2.4)
- Joint adverse reserve 15% uncertainty cells (P2.4)

## Input freezes (P1/P2 → before authoritative P3)

| Input | Freeze decision |
|---|---|
| Weather | **Sparse pilot** retained (3 sites × 2 dates); not national validation (`P1_2_weather_disposition.md`) |
| DEM | Existing processed DEM + DEM-vs-flat evidence; no global grade clip (`P1_3_dem_sensitivity_notes.md`) |
| HGV access | Topology-only; missing tags ≠ permission (`P1_1_hgv_access_*`) |
| Charging envelope | **Nominal research taper** baseline; opt/conservative labeled sensitivity (`P2_2_charging_envelope_freeze.md`) |
| Refrigeration | Tomato 9°C, UA=80 W/K, infiltration=0; respiration documented for enhanced cells |
| External benchmark | Plausibility only — measured prediction error unavailable |

## Authoritative results policy

- Historical **224-cell** ts=5 panel preserved separately (immutable labels).
- Corrected evidence: **matched subset** `R-T31` under this protocol (not a silent rewrite of 224).
- Coverage bounds: lower = #verified feasible; upper = feasible + LIMIT unresolved.

## Historical (immutable labels)

- 224-cell ts=5 panel; closure invalid blind/refrig treatments withdrawn
- Prior LIMIT rows at 120 s remain labeled unresolved unless re-escalated
