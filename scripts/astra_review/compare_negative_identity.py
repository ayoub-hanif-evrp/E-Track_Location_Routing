#!/usr/bin/env python3
"""Compare historical negative identities with a fresh primary prepare."""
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

from astra_review.eval_ops import prepare_protocol
from astra_review.paths import FE, LEGACY_ART

NEG = (
    FE
    / "experiments/publication_validation_2026_12_13/residual_2026_12_13"
    / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv"
)


def main() -> int:
    rows = list(csv.DictReader(NEG.open(encoding="utf-8-sig")))
    setups = sorted({(r["vehicle_key"], r["od_id"], float(r["soc_frac"])) for r in rows})
    out = []
    packs = {}
    for vehicle, od, soc in setups:
        pack = prepare_protocol(vehicle_key=vehicle, od_id=od, soc=soc)
        packs[(vehicle, od, soc)] = pack
        print("prepared", vehicle, od, soc, flush=True)
    for r in rows:
        pack = packs[(r["vehicle_key"], r["od_id"], float(r["soc_frac"]))]
        meta = pack["meta"]
        rec = {
            "physical_key": f"{r['vehicle_key']}|{r['od_id']}|{r['soc_frac']}|{r['infra_tag']}",
            "hist_physical": r["resolved_physical_identity_sha256"],
            "now_physical": meta.get("resolved_physical_identity_sha256"),
            "hist_graph": r["graph_members_digest"],
            "hist_terrain": r["terrain_hash"],
            "now_terrain": meta.get("terrain_hash"),
            "hist_q": None,
            "termination": r["termination_reason"],
            "status": r["status"],
            "n_expansions": r["n_expansions"],
        }
        rec["physical_match"] = rec["hist_physical"] == rec["now_physical"]
        rec["terrain_match"] = rec["hist_terrain"] == rec["now_terrain"]
        out.append(rec)
        print(rec["physical_key"], "physical", rec["physical_match"], "terrain", rec["terrain_match"], flush=True)
    dest = LEGACY_ART / "final_v1"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "negative_identity_compare.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    n_match = sum(1 for r in out if r["physical_match"] and r["terrain_match"])
    print(json.dumps({"n": len(out), "identity_match": n_match}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
