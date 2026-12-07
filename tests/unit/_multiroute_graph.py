"""Shared guard: skip or mark tests that need the pinned multiroute graph CSVs.

Lightweight CI (tests.yml) excludes ``requires_graph``. Full reproducibility CI
restores the pinned archive before running those tests.
"""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "data" / "processed" / "multiroute"


def multiroute_graph_available() -> bool:
    nodes = BASE / "nodes.csv"
    edges = BASE / "edges.csv"
    road_n = BASE / "road_nodes.csv"
    road_e = BASE / "road_edges.csv"
    return (nodes.exists() and edges.exists()) or (road_n.exists() and road_e.exists())


def require_multiroute_graph() -> Path:
    if multiroute_graph_available():
        return BASE
    pytest.skip(
        "multiroute graph CSVs missing (nodes/edges or road_nodes/road_edges); "
        "restore via scripts/final_evidence/restore_multiroute_graph.py for graph tests"
    )


# Marker used by lightweight CI: ``pytest -m "not requires_graph"``.
requires_graph = pytest.mark.requires_graph

# Skip when the graph is absent (full suite with graph restored should not skip).
skip_without_multiroute_graph = pytest.mark.skipif(
    not multiroute_graph_available(),
    reason="multiroute graph CSVs missing in checkout",
)

# Apply both: excluded from lightweight CI, and skipped if graph still missing.
requires_multiroute_graph_marks = [requires_graph, skip_without_multiroute_graph]
