#!/usr/bin/env python3
"""Balanced 14-direction 50% extension at I0–I3. Distinct from the historical 224 policy rows."""
from __future__ import annotations

import json
import time

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import (  # noqa: E402
    load_ckpt,
    prepare_protocol,
    read_csv,
    replay_actions,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.paths import ART, ROOT  # noqa: E402
from astra_review.session import load_solver_actions  # noqa: E402
from witness_certify_declared_infra import installed_ids_for_infra  # noqa: E402

VEHICLES = ("eactros_600", "volvo_475")
INFRAS = ("I0", "I1", "I2", "I3")


def main() -> int:
    panel = read_csv(ART / "phase2" / "panel_results.csv")
    index = read_csv(ART / "phase2" / "panel_index.csv")
    ods = sorted({r["od_id"] for r in panel})
    existing = {(r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["infra_tag"]): r for r in panel}
    index_map = {r["physical_key"]: r for r in index}
    out = ART / "phase3" / "departure_balanced"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    rows = []
    n_prep = n_replay = n_solve = n_reuse = 0
    t0 = time.perf_counter()
    for vehicle in VEHICLES:
        for od in ods:
            for soc in (0.5, 0.8):
                pack = None
                for infra in INFRAS:
                    key = (vehicle, od, soc, infra)
                    physical = f"{vehicle}|{od}|{soc}|{infra}"
                    path = ckpt / f"{physical.replace('|', '_')}.json"
                    cached = load_ckpt(path)
                    if cached:
                        rows.append(cached)
                        continue
                    if key in existing:
                        rec = existing[key]
                        row = {
                            "physical_key": physical,
                            "vehicle_key": vehicle,
                            "od_id": od,
                            "soc_frac": soc,
                            "infra_tag": infra,
                            "disposition": rec["disposition"],
                            "reason": "reused_primary_panel",
                            "evidence_level": "proven_equivalent_reuse",
                            "min_soc": rec.get("min_soc"),
                            "in_primary": True,
                        }
                        n_reuse += 1
                        save_ckpt(path, row)
                        rows.append(row)
                        continue
                    if pack is None:
                        pack = prepare_protocol(vehicle_key=vehicle, od_id=od, soc=soc)
                        n_prep += 1
                    installed = installed_ids_for_infra(infra)
                    # A nested I3 witness is not assumed. Solve or, if a primary 80% witness exists, do not transfer it.
                    solved = solve_installed(pack, installed, refrigeration_on=True)
                    n_solve += 1
                    row = {
                        "physical_key": physical,
                        "vehicle_key": vehicle,
                        "od_id": od,
                        "soc_frac": soc,
                        "infra_tag": infra,
                        "disposition": solved["disposition"],
                        "reason": solved["reason"],
                        "evidence_level": solved["evidence_level"],
                        "min_soc": solved.get("min_soc"),
                        "objective": solved.get("objective"),
                        "solver_status": solved.get("solver_status"),
                        "termination_reason": solved.get("termination_reason"),
                        "n_expansions": solved.get("n_expansions"),
                        "in_primary": False,
                    }
                    save_ckpt(path, row)
                    rows.append(row)
                    print(row["disposition"], physical, row["reason"], flush=True)
    write_csv(out / "balanced_panel.csv", rows)
    # Added departure energy: 80% vs 50% physical kWh.
    usable = {"eactros_600": 600.0, "volvo_475": 475.0}
    summary_rows = []
    for vehicle in VEHICLES:
        for soc in (0.5, 0.8):
            for infra in INFRAS:
                group = [r for r in rows if r["vehicle_key"] == vehicle and float(r["soc_frac"]) == soc and r["infra_tag"] == infra]
                summary_rows.append(
                    {
                        "vehicle_key": vehicle,
                        "soc_frac": soc,
                        "infra_tag": infra,
                        "F": sum(1 for r in group if r["disposition"] == "F"),
                        "I": sum(1 for r in group if r["disposition"] == "I"),
                        "U": sum(1 for r in group if r["disposition"] == "U"),
                        "N": len(group),
                        "departure_kwh_physical": soc * usable[vehicle],
                    }
                )
    write_csv(out / "balanced_coverage.csv", summary_rows)
    summary = {
        "n_ods": len(ods),
        "n_rows": len(rows),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "n_reuse": n_reuse,
        "F": sum(1 for r in rows if r["disposition"] == "F"),
        "I": sum(1 for r in rows if r["disposition"] == "I"),
        "U": sum(1 for r in rows if r["disposition"] == "U"),
        "wall_s": time.perf_counter() - t0,
        "note": "224 distinct vehicle-direction-SOC-infra scenarios. Not the historical 224 policy rows. Added 80% vs 50% energy is not an equal-cost intervention.",
    }
    (out / "balanced_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
