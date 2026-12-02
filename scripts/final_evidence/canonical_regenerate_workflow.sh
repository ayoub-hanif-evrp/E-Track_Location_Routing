#!/usr/bin/env bash
# Canonical regenerate workflow — referee corrective campaign 2026-11-29
# (incl. mandatory completion M1–M5, 2026-12-02). Run from repository root.
#
# Modes:
#   MODE=resume (default)  fingerprint/CSV-resume: completed cells are skipped
#                          by the family runners; validators + verify only.
#   MODE=fresh             rerun experiment families from scratch (family CSVs
#                          are moved aside by the operator first); still never
#                          calls withdrawn campaigns (warm weather, post-prepare
#                          soc_min mutation, old closure panels) by default.
#
# Authoritative sources: AUTHORITATIVE_SOURCE_REGISTRY.json in
# results/final_evidence/experiments/referee_2026_11_29/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
MODE="${MODE:-resume}"
echo "canonical regenerate MODE=$MODE"

echo "== Unit tests (instruments) =="
python -m pytest tests/unit/test_weather_historical_load.py \
  tests/unit/test_respiration_heat.py \
  tests/unit/test_typed_physics_overrides.py \
  tests/unit/test_reserve_prepare_propagation.py \
  tests/unit/test_refrigeration_prepare_propagation.py \
  tests/unit/test_hos_step_rounding.py tests/unit/test_hos_in_search.py -q

if [ "$MODE" = "fresh" ]; then
  echo "== Fixtures (network: Open-Meteo ERA5; DEM tiles must be cached) =="
  python scripts/final_evidence/build_expanded_weather_fixtures.py
  python scripts/final_evidence/build_processed_dem_profiles.py
fi

echo "== Corrective families P1/P1.4 (resumable) =="
python scripts/final_evidence/run_referee_2026_11_29_p1_families.py
python scripts/final_evidence/run_referee_2026_11_29_p14_combined.py

echo "== Corrected 224 panel (authoritative registry) =="
python scripts/final_evidence/run_referee_2026_11_29_p3_authoritative_registry.py

echo "== Mandatory completion M1–M4 (resumable) =="
python scripts/final_evidence/run_referee_2026_11_29_mandatory.py all
python scripts/final_evidence/run_referee_2026_11_29_m3_affected_reruns.py

echo "== Packaging: merged tables, figures, registry =="
python scripts/final_evidence/build_referee_2026_11_29_packaging.py
python scripts/final_evidence/build_mandatory_completion_packaging.py

echo "== Validators (incl. negative tests) =="
python scripts/final_evidence/referee_2026_11_29_scientific_validators.py
python scripts/final_evidence/referee_2026_11_29_validator_negative_tests.py
python scripts/final_evidence/executable_validation.py

echo "== LF normalize + remanifest + read-only verify =="
python scripts/final_evidence/lf_normalize_tree.py
python scripts/final_evidence/executable_validation.py
python scripts/final_evidence/verify_release_manifest.py

echo "DONE canonical regenerate workflow ($MODE)"
