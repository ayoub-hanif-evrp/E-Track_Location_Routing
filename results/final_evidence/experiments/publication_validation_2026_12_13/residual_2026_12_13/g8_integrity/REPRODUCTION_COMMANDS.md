# Residual verification reproduction

Baseline audited tip: `2740a7e`. Branch: `research/pv-residual-verification`.

```
python scripts/final_evidence/run_pv_residual_g1_repair.py --max-solves 39 --resume
python scripts/final_evidence/run_pv_residual_complete.py
pytest -q tests/unit/test_pv_residual_verification.py tests/unit/test_pv_publication_validation.py
```

Do not invent hashes or termination stats. Residual G1 uses evaluated_run_identity
including installed infrastructure + attempt budgets.
