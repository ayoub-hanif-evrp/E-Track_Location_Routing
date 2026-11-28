# Canonical regenerate commands for final evidence closure (2026-11-28).
# Run from repository root in PowerShell.
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path "$PSScriptRoot\..\..")

Write-Host "== P0 unit tests =="
python -m pytest tests/unit/test_hos_step_rounding.py tests/unit/test_hos_in_search.py -q

Write-Host "== Protocol ledger =="
python scripts/final_evidence/build_protocol_compatibility_ledger.py

Write-Host "== Closure campaign (P1-P3; resumable) =="
python scripts/final_evidence/run_closure_2026_11_28_campaign.py

Write-Host "== P2/P3 panels =="
python scripts/final_evidence/plot_closure_p2_p3_panels.py

Write-Host "== Figure/table catalog =="
python scripts/final_evidence/build_closure_figure_catalog.py

Write-Host "== Executable validation + LF remanifest =="
python scripts/final_evidence/executable_validation.py

Write-Host "== Read-only manifest verify =="
python scripts/final_evidence/verify_release_manifest.py

Write-Host "DONE canonical regenerate workflow"
