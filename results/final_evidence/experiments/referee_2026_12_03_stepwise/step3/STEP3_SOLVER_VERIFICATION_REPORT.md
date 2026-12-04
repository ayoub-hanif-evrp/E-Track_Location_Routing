# Step 3 — Production dominance, action restrictions, HOS policy and LIMIT witnesses

Campaign: referee revision 2026-12-03, Step 3 (S3-01…S3-07).
Baseline: Step 2 commit `890a4e9` / `254b430`.

## 1. Dominance (S3-01)

### Confirmed counterexample (energy-monotone)

Two parallel O→S arcs, same cost and time, energies 90 vs 50 at station S;
`energy_quantum_kwh=25`, drive S→D needs 95 kWh. The high-energy label cannot
take any charge quantum (headroom 10 < 25); the low-energy label charges +50
and serves D.

| Solver | Result |
|---|---|
| MRLS `compare_energy=True` (old rule) | **INFEASIBLE** (wrong) |
| MRLS default / `compare_energy=False` | OPTIMAL 6 |
| Reference / independent oracle | OPTIMAL 6 |

### Fix

- Default dominance requires **energy equality**; only cost / `can_charge` / HOS
  clocks may dominate. `compare_energy=True` retained as an explicit unsafe opt-in.
- Exact state+cost deduplication runs under dominance-on (fixes Step-2 twin-label
  LIMIT pathology). Carryover re-verify: **0/31** MRLS-on LIMIT (was 29/31);
  **30/31** agree at benchmark budget; `rand_nohos_016` MRLS-off LIMIT escalates
  to INFEASIBLE agreeing with oracle/reference/MRLS-on.

Exactness claims are scoped to this conservative rule. A finite randomized suite
is evidence, not a universal proof.

## 2. Action sets (S3-02)

- Restricted vs full WAIT: no material divergence on the Step-2 142-case suite
  or the Step-3 wait/charge fixture; optimality remains labeled **within the
  implemented restricted WAIT set**.
- Repeat-burst vs single-burst (constant power): 0 divergences on 142 cases
  (Step 2) and the Step-3 burst fixture. Under SOC taper, broader bursts are
  not re-certified here; scope stays one-burst-per-visit.
- Restricted discrete infeasibility is **not** claimed as physical impossibility.

## 3. Placement bounds (S3-03)

Small enumeration: coverage UB at the all-sites relaxation equals the
enumerable maximum; uncertified UBs never prune. No discrete→continuous bound
transfer. Existing `test_placement_bounds.py` retained.

## 4. Lexicographic objective (S3-04)

Terminal-mode prune is now **strict** `cost > best_total`. Equal-total earlier
arrival counterexample (totals 10, t=4 vs t=10) is recovered by MRLS (both
dominance modes) and the reference solver. Primary ops panel uses
`enroute_incremental_cost`; coverage counts unaffected.

## 5. LIMIT witnesses (S3-05)

On LIMIT, both solvers reconstruct the incumbent from predecessor labels,
replay it, and set:

- `optimality_proven=False`
- `feasible_incumbent_verified` / `incumbent_replay_ok`
- `objective_bound_kind=feasible_ub` only when replay verifies; otherwise null

LIMIT without a valid witness remains unresolved. Cutoff regressions cover
incumbent-present and incumbent-absent cases.

## 6. HOS policy and physical clocks (S3-06)

See `HOS_LEGAL_SCOPE_NOTE.md`. Contiguous-break single-duty screen retained;
Art. 19 split breaks make the model conservative. Physical 44-min stop is not
a discrete qualifying break under ceil policy. Volvo MA 265.62 / 285 / ≤270
and Casa–Tangier 266.15 wait-free physical witness numbers reproduced.
Independent physical-second production search **not** adopted; residual
ceil-break padding and contiguous-break restriction documented.

## 7. Impact and stopping (S3-07)

See `IMPACT_MAP.json` and `STRATIFIED_TRACE_REPLAY.json` (5 stratified served
traces, both vehicles, all panel discrete/physical flags true, traces on disk).

**Stopping rule applied:** reference-only and LIMIT/lex fixes do not force a
136-key rerun. The dominance correction **does** withdraw trust in prior
energy-monotone INFEASIBLE / OPTIMAL certificates for production MRLS; served
feasible witnesses stay valid. Full matched-panel re-certification under the
conservative protocol is a **Step 8** decision, not mixed into Step 3.

## Artifacts

- `CARRYOVER_REVERIFY.json`, `ESCALATION_RAND_NOHOS_016.json`
- `STRATIFIED_TRACE_REPLAY.json`, `IMPACT_MAP.json`
- `HOS_LEGAL_SCOPE_NOTE.md`, this report
- Tests: `tests/unit/test_stepwise_step3_solver_verification.py`
