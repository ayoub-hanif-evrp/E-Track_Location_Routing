#!/usr/bin/env python3
"""Read-only historical recount of frozen final_evidence (Phase 0)."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results" / "final_evidence"


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    panel = rows(FE / "tables/results/R-T37_matched_corrected_224_panel.csv")
    union = {
        r["od_id"]: set(filter(None, r["station_keys_on_union"].split(",")))
        for r in rows(FE / "dataset/od_station_keys_on_union.csv")
    }
    keys: dict[tuple, tuple] = {}
    projected: dict[tuple, set] = defaultdict(set)
    for r in panel:
        k = (r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["infra_tag"])
        assert r["operationally_served"] in {"True", "False"}
        outcome = (
            r["operationally_served"] == "True",
            r["objective"],
            r["min_soc"],
            r["arrival_soc"],
        )
        assert keys.setdefault(k, outcome) == outcome
        sites = {x.removeprefix("y_") for x in r["installed"].split(",") if x}
        projected[k[:3], tuple(sorted(sites & union[k[1]]))].add(outcome)

    assert len(panel) == 224 and len(keys) == 136
    assert all(len(v) == 1 for v in projected.values())
    base = {k[:3] for k in keys}
    print("policy rows, physical keys, projected local cases", len(panel), len(keys), len(projected))
    print("possible local cases over all site sets", sum(2 ** len(union[k[1]]) for k in base))
    for tag in ("I0", "I1", "I2", "I3"):
        group = [v[0] for k, v in keys.items() if k[3] == tag]
        print(tag, sum(group), len(group))

    b3 = rows(
        FE
        / "experiments/referee_2026_12_07_closeout/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
    )
    assert len(b3) == 97
    for r in b3:
        digest = hashlib.sha256((ROOT / r["trace_path"]).read_bytes()).hexdigest()
        assert digest == r["trace_sha256"], (r["trace_path"], digest, r["trace_sha256"])

    fc = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14"
    pairs = rows(fc / "g2_unlocks/STRICT_INFRA_UNLOCKS.csv")
    print(
        "hashes verified",
        len(b3),
        "transition classes",
        Counter(r["claim_level"] for r in pairs),
    )
    for r in pairs:
        blob = json.loads((ROOT / r["b3_trace_path"]).read_text(encoding="utf-8"))
        actions = json.loads(blob["action_trace_json"]) if isinstance(blob["action_trace_json"], str) else blob["action_trace_json"]
        print(
            r["pair_id"],
            [
                (a["action_type"], round(a["dt_s"] / 60, 2))
                for a in actions
                if a["action_type"] != "DRIVE"
            ],
        )

    served = sum(1 for v in keys.values() if v[0])
    print("served physical keys", served, "negative", len(keys) - served)
    veh_od_soc = {(k[0], k[1], k[2]) for k in keys}
    print("distinct vehicle/OD/SOC cases", len(veh_od_soc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
