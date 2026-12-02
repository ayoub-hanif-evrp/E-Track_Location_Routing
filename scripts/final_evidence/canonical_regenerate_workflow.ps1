# Canonical regenerate workflow - referee corrective campaign 2026-11-29
# (incl. mandatory completion M1-M5, 2026-12-02). Run from repository root.
#
# Modes (env var MODE):
#   resume (default)  fingerprint/CSV-resume: completed cells are skipped by
#                     the family runners; validators + verify only.
#   fresh             rerun experiment families from scratch (family CSVs are
#                     moved aside by the operator first); still never calls
#                     withdrawn campaigns (warm weather, post-prepare soc_min
#                     mutation, old closure panels) by default.
#
# Authoritative sources: AUTHORITATIVE_SOURCE_REGISTRY.json in
# results/final_evidence/experiments/referee_2026_11_29/.
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path "$PSScriptRoot\..\..")
$Mode = if ($env:MODE) { $env:MODE } else { "resume" }
Write-Host "canonical regenerate MODE=$Mode"

Write-Host "== Unit tests (instruments) =="
python -m pytest tests/unit/test_weather_historical_load.py tests/unit/test_respiration_heat.py tests/unit/test_typed_physics_overrides.py tests/unit/test_reserve_prepare_propagation.py tests/unit/test_refrigeration_prepare_propagation.py tests/unit/test_hos_step_rounding.py tests/unit/test_hos_in_search.py -q
if ($LASTEXITCODE -ne 0) { throw "unit tests failed" }

if ($Mode -eq "fresh") {
    Write-Host "== Fixtures (network: Open-Meteo ERA5; DEM tiles must be cached) =="
    python scripts/final_evidence/build_expanded_weather_fixtures.py
    python scripts/final_evidence/build_processed_dem_profiles.py
}

Write-Host "== Corrective families P1/P1.4 (resumable) =="
python scripts/final_evidence/run_referee_2026_11_29_p1_families.py
python scripts/final_evidence/run_referee_2026_11_29_p14_combined.py

Write-Host "== Corrected 224 panel (authoritative registry) =="
python scripts/final_evidence/run_referee_2026_11_29_p3_authoritative_registry.py

Write-Host "== Mandatory completion M1-M4 (resumable) =="
python scripts/final_evidence/run_referee_2026_11_29_mandatory.py all
python scripts/final_evidence/run_referee_2026_11_29_m3_affected_reruns.py

Write-Host "== Packaging: merged tables, figures, registry =="
python scripts/final_evidence/build_referee_2026_11_29_packaging.py
python scripts/final_evidence/build_mandatory_completion_packaging.py

Write-Host "== Validators (incl. negative tests) =="
python scripts/final_evidence/referee_2026_11_29_scientific_validators.py
python scripts/final_evidence/referee_2026_11_29_validator_negative_tests.py
python scripts/final_evidence/executable_validation.py

Write-Host "== LF normalize + remanifest + read-only verify =="
python scripts/final_evidence/lf_normalize_tree.py
python scripts/final_evidence/executable_validation.py
python scripts/final_evidence/verify_release_manifest.py

Write-Host "DONE canonical regenerate workflow ($Mode)"
