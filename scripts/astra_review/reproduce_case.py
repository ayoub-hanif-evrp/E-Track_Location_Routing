#!/usr/bin/env python3
"""Reproduce one primary case from its identifier without rebuilding the gallery."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import argparse
import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import prepare_protocol, read_csv, replay_actions, solve_installed  # noqa: E402
from astra_review.paths import ART, ROOT, RUN, primary_panel_csv  # noqa: E402
from astra_review.session import load_solver_actions  # noqa: E402
from astra_review.declared_infra import installed_ids_for_infra  # noqa: E402


def normalize(case_id: str) -> str:
    text = case_id.strip().replace(",", "|")
    parts = text.split("|")
    if len(parts) == 4:
        return "|".join(parts)
    raise SystemExit("case id must look like vehicle|od|soc|infra, e.g. eactros_600|casa_agadir|0.8|I1")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("case_id")
    p.add_argument("--solve", action="store_true", help="Solve if no stored witness is available")
    args = p.parse_args()
    key = normalize(args.case_id)
    panel = {r["physical_key"]: r for r in read_csv(primary_panel_csv())}
    index_path = RUN / "phase2" / "panel_index.csv"
    if not index_path.is_file():
        index_path = ART / "phase2" / "panel_index.csv"
    index = {r["physical_key"]: r for r in read_csv(index_path)}
    if key not in panel:
        raise SystemExit(f"unknown case {key}")
    rec = panel[key]
    evid = index[key].get("evidence_path")
    pack = prepare_protocol(vehicle_key=rec["vehicle_key"], od_id=rec["od_id"], soc=float(rec["soc_frac"]))
    installed = installed_ids_for_infra(rec["infra_tag"])
    result = {"physical_key": key, "stored_disposition": rec["disposition"], "stored_reason": rec["reason"]}
    if rec["disposition"] == "F" and evid:
        fx = replay_actions(
            pack,
            installed,
            load_solver_actions(ROOT / evid),
            refrigeration_on=True,
            name=f"case|{key}",
        )
        result["replay"] = {k: fx.get(k) for k in ("replay_ok", "min_soc", "arrival_soc", "elapsed_min", "first_violation", "hos_ok")}
    elif args.solve:
        solved = solve_installed(pack, installed, refrigeration_on=True)
        result["solve"] = {k: solved.get(k) for k in ("disposition", "reason", "min_soc", "objective", "termination_reason")}
    else:
        result["note"] = "Negative or missing-witness case. Re-run with --solve to search."
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
