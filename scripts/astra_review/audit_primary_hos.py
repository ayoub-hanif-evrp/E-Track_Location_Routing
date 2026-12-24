#!/usr/bin/env python3
"""Independent chronological HOS audit of primary F witnesses. Does not pad traces."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time
from collections import defaultdict

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import prepare_protocol, read_csv, replay_actions, write_csv
from astra_review.paths import ART, ROOT
from astra_review.session import load_solver_actions
from astra_review.declared_infra import installed_ids_for_infra


def main() -> int:
    out = ART / "phase2" / "hos_audit"
    out.mkdir(parents=True, exist_ok=True)
    panel = read_csv(ART / "phase2" / "panel_results.csv")
    index = {r["physical_key"]: r for r in read_csv(ART / "phase2" / "panel_index.csv")}
    by_setup: dict[tuple, list[dict]] = defaultdict(list)
    for rec in panel:
        if rec["disposition"] == "F":
            by_setup[(rec["vehicle_key"], rec["od_id"], float(rec["soc_frac"]))].append(rec)
    rows = []
    n_prep = n_replay = 0
    t0 = time.perf_counter()
    for setup, keys in sorted(by_setup.items()):
        pack = prepare_protocol(vehicle_key=setup[0], od_id=setup[1], soc=setup[2])
        n_prep += 1
        for rec in sorted(keys, key=lambda r: r["infra_tag"]):
            evid = index[rec["physical_key"]].get("evidence_path")
            row = {
                "physical_key": rec["physical_key"],
                "infra_tag": rec["infra_tag"],
                "evidence_path": evid,
                "hos_ok": False,
                "replay_ok": False,
                "reason": "missing_evidence",
            }
            if evid:
                actions = load_solver_actions(ROOT / evid)
                fx = replay_actions(
                    pack,
                    installed_ids_for_infra(rec["infra_tag"]),
                    actions,
                    refrigeration_on=True,
                    name=f"hos|{rec['physical_key']}",
                )
                n_replay += 1
                row.update(
                    {
                        "hos_ok": bool(fx.get("hos_ok")),
                        "hos_schedule_ok": fx.get("hos_schedule_ok"),
                        "hos_needed": fx.get("hos_needed"),
                        "daily_driving_ok": fx.get("daily_driving_ok"),
                        "daily_driving_min": fx.get("daily_driving_min"),
                        "replay_ok": bool(fx.get("replay_ok")),
                        "min_soc": fx.get("min_soc"),
                        "reason": None if fx.get("replay_ok") else fx.get("first_violation"),
                    }
                )
            rows.append(row)
            print(("OK" if row["replay_ok"] else "FAIL"), rec["physical_key"], row["reason"], flush=True)
    write_csv(out / "primary_hos_audit.csv", rows)
    summary = {
        "n_F": len(rows),
        "n_replay_ok": sum(1 for r in rows if r["replay_ok"]),
        "n_hos_ok": sum(1 for r in rows if r["hos_ok"]),
        "n_fail": sum(1 for r in rows if not r["replay_ok"]),
        "n_prepare": n_prep,
        "n_replay": n_replay,
        "wall_s": time.perf_counter() - t0,
        "note": "Original traces only. A needed pad is a failed audit, not a repair.",
    }
    (out / "primary_hos_audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["n_fail"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
