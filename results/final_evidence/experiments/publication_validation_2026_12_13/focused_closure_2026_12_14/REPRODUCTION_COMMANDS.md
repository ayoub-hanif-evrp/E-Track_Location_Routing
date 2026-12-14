# Reproduction commands (focused closure)

```
python scripts/final_evidence/run_fc_unlock_common_protocol.py
python scripts/final_evidence/run_fc_energy_independent.py
python scripts/final_evidence/run_fc_thermal_matched.py
python scripts/final_evidence/run_fc_package_closeout.py
pytest -q tests/unit/test_fc_admission.py tests/unit/test_pv_residual_verification.py
```

Graph restore / full CI as in repo workflows. No blanket 39/97/224 reruns.
