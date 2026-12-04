# Step 4 — Schema / data dictionary (canonical semantics)

## Certification status (mutually distinguishable)

| Canonical | Legacy aliases | Meaning |
|---|---|---|
| `verified_feasible` | — | Discrete OPTIMAL + independent discrete/physical/HOS audit pass; ops served |
| `restricted_discrete_infeasible` | — | Solver `INFEASIBLE` on the restricted discrete action set |
| `feasible_incumbent_verified` | — | `LIMIT_REACHED` with independently replay-valid incumbent; **not** optimal |
| `unresolved_limit` | `limit_unresolved` | `LIMIT_REACHED` without a verified witness |
| `replay_failed` | — | OPTIMAL actions failed discrete/physical/audit certification |
| `input_failed` | `INPUT_FAILED` | Preparation/input rejected before solve |
| `not_evaluated` | `NOT_EVALUATED` | Cell not run |

Raw `solver_status` is always preserved separately from certification.

## Energy-only fields

| Field | Semantics |
|---|---|
| `energy_evaluated` | `True` only if a dedicated energy-only search ran |
| `energy_status` | `SKIPPED` when not evaluated; else solver status |
| `energy_feasible` / `energy_feasible_energy_only` | **Nullable**. `null` when skipped. Never write `False` for SKIPPED |
| Aggregators | Must use `energy_served_mask` (SKIPPED/null never count as infeasible) |

Historical R-T37 wrote `energy_feasible=False` for all 224 SKIPPED rows. Migrated overlay nulls these fields.

## Reserve margins

| Field | Unit | Formula |
|---|---|---|
| `reserve_margin_fraction` | fraction | `min_soc − reserve` |
| `reserve_margin_pp` | percentage points | `100 × fraction` |
| `reserve_margin_kwh` | kWh | `usable_kwh × fraction` |

Historical R-T34 stored the **fraction** under the name `reserve_margin_pp`. Corrected overlay fixes units; legacy column retained as `reserve_margin_pp_legacy_mislabeled_fraction`.

Example: min SOC 0.118226345997, reserve 0.10, usable 600 → fraction 0.018226345997, pp **1.8226345997**, kWh **10.9358075982**.

## Initial energy

| Field | Meaning |
|---|---|
| `nominal_init_kwh` | `soc_frac × usable_kwh` (physical) |
| `E_truck_init_kwh` | Effective discrete init actually used |
| `corrected_floor_q_init_kwh` | `floor_q(nominal, q)` — corrected protocol |
| `undeclared_init_kwh_vs_floor_q` | Effective − corrected (positive ⇒ undeclared energy) |
| `init_protocol_change_requires_step8` | True when effective ≠ corrected |

Historical policy `int(round(soc×usable))`: Volvo 475×0.50 → 238 vs corrected 236 at q=2.

## Identifiers

| ID | Role |
|---|---|
| `mission_id` | Prepared mission string (includes payload/SOC tags) |
| `od_id` | Origin–destination corridor id |
| `preparation_fingerprint_sha256` | Full SHA-256 preparation identity (treatments + content) |
| `run_identity` (contract) | Separate: installed set, objective/tie, solver limits, dominance/action policy, seed, attempt id |

## Physical metrics on failed traces

`min_soc`, `arrival_soc`, `road_km`, drive/charge/wait minutes are **null** when replay fails. Do not invent zeros or initial SOC as arrival/minimum.
