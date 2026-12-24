#!/usr/bin/env python3
"""Six-case depot-SOC vs site intervention table from the primary panel."""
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

from astra_review.paths import ART, RUN, primary_panel_csv  # noqa: E402

LOW = [
    ("eactros_600", "casa_agadir"),
    ("eactros_600", "casa_marrakech"),
    ("eactros_600", "marrakech_agadir"),
    ("volvo_475", "casa_agadir"),
    ("volvo_475", "casa_marrakech"),
    ("volvo_475", "marrakech_agadir"),
]


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def served(disp: str) -> str:
    if disp == "F":
        return "served"
    if disp == "I":
        return "infeasible"
    return "unresolved"


def classify(i0_50, i3_50, i0_80, i3_80) -> str:
    s = {k: v == "served" for k, v in {
        "i0_50": i0_50, "i3_50": i3_50, "i0_80": i0_80, "i3_80": i3_80
    }.items()}
    if any(v == "unresolved" for v in (i0_50, i3_50, i0_80, i3_80)):
        return "unresolved"
    if s["i0_80"] and s["i3_80"] and not s["i0_50"] and not s["i3_50"]:
        return "starting_charge_alone"
    if s["i3_50"] and not s["i0_50"] and not s["i0_80"]:
        return "sites_alone"
    if s["i0_80"] and not s["i0_50"] and not s["i3_50"]:
        return "starting_charge_alone"
    if (not s["i0_50"]) and s["i3_50"]:
        return "sites_enable_low_soc"
    if (not s["i0_50"]) and (not s["i3_50"]) and s["i0_80"]:
        return "starting_charge_alone"
    if (not s["i0_50"]) and (not s["i3_50"]) and (not s["i0_80"]) and s["i3_80"]:
        return "both_needed"
    if (not s["i0_50"]) and (not s["i3_50"]) and (not s["i0_80"]) and (not s["i3_80"]):
        return "neither"
    if s["i0_50"] and s["i3_50"]:
        return "already_feasible_at_50"
    if s["i0_80"] and s["i3_50"]:
        return "either_works"
    return "mixed_or_nonmonotone"


def main() -> int:
    panel = rows(primary_panel_csv())
    idx = {(r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["infra_tag"]): r for r in panel}
    out_rows = []
    for veh, od in LOW:
        rec = {}
        for soc in (0.5, 0.8):
            for tag in ("I0", "I3"):
                r = idx.get((veh, od, soc, tag))
                rec[f"{tag}_{int(soc*100)}"] = None if r is None else served(r["disposition"])
        rec.update(vehicle_key=veh, od_id=od)
        rec["class"] = classify(rec["I0_50"], rec["I3_50"], rec["I0_80"], rec["I3_80"])
        # Discrete legacy_round departure energies used by the primary protocol.
        init = {"eactros_600": {50: 300, 80: 480}, "volvo_475": {50: 238, 80: 380}}[veh]
        rec["init_kwh_50"] = init[50]
        rec["init_kwh_80"] = init[80]
        rec["kwh_added_50_to_80"] = init[80] - init[50]
        rec["kwh_source"] = "legacy_round discrete init; eActros 600 kWh usable, Volvo 475 kWh usable"
        out_rows.append(rec)
    outs = [RUN / "phase3" / "departure", ART / "phase3" / "departure"]
    for out in outs:
        out.mkdir(parents=True, exist_ok=True)
        with (out / "six_case_interventions.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            w.writeheader()
            w.writerows(out_rows)
    n80_i0 = sum(1 for r in out_rows if r["I0_80"] == "served")
    n80_i3 = sum(1 for r in out_rows if r["I3_80"] == "served")
    n50_i0 = sum(1 for r in out_rows if r["I0_50"] == "served")
    n50_i3 = sum(1 for r in out_rows if r["I3_50"] == "served")
    summary = {
        "n": 6,
        "I0_80": n80_i0,
        "I3_80": n80_i3,
        "I0_50": n50_i0,
        "I3_50": n50_i3,
        "rows": out_rows,
    }
    for out in outs:
        (out / "departure_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("n", "I0_80", "I3_80", "I0_50", "I3_50")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
