# Step 2 — HOS reference-state equivalence and independent mathematical verification

Campaign: referee revision 2026-12-03, Step 2 (requirements S2-01…S2-05).
Baseline commit: `c28ae76` (Step 1). Production change: reference-solver visited
key + shared state-key helper. No solver, physics, or `paper/` behaviour changed
beyond the reference solver's state identity.

## 1. The defect (reproduced before the fix)

`solve_reference` (the exhaustive reference solver used to cross-check MRLS on
synthetic instances) keyed its visited map by
`(node, t, E_truck, E_trailer, can_charge)`. The HOS resources
`drive_since_break_steps`, `daily_drive_steps` and `stationary_accum_steps`
were not part of the key, so the first label reaching a key with cost ≤ a later
label's cost silently discarded the later label even when its driving clocks
made a continuation legal that the retained label could not perform. Dijkstra
correctness requires that two labels sharing a key have identical feasible
continuations; here they do not.

Reproduction on reachable diamond-merge fixtures (hand-derived optima;
`stepwise_step2_defect_demo.py`, pre-fix run in `PREFIX_DEFECT_REPRODUCTION.json`,
git `c28ae76`):

| Case | Hand-derived | Pre-fix reference | Pre-fix MRLS (on/off) |
|---|---|---|---|
| continuous-clock diamond, bad-first | OPTIMAL 18, t=65 | **INFEASIBLE** | OPTIMAL 18, t=65 |
| continuous-clock diamond, good-first | OPTIMAL 18, t=65 | OPTIMAL 18, t=65 | OPTIMAL 18, t=65 |
| daily-clock diamond, bad-first | OPTIMAL 15, t=121 | **INFEASIBLE** | OPTIMAL 15, t=121 |
| daily-clock diamond, good-first | OPTIMAL 15, t=121 | **INFEASIBLE** | OPTIMAL 15, t=121 |
| continuous diamond, HOS off (control) | OPTIMAL 18, t=56 | OPTIMAL 18, t=56 | OPTIMAL 18, t=56 (off) |

Insertion order matters (bad-first vs good-first), proving the failure is a
state-identity merge, not a transition bug. In the daily fixture the failure is
a *cascade*: an instrumented replay of the legacy key shows no surviving
B-route label ever reaches the merge node (every visited merge state has
`daily_drive = 108`). MRLS itself was never affected on these fixtures (its
dominance rule already compares the HOS clocks); the defect was confined to
the reference solver, exactly as the review stated.

## 2. The fix and why the new key is complete

`resource_transitions.label_state_key` now returns
`(node, t, E_truck, E_trailer, can_charge, drive_since_break_steps,
daily_drive_steps, stationary_accum_steps)` and is used for the start label,
the stale-label check and successor insertion in `solve_reference`. En-route
cost remains the Dijkstra distance payload, not state identity;
`E_trailer=None` is distinct from any integer trailer state.

Completeness argument (future-relevant state audit):

- DRIVE legality depends on (node, energies, HOS clocks); CHARGE on
  (node, can_charge, energies); WAIT/HOS updates on (node, clocks,
  stationary accumulation, previous action class).
- The previous action class needs no separate field: only CHARGE/WAIT
  successors have `stationary_accum_steps ≥ 1` (DRIVE/START reset it to 0),
  and both `_hos_stationary_update` and the restricted WAIT generation treat
  CHARGE and WAIT predecessors identically, so `accum > 0` exactly encodes
  "previous action was stationary at this node". This is asserted empirically
  by `test_equal_state_keys_have_identical_successors` (BFS over a toy
  instance; labels sharing a key have identical successor key/cost
  signatures).
- `stationary_accum_steps` is required for exact identity even though a
  single-merge outcome flip attributable to it alone was *not* constructible:
  if the accumulated block was earned at the merge node itself, the label's
  own earlier ancestor can reproduce the same break-ready time by waiting
  longer (ancestor-substitution). Accumulation still changes the successor
  *set* (a 1-step top-up vs a full break; and when `min_break_steps >
  wait_max_steps` accumulation across CHARGE+WAIT is the only way to earn a
  break at all — fixture `accum_topup_ts2`), ancestors can themselves be
  merged away, and a key that identifies labels with different futures is
  not a state identity. Empirically, in the seeded suite below, omitting it
  (partial key) changed no outcome in 141 en-route-comparable cases; the
  field is retained on exactness grounds, and this negative empirical result
  is recorded rather than hidden.

Exactness scope (also in the solver docstring): exhaustive over the
implemented action set (given arcs, one CHARGE burst per visit, WAIT
1..`wait_max_steps` where permitted) on the finite discrete model. Nothing
is claimed about actions outside that set.

