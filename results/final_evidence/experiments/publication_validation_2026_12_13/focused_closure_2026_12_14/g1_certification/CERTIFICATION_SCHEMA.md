# Certification schema (FC2)

## Positive witness (strict FC)
Require explicit True for: `authoritative_admission`, `station_authorization_ok`,
`continuous_replay_ok`, `discrete_replay_ok_current`, `hos_audit_ok_current`,
`verified_feasible_witness` (FC conjunction including discrete). Missing → reject.
Never `hos_ok` default True.

## Negative certificate (strong)
`status=INFEASIBLE`, not LIMIT, disposition `current_restricted_infeasible`,
non-null `resolved_physical_identity_sha256`, `resolved_run_identity_sha256`,
`termination_reason`, `n_expansions≥0`.

## Evaluated infrastructure identity
Must record actual effective station powers and HOS rest eligibility after OD mask
when available from the prepared template. Empty maps are legitimate only if actually empty.
Residual `_evaluated_run_identity` previously exported empty powers as placeholders —
FC1 unlock details now record effective power counts from prepared templates.

## Termination honesty
`infeasible_frontier_exhausted` may be wrapper-derived from INFEASIBLE when solver stats
omit a richer reason. Not a mathematical dual proof.
