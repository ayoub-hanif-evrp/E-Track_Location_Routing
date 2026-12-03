# Step 1 — Freeze the baseline and build a controlled evidence inventory

```
Step 1 — Freeze the baseline and build a controlled evidence inventory
State: PASSED
Baseline and current commit: c89dd9ac2ccecbfcc1849adafa658a81543bb7f4 (reviewed commit; HEAD unchanged at freeze)
Requirements completed (IDs): S1-01, S1-02, S1-03, S1-04, S1-05, S1-06, S1-07, S1-08
Implementation changes and changed files:
  - scripts/final_evidence/stepwise_step1_baseline_recount.py (new, read-only recount)
  - scripts/final_evidence/stepwise_step1_workspace.py (new, workspace builder)
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/ (new campaign dir:
    BASELINE_RECOUNT.json, STEP_CHECKLIST.csv, EXPERIMENT_INVENTORY.csv,
    ARTIFACT_DEPENDENCIES.csv, REVIEW_REQUIREMENTS_MATRIX.csv,
    PROTOCOL_AND_BUDGET_FREEZE.md, checkpoints/)
  - No solver/physics/paper changes. paper/ untouched.
Tests actually executed (commands, passed/failed/skipped):
  - python scripts/final_evidence/verify_release_manifest.py -> VERIFIED ok n=838 (read-only)
  - python scripts/final_evidence/stepwise_step1_baseline_recount.py -> exit 0, all counts reproduced
  - python scripts/final_evidence/stepwise_step1_workspace.py -> 4 CSVs + freeze doc written; 0 MISSING artifacts
  - Graph-load fallback smoke (from cleanup) not rerun; no code changed in Step 1.
Experiments actually executed (inventory, budgets, outcomes):
  - EXP-S1-01 independent baseline recount from R-T37 source rows (read-only, no solver budget)
  - EXP-S1-02 read-only manifest verification (n=838)
Key numerical findings, with units and source paths:
  - R-T37: 224 scenario rows; 136 distinct physical keys (vehicle|OD|SOC|payload|infra);
    166 served rows; 97 distinct served keys; 58 restricted-discrete infeasible rows
    (39 distinct); 0 LIMIT, 0 replay_failed, 0 input_failed, 0 errors.
  - Served rows: discrete_replay_valid, physical_replay_valid, audit_ok, schedule_valid,
    hos_ok, daily_driving_ok, speed_policy_ok all true (0 failures); all duty_scope=SINGLE_DUTY.
  - Distinct served min SOC: 10/97 below 12%, 21/97 below 15%, lowest 0.113130 (11.313%).
  - Nesting: no served->unserved regression along I0->I3 for any (vehicle, OD, SOC) key.
  - Traces: 97/97 distinct served keys have existing trace_path files.
  - Coverage /14 reproduced exactly: eActros stressed 9/11/12/13, eActros 80% 11/12/13/14,
    Volvo stressed 7/7/8/8, Volvo 80% 9/10/11/11.
  - 11 ODs share identical SOC across registries (all except casa_agadir, casa_marrakech,
    marrakech_agadir, whose stressed SOC is 0.50).
  - Protocol in-panel (unique values): payload 5300 kg, q=2 kWh, ts=2 min, weather cool,
    reserve soc_min=0.10, deadline 20 h, refrigeration on, taper on, speed patch on,
    weather_assumed=False; runner budget 300 s / 1,000,000 expansions (code-verified).
Independent checks and treatment assertions:
  - Recount computed from source rows only (drop-duplicates on physical key), never from
    published aggregates; R-T37b rows cross-read.
  - Reviewer's R-T34 example reproduced exactly: min_soc 0.118226345997, reserve 0.10 ->
    recorded reserve_margin_pp = 0.018226345997 (the fraction); correct pp = 1.8226,
    fraction = 0.018226, kWh = 10.9358 at 600 kWh usable. Defect confirmed, owned by Step 4 (S4-03), not fixed here.
  - Energy-only status defect confirmed for Step 4: energy_status=SKIPPED on 224/224 rows,
    energy_feasible=false on 224/224 incl. served rows (S4-01).
Changed/withdrawn historical claims: none in Step 1. Baseline counts are observations, not targets.
Remaining issues, limitations and why:
  - Requirements matrix carries 63 IDs; Steps 2-10 all NOT_STARTED with acceptance tests.
  - Conditional/external items (hourly weather data, independent elevation, telemetry,
    LICENCE/DOI, branch protection) have dispositions, resolved in their owning steps.
  - Graph CSVs (road_nodes/road_edges) are local-only ignored inputs; their content identity
    is pinned via tracked decision_graph.json hash in BASELINE_RECOUNT.json; full graph
    archive hashing is a Step 10 requirement (S10-01).
Artifacts (CSV/JSON/traces/figures/reports):
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/BASELINE_RECOUNT.json
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/STEP_CHECKLIST.csv
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/EXPERIMENT_INVENTORY.csv
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/ARTIFACT_DEPENDENCIES.csv
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/REVIEW_REQUIREMENTS_MATRIX.csv
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/PROTOCOL_AND_BUDGET_FREEZE.md
  - results/final_evidence/experiments/referee_2026_12_03_stepwise/checkpoints/step01_checkpoint.md (this file)
Next step and prerequisites: Step 2 — HOS reference-state equivalence + independent oracle.
  Prerequisites: none beyond this freeze; reference_solver.py and tests inspected at Step 2 start.
```

Note on manifest: the new campaign files live under `results/final_evidence/`, so the
release manifest (n=838) does not yet include them. Per protocol, the manifest is
regenerated only at release points (Step 10, or when the campaign next packages);
Step 1 does not silently remanifest historical bytes. This is recorded so the
Step‑10 clean-release verification regenerates and verifies the final tree.
