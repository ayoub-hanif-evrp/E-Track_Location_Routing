#!/usr/bin/env bash
# Canonical regenerate commands for final evidence closure (2026-11-28).
# Run from repository root on Linux CI or local WSL/Git Bash.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

echo "== P0 unit tests =="
python -m pytest tests/unit/test_hos_step_rounding.py tests/unit/test_hos_in_search.py -q

echo "== Protocol ledger =="
python scripts/final_evidence/build_protocol_compatibility_ledger.py

echo "== Closure campaign (P1–P3; resumable) =="
python scripts/final_evidence/run_closure_2026_11_28_campaign.py

echo "== P2/P3 panels =="
python scripts/final_evidence/plot_closure_p2_p3_panels.py

echo "== Figure/table catalog =="
python scripts/final_evidence/build_closure_figure_catalog.py

echo "== Executable validation + LF remanifest =="
python scripts/final_evidence/executable_validation.py

echo "== Read-only manifest verify =="
python scripts/final_evidence/verify_release_manifest.py

echo "DONE canonical regenerate workflow"
