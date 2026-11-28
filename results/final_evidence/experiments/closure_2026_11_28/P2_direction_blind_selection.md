# P2 — Direction-blind panel selection (compute-bounded)

**Before outcomes:** selected ODs with `on_route_union_direction_blind_counterfactual`
and not directional in `od_candidate_accessibility_long.csv`, intersected with
required corridors from the closure prompt.

| OD | Role |
|---|---|
| casa_agadir | Required southbound |
| agadir_casa | Required northbound |
| casa_marrakech | Required |
| marrakech_casa | Required |
| casa_tangier | Accessibility delta |
| casa_rabat | No-change / control candidate |

**Design:** 6 OD × {eActros, Volvo} × {I1, I2} × {direction_aware, direction_blind} × SOC 80%  
= **48** evaluations (≤56). Surrogates activate opposite CA/AC site IDs only when
listed as blind-only for that OD and present on the prepared template.
Zero-transfer optimistic assumption; **not** physical access certification.
I3 remains a labeled real two-direction benchmark, not an investment-equivalent control.