## 3. Independent oracle

`src/morocco_etruck/optimization/independent_oracle.py` re-implements
legality from the documented specification (270/540 min driving caps, 45 min
qualifying break, floor/ceil step rounding, stationary drains with
floor-to-quantum, one burst per visit, rest-node rules, terminal
replenishment formula). It consumes only plain spec dicts and imports no
production transition/solver code. Two WAIT universes are implemented
(`full`, matching the reference solver's generation; `restricted`, matching
MRLS's documented {need, min_break} generation) plus a repeat-burst variant.
Scope limits, stated plainly: synthetic fixed-effect arcs only (no DRIVE
tables) and constant-power charging only (the SOC taper is production
physics covered by its own tests).

## 4. Benchmark results (142 cases; `HOS_BENCHMARK_RECORDS.csv`)

Suites: 17 targeted solver fixtures + 11 transition/boundary fixture groups
(pytest) + 100 seeded HOS-aware random instances (seeds 20261203+i) + 25
HOS-off controls (seeds 20261300+i). Comparisons only within identical action
universes; every OPTIMAL witness (oracle, reference, MRLS) replayed through
the production replay checker: **0 replay failures**.

| Classification | Count |
|---|---|
| AGREE (all solvers, identical universes) | 111 |
| MRLS dominance-ON LIMIT (carry-over) | 29 |
| Reference LIMIT at benchmark budget → escalated, agrees | 1 |
| MRLS-off LIMIT at benchmark budget → escalated, agrees | 1 |
| REFERENCE_MISMATCH / MRLS_OFF_MISMATCH / ORACLE_UNRESOLVED | **0** |

Key-variant incidence (en-route cases; the legacy/partial harness is
en-route-only, so `terminal_mode` is excluded from key statistics):
the pre-fix legacy key disagreed with the oracle on 5 of 141 comparable cases
— 4 flipped OPTIMAL→INFEASIBLE and 1 returned the same objective with a later
arrival (16 vs 14 steps). The partial key (+clocks, no accumulation) disagreed
on 0. The corrected reference disagreed on 0.

Action-policy findings (informational, not solver defects):

- Full vs restricted WAIT universes: identical (status, objective) on all 142
  cases — the MRLS WAIT restriction did not bind on this suite.
- Repeat-burst vs single-burst charging (oracle-only, `REPEAT_BURST_CHECK.json`):
  0 divergences in 142 — consistent with the analytical argument that, under
  constant power and linear grid pricing, split bursts only add ceil-rounding
  time (Step 3 re-examines this under the taper).

Escalations (frozen budget ≤5M expansions/600 s, `ESCALATION_DIAGNOSTICS.json`):
`rand_hos_022` — corrected reference proves INFEASIBLE (184,230 expansions,
11.2 s), agreeing with the oracle; `rand_nohos_016` — MRLS-off proves
INFEASIBLE but generates 5,639,164 labels (575,137 expansions, 392 s) on a
5-node HOS-off toy, quantifying the twin-label pathology below.

## 5. Carried to Step 3 (not verified here)

1. **MRLS dominance-ON does not terminate on trivial HOS-off instances**
   (29/142 benchmark cases; e.g. a 3-node no-path instance). Mechanism:
   `DominanceStore` with dominance enabled has no exact-state dedup, and
   `dominates()` requires a strict component, so equal-state labels (e.g.
   WAIT compositions) are all retained and the pairwise bucket scan becomes
   quadratic. Precise fixtures: `STEP3_CARRYOVER_FIXTURES.json` (full spec of
   every non-AGREE case) + pinned pytest cases. Affected claim (MRLS with
   dominance termination/performance on HOS-off searches) is **not verified**.
2. MRLS-off label explosion (5.6M labels on one toy) — same Step-3 item
   (exact-state deduplication, cf. prompt 3.2).
3. Terminal-mode `lab.cost >= best_total` pruning can discard an equal-total
   earlier-arrival label (arrival-time tie only; objective-safe). Owned by
   S3-04; the Step-2 terminal fixture has a unique optimum and is unaffected.
4. Dominance soundness under taper/headroom (S3-01) is untouched by Step 2;
   oracle comparisons used constant-power charging.

## 6. Limitations

- The oracle shares the *specification* (regulation minutes, rounding rules)
  with production by design; independence is at the implementation level.
  DRIVE-table (Morocco physics) instances and tapered charging are outside
  oracle scope.
- The randomized suite is small-instance evidence, not a proof; state
  identity completeness rests on the successor-signature argument in §2.
- Benchmarks ran on the Step-1 recorded workstation (i7-13700, Python
  3.12.10); budgets are stated per case in `HOS_BENCHMARK_SUMMARY.json`.
