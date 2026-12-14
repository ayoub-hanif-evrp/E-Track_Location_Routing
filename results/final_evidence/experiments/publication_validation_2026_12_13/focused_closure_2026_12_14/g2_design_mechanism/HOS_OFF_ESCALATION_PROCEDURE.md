# HOS-off sentinel — escalation procedure (documented, not re-executed)

**Status:** Historical diagnostic evidence preserved. This housekeeping freeze **does not** re-solve or re-escalate the mission.  
**Mission:** `eactros_600 | casa_marrakech | soc=0.5 | payload=5300 kg | I1 | cool | refrigeration_on=True | q=2 kWh | ts=2 min`  
**Treatment:** Search with `hos_in_search=False` (diagnostic counterfactual only; not a legal policy recommendation).

## Evidence files

| Artifact | Role |
|---|---|
| `HOS_OFF_SENTINEL.csv` | Initial attempt (LIMIT) + escalation row (OPTIMAL) |
| `HOS_OFF_SENTINEL_ESCALATION.csv` | Escalation summary with full-model replay flags |
| `../../RUN_BUDGET_ACCOUNTING.csv` | Budget rows `fc6_hos_off_sentinel` and `fc6_hos_off_sentinel_escalation` |
| `scripts/final_evidence/run_fc_necessary_remainder.py` → `run_hos_off_sentinel()` | Standard 300 s / 1e6 attempt in committed code |

## Recorded outcomes (do not overwrite)

1. **Standard attempt:** `LIMIT_REACHED` at wall ≈ 333.5 s, budgets `max_seconds=300`, `max_expansions=1e6`. No certified action sequence from this attempt (`n_actions=0` in the LIMIT row).
2. **Escalation (same physical key):** `OPTIMAL`, objective 27597, charge 16 min, min SOC ≈ 0.1146, wall ≈ 413.8 s, `n_expansions=442778`, `n_actions=8`, budgets `max_seconds=600`, `max_expansions=5e6`.
3. **Full-model replay of the escalated itinerary** (HOS-on / full clocks): `full_model_replay_hos_ok=False`, `full_model_replay_verified_feasible=False`, `full_model_replay_continuous_ok=False`.

## Scientific claim boundary

- Correct claim: a **relaxed-search itinerary** that is OPTIMAL under HOS-off search **failed full-model operational certification**.
- **Not** shown: mission-level infeasibility under the full model (a full-model feasible alternative exists on the primary panel for related keys).
- **Not** an estimated false-feasible rate; this is a single diagnostic counterexample.
- Do **not** attribute failure exclusively to HOS unless the first violation type is independently demonstrated from stored actions. First-violation detail beyond the boolean replay flags was **not persisted** in these CSVs (`UNAVAILABLE`).

## Exact historical escalation command

The committed `run_hos_off_sentinel()` implements only the **standard** 300 s / 1e6 attempt. The escalation that produced OPTIMAL at 600 s / 5e6 was executed during the focused-closure campaign under git SHA `2bed5b8a108133403c7a5b11400da20ef8f7a273` and recorded in the budget ledger, but the **exact CLI argv / one-liner used interactively is UNAVAILABLE** in the repository logs.

### Reconstruction recipe (authorized only under a separate solve budget; not run in this freeze)

Same prepare knobs as `run_hos_off_sentinel()`, with:

- `hos_in_search=False` via the same `mutate_ops_instance` pattern
- `max_seconds=600.0`
- `max_expansions=5_000_000`
- no-overwrite guard on `HOS_OFF_SENTINEL*.csv`
- after OPTIMAL, replay actions with `certify_witness` under full HOS-on

Action-sequence JSON for the escalated OPTIMAL itinerary: **not stored as a standalone witness file** in this folder (`UNAVAILABLE`); only aggregate columns in the CSV/escalation table remain.

## Runner option note for future diagnostics

A future authorized diagnostic may add an explicit CLI flag such as `--hos-off-escalation` to `run_fc_necessary_remainder.py` implementing the budgets above with identity hashing and a no-overwrite guard. That flag is **documented here only**; it is **not implemented or executed** in the final freeze/housekeeping task.
