"""ASTRA review paths. Historical FE tree is read-only."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
ART = ROOT / "artifacts/astra_review"
RELEASE = ART / "release"
CFG = ROOT / "configs/astra_review"
