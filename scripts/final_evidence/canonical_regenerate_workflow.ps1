# Canonical regenerate commands for final evidence + referee campaign (2026-11-28).
# Run from repository root in PowerShell.
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path "$PSScriptRoot\..\..")

Write-Host "== P0 unit / treatment tests =="
python -m pytest tests/unit/test_hos_step_rounding.py tests/unit/test_hos_in_search.py tests/unit/test_direction_blind_access.py tests/unit/test_refrigeration_prepare_propagation.py tests/unit/test_charging_taper_and_hos.py -q

Write-Host "== Referee P0 repairs (resumable) =="
python scripts/final_evidence/run_referee_p0_direction_blind.py
python scripts/final_evidence/run_referee_p0_refrigeration.py
python scripts/final_evidence/run_referee_p0_limit_witness.py

Write-Host "== Referee P1 HGV audit =="
python scripts/final_evidence/run_referee_p1_hgv_access_audit.py

Write-Host "== Referee P2 envelopes / refrigeration family / uncertainty =="
python scripts/final_evidence/run_referee_p2_envelope_table_only.py
python scripts/final_evidence/run_referee_p2_refrigeration_family.py
python scripts/final_evidence/run_referee_p2_envelope_uncertainty.py

Write-Host "== Referee P3 matched corrected subset =="
python scripts/final_evidence/run_referee_p3_matched_subset.py

Write-Host "== Catalog + panels =="
python scripts/final_evidence/build_referee_catalog_and_provenance.py
python scripts/final_evidence/plot_closure_p2_p3_panels.py

Write-Host "== Executable validation + LF remanifest =="
python scripts/final_evidence/executable_validation.py

Write-Host "== Read-only manifest verify =="
python scripts/final_evidence/verify_release_manifest.py

Write-Host "DONE canonical regenerate workflow (referee)"
