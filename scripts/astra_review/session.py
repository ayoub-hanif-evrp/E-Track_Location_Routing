"""Prepared-mission accessors and action-schema helpers."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
from pathlib import Path
from typing import Any

from astra_review.bootstrap import ensure_paths

ensure_paths()


def prepared_parts(pack: dict[str, Any]) -> tuple[Any, Any, Any, dict[str, Any]]:
    """Return (ctx, template, cfg, meta) from ``prepare_mission``."""
    meta = pack["meta"]
    mid = meta["mission_id"]
    prep = pack["context"]["prepared"][mid]
    return prep.ctx, prep.template, pack["cfg"], meta


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_action_blob(raw: Any) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if isinstance(raw, str):
        raw = json.loads(raw)
    if not isinstance(raw, list):
        raise ValueError("action blob is not a list")
    return list(raw)


def load_solver_actions(trace_path: Path) -> list[dict[str, Any]]:
    blob = load_json(trace_path)
    acts = parse_action_blob(blob.get("solver_action_trace_json"))
    if not acts:
        raise ValueError(f"empty solver_action_trace_json: {trace_path}")
    if any("type" not in a for a in acts):
        raise ValueError(f"solver actions missing type: {trace_path}")
    return acts


def load_physical_actions(trace_path: Path) -> list[dict[str, Any]]:
    blob = load_json(trace_path)
    acts = parse_action_blob(blob.get("action_trace_json"))
    if not acts:
        raise ValueError(f"empty action_trace_json: {trace_path}")
    if any("action_type" not in a for a in acts):
        raise ValueError(f"physical actions missing action_type: {trace_path}")
    return acts


def schema_pair_ok(solver: list[dict[str, Any]], physical: list[dict[str, Any]]) -> dict[str, Any]:
    n_s, n_p = len(solver), len(physical)
    mismatch = []
    for i, (s, p) in enumerate(zip(solver, physical)):
        st = str(s.get("type"))
        pt = str(p.get("action_type"))
        if st != pt:
            mismatch.append({"i": i, "solver": st, "physical": pt})
        elif st == "DRIVE" and str(s.get("arc_id")) != str(p.get("arc_id")):
            mismatch.append({"i": i, "solver_arc": s.get("arc_id"), "physical_arc": p.get("arc_id")})
        elif st in {"CHARGE", "WAIT"} and s.get("node") and p.get("node") and str(s.get("node")) != str(p.get("node")):
            mismatch.append({"i": i, "solver_node": s.get("node"), "physical_node": p.get("node")})
    return {
        "n_solver": n_s,
        "n_physical": n_p,
        "one_to_one": n_s == n_p and not mismatch,
        "mismatches": mismatch,
    }
