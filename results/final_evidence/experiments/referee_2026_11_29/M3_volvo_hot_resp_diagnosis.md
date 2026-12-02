# M3 — Diagnosis of the Volvo FH Casa–Agadir hot transmission+respiration failure

## Symptom (2026-11-29 campaign, P1.2)

`p12_hot_thermal_family.csv`, Volvo FH Electric, Casa–Agadir, hot weather,
transmission refrigeration + respiration (234.8 W at 5.3 t):

- solver_status = OPTIMAL
- discrete_replay_valid = True
- physical_replay_valid = True (continuous min SOC 0.115 > 0.10 reserve)
- audit_ok = False → operationally_served = False → certification_status =
  `replay_failed` with **physical_failure_reason = None** (unexplained).

## Root cause (instrument defect, not vehicle physics)

Two compounding defects, both in the instruments rather than in the mission:

1. **Stale DRIVE-table reuse.** `build_drive_table_fingerprint` hashed the
   vehicle/fridge **YAML files**, but typed pre-prepare overrides
   (`respiration_w`, `soc_min`, CdA, …) replace dataclass fields without
   changing the files. The transmission+respiration search therefore reused
   DRIVE tables built for transmission-only refrigeration, while the
   action-exact audit (`audit_solved_actions_exact`) re-simulated each DRIVE
   with the effective fridge including respiration. On long arcs the
   floored-continuous vs table end-energy gap exceeded the audit tolerance
   (`max(1, q)` kWh), failing the audit even though both replays passed.
2. **Blocker mislabeling.** When the audit (not a replay) blocked
   certification, the row still reported `certification_status=replay_failed`
   and left `physical_failure_reason` empty. Additionally, the HOS plan
   reloaded the fridge from the YAML file, discarding the typed respiration.

## Fixes

- `drive_table_cache.effective_params_digest`: DRIVE-table fingerprints now
  digest the **effective** vehicle and fridge dataclasses (all fields except
  the raw YAML blob), wired into both table builders
  (`multiroute_physics.drive_table_for_macro`, `morocco_adapter`).
- `run_final_operational_correction`: rows now record
  `audit_failure_reason` / `audit_floor_loss_kwh`; when certification is
  blocked after both replays pass, `physical_failure_reason` names the actual
  blocker (audit / schedule / speed / daily-driving / duty scope). The HOS
  plan uses the prepared context's effective fridge.

## Rerun verdict (2026-12-02, `m3_hot_resp_rerun.csv`)

Volvo FH, Casa–Agadir, hot, transmission+respiration, same protocol
(ts=2/q=2, Benguerir CA installed):

- solver_status = OPTIMAL, certification_status = **verified_feasible**,
  operationally_served = True, min_soc = 0.1192 (margin +1.92 pp over the
  10% reserve; old continuous replay had reported 0.115 under mismatched
  physics).

**Classification: replay/audit instrument defect — corrected.** The cell is
not a genuine physical infeasibility. The 2026-11-29 P1.2 row is superseded
for this cell by the M3 rerun; all other P1.2/P1.4 cells whose treatments
involved respiration overrides were re-examined under the corrected
fingerprint (their tables are rebuilt on first use because the fingerprint
schema changed).
