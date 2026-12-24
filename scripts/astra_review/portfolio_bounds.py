#!/usr/bin/env python3
"""Distinct portfolio counts and rank bounds from saved tables. No solver calls."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import ART, RUN, family_table  # noqa: E402


def main() -> int:
    port = RUN / "phase3" / "portfolio" if (RUN / "phase3" / "portfolio" / "three_site_comparison.csv").is_file() else ART / "phase3" / "portfolio"
    triples = pd.read_csv(port / "three_site_comparison.csv")
    scores = pd.read_csv(port / "portfolio_scores.csv")
    local = pd.read_csv(port / "local_settings.csv")
    terrain = family_table("portfolio_terrain", "leading_triples_terrain_local.csv")
    current = port == RUN / "phase3" / "portfolio"
    unresolved_locals = local[local.get("disposition", local.columns[0]).astype(str).eq("U")] if "disposition" in local.columns else local
    if "disposition" in local.columns:
        unresolved_locals = local[local.disposition.astype(str) == "U"]
    report = {
        "n_triples": int(len(triples)),
        "n_portfolios": int(len(scores)),
        "unresolved_triples": int((triples.unresolved_of_34 > 0).sum()),
        "unresolved_portfolios": int((scores.unresolved_of_34 > 0).sum()),
        "unresolved_triple_rows": triples.loc[
            triples.unresolved_of_34 > 0,
            ["portfolio_id", "served_of_34", "unresolved_of_34", "coverage_lo", "coverage_hi"],
        ].to_dict("records"),
        "triple_upper_bounds": sorted(
            {int(round(float(v) * 34)) for v in triples.loc[triples.unresolved_of_34 > 0, "coverage_hi"]}
        ),
        "verified_best_triple": int(triples.served_of_34.max()),
        "n_tied_at_verified_best": int((triples.served_of_34 == triples.served_of_34.max()).sum()),
        "original_I3_served": int(triples.loc[triples.is_original_I3.astype(str).str.lower().isin(["true", "1"]), "served_of_34"].iloc[0])
        if "is_original_I3" in triples.columns and triples.is_original_I3.astype(str).str.lower().isin(["true", "1"]).any()
        else None,
        "unresolved_local_columns": list(local.columns),
        "unresolved_local_n": int(len(unresolved_locals)) if "disposition" in local.columns else None,
        "terrain_local_present": terrain.is_file(),
        "scope": "corrected_geometry" if current else "previous_geometry",
        "note": "Counts are distinct portfolios. Previous two-local / 28-of-34 claims are obsolete if these tables still hold.",
    }
    if terrain.is_file():
        tloc = pd.read_csv(terrain)
        report["terrain_local_columns"] = list(tloc.columns)
        if "disposition" in tloc.columns:
            report["terrain_unresolved_locals"] = tloc.loc[tloc.disposition.astype(str) == "U"].to_dict("records")
    RUN.mkdir(parents=True, exist_ok=True)
    (RUN / "portfolio_bounds.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    triples.loc[triples.unresolved_of_34 > 0].to_csv(RUN / "unresolved_triples.csv", index=False)
    print(json.dumps({k: report[k] for k in report if k not in {"unresolved_triple_rows", "terrain_unresolved_locals"}}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
