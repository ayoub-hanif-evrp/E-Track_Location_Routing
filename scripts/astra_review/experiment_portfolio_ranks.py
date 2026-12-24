#!/usr/bin/env python3
"""Derived portfolio ranks: leave-one-out, six addition orders, per-site gains."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import itertools
import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import read_csv, write_csv  # noqa: E402
from astra_review.paths import ART  # noqa: E402
from witness_certify_declared_infra import I_MAP  # noqa: E402

ORIGINAL = ["y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"]
LABELS = {
    "y_benguerir_ca": "+ Benguerir toward Agadir",
    "y_larache_rt": "+ Larache toward Tangier",
    "y_benguerir_ac": "+ Benguerir toward Casablanca",
}


def pid(sites) -> str:
    s = frozenset(sites)
    return "empty" if not s else "+".join(sorted(s))


def score_of(scores: dict, sites) -> dict:
    return scores[pid(sites)]


def main() -> int:
    out = ART / "phase3" / "portfolio"
    scores = {r["portfolio_id"]: r for r in read_csv(out / "portfolio_scores.csv")}
    empty = score_of(scores, [])
    i3 = score_of(scores, ORIGINAL)

    loo = []
    for site in ORIGINAL:
        remain = [s for s in ORIGINAL if s != site]
        rec = score_of(scores, remain)
        loo.append(
            {
                "left_out": site,
                "left_out_label": LABELS[site],
                "remaining_portfolio": pid(remain),
                "served_of_34": rec["served_of_34"],
                "unresolved_of_34": rec["unresolved_of_34"],
                "gain_of_left_out_site": int(i3["served_of_34"]) - int(rec["served_of_34"]),
                "original_I3_served": i3["served_of_34"],
            }
        )
    write_csv(out / "leave_one_out.csv", loo)

    orders = []
    for order in itertools.permutations(ORIGINAL):
        built = []
        prev = empty
        for step, site in enumerate(order, start=1):
            built.append(site)
            rec = score_of(scores, built)
            orders.append(
                {
                    "order": " then ".join(LABELS[s] for s in order),
                    "step": step,
                    "added": site,
                    "added_label": LABELS[site],
                    "portfolio_id": pid(built),
                    "served_of_34": rec["served_of_34"],
                    "unresolved_of_34": rec["unresolved_of_34"],
                    "step_gain": int(rec["served_of_34"]) - int(prev["served_of_34"]),
                    "cumulative_gain_from_empty": int(rec["served_of_34"]) - int(empty["served_of_34"]),
                }
            )
            prev = rec
    write_csv(out / "six_addition_orders.csv", orders)

    per_site = []
    for site in sorted(I_MAP["I3"] | set(ORIGINAL) | {s for s in scores if scores[s]["n_sites"] == "1" or scores[s]["n_sites"] == 1}):
        pass
    singles = [r for r in scores.values() if int(r["n_sites"]) == 1]
    for rec in sorted(singles, key=lambda r: r["portfolio_id"]):
        per_site.append(
            {
                "site": rec["portfolio_id"],
                "served_of_34": rec["served_of_34"],
                "unresolved_of_34": rec["unresolved_of_34"],
                "gain_vs_empty": int(rec["served_of_34"]) - int(empty["served_of_34"]),
            }
        )
    write_csv(out / "per_site_gains.csv", per_site)

    spread = []
    for n in range(0, 10):
        group = [r for r in scores.values() if int(r["n_sites"]) == n]
        vals = [int(r["served_of_34"]) for r in group]
        his = [int(r["served_of_34"]) + int(r["unresolved_of_34"]) for r in group]
        leaders = [r["portfolio_id"] for r in group if int(r["served_of_34"]) == max(vals)]
        spread.append(
            {
                "n_sites": n,
                "n_portfolios": len(group),
                "min_served": min(vals),
                "max_served": max(vals),
                "max_upper_bound": max(his),
                "n_leaders": len(leaders),
                "leaders": ";".join(leaders),
            }
        )
    write_csv(out / "portfolio_size_spread.csv", spread)
    summary = {
        "empty_served": int(empty["served_of_34"]),
        "original_I3_served": int(i3["served_of_34"]),
        "original_I3_unresolved": int(i3["unresolved_of_34"]),
        "leave_one_out": loo,
        "n_orders": 6,
        "n_singles": len(per_site),
    }
    (out / "portfolio_rank_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
