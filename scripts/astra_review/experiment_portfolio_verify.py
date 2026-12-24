#!/usr/bin/env python3
"""Paired solves of representative portfolios that share the same local station keys."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import prepare_protocol, read_csv, solve_installed, write_csv
from astra_review.paths import ART
from astra_review.declared_infra import installed_ids_for_declared

CASES = [
    # negative with stations, charged success, no-station OD
    ("volvo_475", "casa_agadir", 0.5),
    ("eactros_600", "casa_agadir", 0.8),
    ("eactros_600", "agadir_marrakech", 0.8),
]


def parse_portfolio(pid: str) -> set[str]:
    if pid == "empty":
        return set()
    return set(pid.split("+"))


def main() -> int:
    out = ART / "phase3" / "portfolio"
    mapping = read_csv(out / "portfolio_map.csv")
    rows = []
    n_prep = n_solve = 0
    for vehicle, od, soc in CASES:
        pack = prepare_protocol(vehicle_key=vehicle, od_id=od, soc=soc)
        n_prep += 1
        case_rows = [
            r
            for r in mapping
            if r["vehicle_key"] == vehicle and r["od_id"] == od and float(r["soc_frac"]) == soc
        ]
        by_local: dict[str, list[str]] = {}
        for r in case_rows:
            by_local.setdefault(r["local_keys"], []).append(r["portfolio_id"])
        # Prefer a non-empty local set with at least two global portfolios, plus the empty set.
        preferred = {
            ("eactros_600", "casa_agadir", 0.8): ["benguerir_ca", ""],
            ("volvo_475", "casa_agadir", 0.5): ["", "amskroud_ca"],
            ("eactros_600", "agadir_marrakech", 0.8): [""],
        }[(vehicle, od, soc)]
        chosen = []
        for local in preferred:
            pids = by_local.get(local, [])
            if len(pids) >= 2:
                chosen.append((local, sorted(pids)[0], sorted(pids)[-1]))
        for local, pid_a, pid_b in chosen:
            a = solve_installed(pack, installed_ids_for_declared(parse_portfolio(pid_a)), refrigeration_on=True)
            b = solve_installed(pack, installed_ids_for_declared(parse_portfolio(pid_b)), refrigeration_on=True)
            n_solve += 2
            same = (
                a["disposition"] == b["disposition"]
                and str(a.get("objective")) == str(b.get("objective"))
                and str(a.get("min_soc")) == str(b.get("min_soc"))
            )
            rec = {
                "vehicle_key": vehicle,
                "od_id": od,
                "soc_frac": soc,
                "local_keys": local,
                "portfolio_a": pid_a,
                "portfolio_b": pid_b,
                "disposition_a": a["disposition"],
                "disposition_b": b["disposition"],
                "objective_a": a.get("objective"),
                "objective_b": b.get("objective"),
                "min_soc_a": a.get("min_soc"),
                "min_soc_b": b.get("min_soc"),
                "equivalent": same,
            }
            rows.append(rec)
            print(json.dumps(rec), flush=True)
    write_csv(out / "equivalence_paired_solves.csv", rows)
    summary = {
        "n_prepare": n_prep,
        "n_solve": n_solve,
        "n_pairs": len(rows),
        "n_equivalent": sum(1 for r in rows if r["equivalent"]),
        "n_mismatch": sum(1 for r in rows if not r["equivalent"]),
    }
    (out / "equivalence_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["n_mismatch"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
