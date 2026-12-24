#!/usr/bin/env python3
"""Escalate the two unresolved Volvo Casa–Agadir 50% local portfolio settings."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time


from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import (  # noqa: E402
    ESC_EXPANSIONS,
    ESC_SECONDS,
    classify_eval,
    load_ckpt,
    prepare_protocol,
    read_csv,
    save_ckpt,
    write_csv,
)
from astra_review.paths import ART  # noqa: E402
from protocol_prepare import evaluate_prepared  # noqa: E402
from astra_review.declared_infra import installed_ids_for_declared  # noqa: E402

TARGETS = [
    ("volvo_475", "casa_agadir", 0.5, frozenset({"benguerir_ca", "settat_ca"}), {"y_benguerir_ca", "y_settat_ca"}),
    (
        "volvo_475",
        "casa_agadir",
        0.5,
        frozenset({"amskroud_ca", "benguerir_ca", "settat_ca"}),
        {"y_amskroud_ca", "y_benguerir_ca", "y_settat_ca"},
    ),
]


def main() -> int:
    out = ART / "phase3" / "portfolio"
    ckpt = out / "checkpoints"
    rows = []
    t0 = time.perf_counter()
    pack = prepare_protocol(vehicle_key="volvo_475", od_id="casa_agadir", soc=0.5)
    for vehicle, od, soc, local, installed in TARGETS:
        stem = f"{vehicle}_{od}_{soc}_{','.join(sorted(local))}".replace(",", "-")
        path = ckpt / f"{stem}.json"
        esc_path = ckpt / f"{stem}.escalated.json"
        cached_esc = load_ckpt(path) if path.is_file() and (load_ckpt(path) or {}).get("escalated") else load_ckpt(esc_path)
        if cached_esc and cached_esc.get("escalated"):
            rows.append(cached_esc)
            print(cached_esc["disposition"], cached_esc["local_id"], cached_esc["reason"], "cached", flush=True)
            continue
        ev = evaluate_prepared(
            pack,
            installed=set(installed_ids_for_declared(installed)),
            max_seconds=ESC_SECONDS,
            max_expansions=ESC_EXPANSIONS,
            include_energy_only=False,
        )
        classified = classify_eval(ev, refrigeration_on=True)
        rec = {
            "local_id": f"{vehicle}|{od}|{soc}|{','.join(sorted(local))}",
            "vehicle_key": vehicle,
            "od_id": od,
            "soc_frac": soc,
            "local_keys": ",".join(sorted(local)),
            "disposition": classified["disposition"],
            "reason": classified["reason"],
            "evidence_level": classified["evidence_level"],
            "min_soc": ev.get("min_soc"),
            "objective": ev.get("objective"),
            "solver_status": ev.get("status") or ev.get("solver_status"),
            "termination_reason": ev.get("termination_reason"),
            "n_expansions": ev.get("n_expansions"),
            "representative": "+".join(sorted(installed)),
            "escalated": True,
            "limits": {"max_seconds": ESC_SECONDS, "max_expansions": ESC_EXPANSIONS},
            "note": "Escalated after the 300 s / 1e6 unresolved checkpoint. Not an unchanged repeat.",
        }
        if classified["disposition"] in {"F", "I"}:
            save_ckpt(path, rec)
        else:
            save_ckpt(ckpt / f"{stem}.escalated.json", rec)
        rows.append(rec)
        print(rec["disposition"], rec["local_id"], rec["reason"], rec.get("n_expansions"), flush=True)

    # Rebuild local table statuses if escalation closed a cell.
    local_rows = read_csv(out / "local_settings.csv")
    by_id = {r["local_id"]: r for r in local_rows}
    for rec in rows:
        if rec["disposition"] in {"F", "I"}:
            by_id[rec["local_id"]].update(
                {
                    "disposition": rec["disposition"],
                    "reason": rec["reason"],
                    "evidence_level": rec["evidence_level"],
                    "min_soc": rec.get("min_soc") or "",
                    "objective": rec.get("objective") or "",
                    "solver_status": rec.get("solver_status") or "",
                    "termination_reason": rec.get("termination_reason") or "",
                    "n_expansions": rec.get("n_expansions") or "",
                }
            )
    write_csv(out / "local_settings.csv", list(by_id.values()))
    write_csv(out / "unresolved_escalation.csv", rows)
    # Rebuild portfolio scores from the updated local table.
    from experiment_portfolio import SITES, all_subsets, subset_id
    from witness_certify_declared_infra import I_MAP

    panel = read_csv(ART / "phase2" / "panel_results.csv")
    cases = sorted({(r["vehicle_key"], r["od_id"], float(r["soc_frac"])) for r in panel})
    map_rows = read_csv(out / "portfolio_map.csv")
    local_rows = list(by_id.values())
    local_index = {(r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["local_keys"]): r for r in local_rows}
    map_index = {(r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["portfolio_id"]): r["local_keys"] for r in map_rows}
    scores = []
    for sub in all_subsets(SITES):
        pid = subset_id(sub)
        served = unresolved = 0
        for vehicle, od, soc in cases:
            loc = local_index[(vehicle, od, soc, map_index[(vehicle, od, soc, pid)])]
            if loc["disposition"] == "F":
                served += 1
            elif loc["disposition"] == "U":
                unresolved += 1
        scores.append(
            {
                "portfolio_id": pid,
                "n_sites": len(sub),
                "served_of_34": served,
                "unresolved_of_34": unresolved,
                "coverage_lo": served / 34,
                "coverage_hi": (served + unresolved) / 34,
                "is_original_I0": sub == I_MAP["I0"],
                "is_original_I1": sub == I_MAP["I1"],
                "is_original_I2": sub == I_MAP["I2"],
                "is_original_I3": sub == I_MAP["I3"],
            }
        )
    write_csv(out / "portfolio_scores.csv", scores)
    triples = [r for r in scores if r["n_sites"] == 3]
    triples_sorted = sorted(triples, key=lambda r: (-r["served_of_34"], r["unresolved_of_34"], r["portfolio_id"]))
    write_csv(out / "three_site_comparison.csv", triples_sorted)
    orig = next(r for r in triples if r["is_original_I3"])
    summary_port = json.loads((out / "portfolio_summary.json").read_text(encoding="utf-8"))
    summary_port["n_local_U"] = sum(1 for r in local_rows if r["disposition"] == "U")
    summary_port["original_I3_served"] = orig["served_of_34"]
    summary_port["original_I3_unresolved"] = orig["unresolved_of_34"]
    summary_port["original_I3_ties"] = [r["portfolio_id"] for r in triples if r["served_of_34"] == orig["served_of_34"]]
    summary_port["best_triple_served"] = triples_sorted[0]["served_of_34"]
    summary_port["n_best_triples"] = sum(1 for r in triples if r["served_of_34"] == triples_sorted[0]["served_of_34"])
    (out / "portfolio_summary.json").write_text(json.dumps(summary_port, indent=2), encoding="utf-8")
    summary = {
        "n": len(rows),
        "F": sum(1 for r in rows if r["disposition"] == "F"),
        "I": sum(1 for r in rows if r["disposition"] == "I"),
        "U": sum(1 for r in rows if r["disposition"] == "U"),
        "wall_s": time.perf_counter() - t0,
    }
    (out / "unresolved_escalation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
