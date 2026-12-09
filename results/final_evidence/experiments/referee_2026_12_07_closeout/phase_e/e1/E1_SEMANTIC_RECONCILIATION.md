# E1 semantic reconciliation (Phases B–D → authoritative tables)

Generated: 2026-12-09T14:40:57Z

## Dynamic R-T37 recount (computed, not hard-coded)

- Panel rows: **224**
- Distinct physical keys: **136**
- Served rows / keys: **166** / **97**
- Infeasible rows / keys: **58** / **39**
- Nesting regressions: **0**
- Distinct ODs (coverage denominator): **14**

Frozen R-T37 remains the stored/pilot baseline under **legacy_round** init. Do not replace its denominator with conservative_floor_q outcomes.

## D1 — Conservative init (legacy 238 vs floor 236)

- Production default remains `legacy_round`.
- Conservative solves: 18 / 18 with E_init unique `[236]`; served under floor: 1.
- Historical Step8 Volvo 50% references used E_init=238 (legacy_round); conservative_floor_q yields E_init=236. Policies are documented separately (`D1_LEGACY_REFERENCE.csv` vs `D1_CONSERVATIVE_SOLVES.csv`) and must not be mixed.

## D3 — Cost claim withdrawal

- Init policy for paired Volvo 50% scope: `conservative_floor_q`.
- Retained cost role: `feasible_witness_value_only`.
- Optimality reopts launched: 0.
- Withdrawn: minimum_cost_superiority_settat_vs_benguerir, optimum_duration_superiority_without_finite_model_proof, CAPEX_ranking_from_per_trip_witness_cost, economic_recommendation_from_witness_objective.
- Unlock under floor (Settat): casa_marrakech.
- Claim ledger C05/C19/C26 dispositions follow D3 (feasibility preference / withdrawn / out of scope).

## C08 — Matched terrain (C4)

- MA30 vs MA90 denominator (physical keys): 20
- both_served / ma90_only / neither: {'neither': 15, 'both_served': 3, 'ma90_only': 2}
- Three-profile intersection verified: 3
- C08 uses C4 matched tables as current witness; prior Step6 mismatched denominator is superseded.

## B3 — Declared-infrastructure certification (current witness auth)

- Keys: 97; station_authorization_ok: 97; verified_feasible_witness: 97.
- **B3 replaces circular Step8 station authorization** for current witness authority: verifier uses independently declared infrastructure, not stations read back from the trace.
- Step8 certification retained as **historical/superseded for station-auth**; panel row status and traces remain the frozen baseline evidence under legacy_round.

## Families kept separate

- Stored/pilot baseline (R-T37) ≠ terrain/weather/thermal sensitivity families ≠ D1–D3 policy variants.
- No national coverage, deployment readiness, or outdated optimality claims.
- Energy-only SKIPPED is not False (see panel `energy_status`).

