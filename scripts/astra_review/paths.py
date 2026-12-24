"""ASTRA review paths. Historical FE tree is read-only."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
LEGACY_ART = ROOT / "artifacts/astra_review"
RUN_ID = "final_v1"
RUN = LEGACY_ART / RUN_ID
# Figure and experiment defaults stay on the review artifact root until the
# versioned run has a validated panel. New audit outputs are written under RUN.
ART = LEGACY_ART
RELEASE = ART / "release"
# Primary ASTRA physics for this follow-up. Frozen production sources stay legacy.
PRIMARY_GEOMETRY = "astra_atan2_horizontal"
LEGACY_GEOMETRY = "legacy_asin_horizontal"
CFG = ROOT / "configs/astra_review"


def primary_panel_csv():
    fresh = RUN / "phase2" / "panel_results.csv"
    if fresh.is_file():
        return fresh
    return ART / "phase2" / "panel_results.csv"


def reserve_flexibility_csv():
    fresh = RUN / "phase3" / "reserve" / "reserve_flexibility.csv"
    return fresh if fresh.is_file() else None


def balanced_panel_csv():
    fresh = RUN / "phase3" / "departure_balanced" / "balanced_panel.csv"
    return fresh if fresh.is_file() else None


def panel_index_csv():
    fresh = RUN / "phase2" / "panel_index.csv"
    if fresh.is_file():
        return fresh
    return ART / "phase2" / "panel_index.csv"


def first_existing(*candidates: Path) -> Path | None:
    for path in candidates:
        if path is not None and Path(path).is_file():
            return Path(path)
    return None


def family_table(family: str, name: str) -> Path:
    fresh = RUN / "phase3" / family / name
    if fresh.is_file():
        return fresh
    return ART / "phase3" / family / name
