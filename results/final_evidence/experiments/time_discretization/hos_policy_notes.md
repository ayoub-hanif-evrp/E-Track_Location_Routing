# HOS discrete policy (updated 2026-11-28)

## Corrected step conversion (authoritative for new experiments)

| Resource | Physical minutes | Discrete steps |
|---|---:|---|
| Max continuous driving (Art. 18) | 270 | **`floor(270 / ts)`** |
| Max daily driving (Art. 17) | 540 | **`floor(540 / ts)`** |
| Min uninterrupted qualifying break | 45 | **`ceil(45 / ts)`** |

Example: **ts=2** → continuous 135 steps (270 min), break **23** steps (**46** min), daily 270 steps.

Historical runs through commit `70e7bfe` used `round(...)` (ts=2 break was 22 steps = 44 min). Those results remain labeled **historical**; they must not reset the continuous-driving resource under the corrected policy.

## Regulatory framing

Uninterrupted 45-minute breaks are a **deliberately conservative** modeling restriction relative to Moroccan Decree 2-10-314 Art. 19 (qualifying split breaks of at least 15 minutes). This study does not claim full regulatory certification or legal HGV access at unverified sites.

## Duty window

Single-duty constructed missions assume departure immediately after daily rest. A 12 h daily-rest framing does **not** equate the 20 h search horizon (or a 24 h classifier) with a legal duty window. Full multi-day HOS routing is out of scope.

## Implementation

- `morocco_etruck.optimization.resource_transitions.hos_step_limits_from_minutes`
- `scripts/run_final_operational_correction.py` wait allowance uses the same `ceil(45/ts)`
