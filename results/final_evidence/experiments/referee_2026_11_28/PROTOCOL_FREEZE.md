# Authoritative protocol freeze (post-P0)

**Code baseline:** `2513576`+ (referee P0 repairs)  
**Adopted as corrected baseline (not sensitivity-only):**

| Factor | Choice |
|---|---|
| Speed policy | Realistic peak/continuous patch via `protocol_prepare` |
| Time step | **2 min** for new experiments |
| Energy quantum | q=2 |
| HOS rounding | floor drive/daily; ceil break (`hos_step_limits_from_minutes`) |
| Independent physical-second HOS search | **Not deployed** (P0.4 disposition) |
| Charging | `apply_charge_taper=True` (research envelope; not OEM-calibrated) |
| Refrigeration | Passed **before** physics build; tomato 9°C cool unless stated |
| Direction-blind | CA↔AC place-level surrogate mapping (`direction_blind_access.py`) |
| Solver budget (screening) | 120s/500k ops-only |
| Solver budget (central unresolved) | escalate 600s/2M then 1200s/5M |

**Historical only (labeled):** ts=5 I0–I3 224 panel; withdrawn invalid blind/refrig closure treatments.

**P3 panel policy:** Prefer full matched corrected 224 if compute allows; otherwise historical 224 + matched corrected subset (southern corridors + unlock ODs + controls) with explicit lower/upper feasibility bounds. Coverage denominator includes unresolved; never claim global minimum installations.
