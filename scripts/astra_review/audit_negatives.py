#!/usr/bin/env python3
"""Per-case audit of the 39 previously reported negatives. Does not reuse I labels."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import FE, PRIMARY_GEOMETRY, RUN  # noqa: E402

NEG = (
    FE
    / "experiments/publication_validation_2026_12_13/residual_2026_12_13"
    / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv"
)


def main() -> int:
    rows = list(csv.DictReader(NEG.open(encoding="utf-8-sig")))
    ident_path = RUN / "negative_identity_compare.json"
    identity = {}
    if ident_path.is_file():
        for rec in json.loads(ident_path.read_text(encoding="utf-8")):
            identity[rec["physical_key"]] = rec
    geom_path = RUN / "geometry_segment_compare.json"
    geom = json.loads(geom_path.read_text(encoding="utf-8")) if geom_path.is_file() else {}
    physics_changed = bool(geom.get("physics_changed"))
    out = []
    for r in rows:
        key = f"{r['vehicle_key']}|{r['od_id']}|{float(r['soc_frac']):g}|{r['infra_tag']}"
        ident_rec = identity.get(key) or identity.get(
            f"{r['vehicle_key']}|{r['od_id']}|{r['soc_frac']}|{r['infra_tag']}"
        ) or {}
        raw_ok = r.get("status") == "INFEASIBLE" and r.get("termination_reason") == "infeasible_frontier_exhausted"
        budget_ok = str(r.get("max_seconds")) in {"300", "300.0"} and str(r.get("max_expansions")) in {
            "1000000",
            "1_000_000",
        }
        identity_json = {}
        try:
            identity_json = json.loads(r.get("evaluated_run_identity_json") or "{}")
        except json.JSONDecodeError:
            identity_json = {}
        infra = identity_json.get("infrastructure_optimization") or {}
        rec = {
            "physical_key": key,
            "historical_status": r.get("status"),
            "historical_termination": r.get("termination_reason"),
            "raw_exhaustion": raw_ok,
            "budget_300_1e6": budget_ok,
            "n_expansions": r.get("n_expansions"),
            "physical_match_legacy_prepare": ident_rec.get("physical_match"),
            "terrain_match_legacy_prepare": ident_rec.get("terrain_match"),
            "recorded_hos_rest_nodes": infra.get("hos_rest_nodes"),
            "recorded_station_powers": infra.get("effective_station_powers_kw"),
            "identity_json_complete": bool(infra.get("hos_rest_nodes")) and bool(infra.get("effective_station_powers_kw")),
            "primary_geometry": PRIMARY_GEOMETRY,
            "geometry_physics_changed": physics_changed,
            "reuse_I": False,
            "corrected_disposition": "U",
            "reason": None,
        }
        if not raw_ok:
            rec["reason"] = "missing_raw_exhaustion"
        elif physics_changed:
            rec["reason"] = "historical_exhaustion_used_legacy_horizontal_asin_physics"
        elif not ident_rec.get("physical_match"):
            rec["reason"] = "physical_identity_unmatched_or_unchecked"
        elif not rec["identity_json_complete"]:
            rec["reason"] = "evaluated_run_identity_omits_rest_nodes_or_station_powers"
        else:
            rec["reason"] = "effective_search_equality_unproven"
        out.append(rec)
    dest = RUN / "negative_audit.csv"
    RUN.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    summary = {
        "n": len(out),
        "raw_exhaustion": sum(1 for r in out if r["raw_exhaustion"]),
        "reuse_I": 0,
        "U": len(out),
        "physics_changed": physics_changed,
        "note": "Wrapper labels and four scenario flags are not I. Historical negatives stay U until a corrected-geometry solve or a per-case reuse proof.",
    }
    (RUN / "negative_audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
