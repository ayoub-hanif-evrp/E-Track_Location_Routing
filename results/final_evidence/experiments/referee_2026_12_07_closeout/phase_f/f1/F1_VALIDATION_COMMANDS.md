# F1 — Final comprehensive validation commands

Environment: Windows 11 host for local mirror; authoritative Linux execution via GHA full-reproducibility (`ubuntu-latest`).

## Local mirror (graph restored from pin)

```powershell
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --archive artifacts/multiroute_graph.zip
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --check-only

pytest -q -m "not integration" -rs --junitxml=phase_f/f1/junit-unit.xml
python scripts/final_evidence/check_test_skips.py phase_f/f1/junit-unit.xml --json phase_f/f1/skip-unit.json

pytest -q -m integration -rs --junitxml=phase_f/f1/junit-integration.xml
python scripts/final_evidence/check_test_skips.py phase_f/f1/junit-integration.xml --json phase_f/f1/skip-integration.json

pytest -q tests/unit/test_final_validators_negative.py tests/unit/test_multiroute_graph_restore.py tests/unit/test_closeout_a4_a5_cache_and_reuse.py tests/unit/test_closeout_b2_nonlinear_oracle.py tests/unit/test_closeout_b3_station_authorization.py tests/unit/test_closeout_d1_init_energy_policy.py -p no:cacheprovider --junitxml=phase_f/f1/junit-adversarial-closeout.xml

python scripts/final_evidence/validate_final_evidence.py --json phase_f/f1/validator-report.json
python scripts/final_evidence/smoke_reproduce.py
python scripts/final_evidence/verify_release_manifest.py --git
```

Paths above are relative to `results/final_evidence/experiments/referee_2026_12_07_closeout/` for junit outputs, or as written under that tree.

## GHA (authoritative)

See `.github/workflows/full-reproducibility.yml` and `.github/workflows/tests.yml`. Receipts in `phase_f/f3/`.

## Notes

- Do not change expected outcomes or disable assertions to force success.
- Do not run `stepwise_step9_margins_and_figures.py inspect|all`.
- Figure catalog/hash validation covered by `validate_final_evidence.py` (V14+) and Phase E artifacts.
