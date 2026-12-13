# Reproduction commands

```
python scripts/final_evidence/restore_multiroute_graph.py --check-only
python scripts/final_evidence/run_pv_g0_g2_inventories.py
python scripts/final_evidence/run_pv_g1_g2_paired_unlocks_and_bounds.py
python scripts/final_evidence/run_pv_g3_speed_terrain_audit.py
python scripts/final_evidence/run_pv_g4_thermal_prior_map.py
python scripts/final_evidence/run_pv_complete_remaining.py
python scripts/final_evidence/run_pv_g7_publication_exhibits.py
python scripts/final_evidence/validate_final_evidence.py
pytest -q tests/unit/test_pv_publication_validation.py tests/unit/test_final_validators_negative.py
```

G1 recert (already executed, resume-safe):

```
python scripts/final_evidence/run_pv_g1_negative_recert.py --max-solves 39 --resume
```

## Residual verification (post-audit)

See `residual_2026_12_13/g8_integrity/REPRODUCTION_COMMANDS.md`.
