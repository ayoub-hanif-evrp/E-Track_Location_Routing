#!/usr/bin/env python3
"""Attach explicit charge and HOS flags to reused primary portfolio witnesses."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import read_csv, write_csv  # noqa: E402
from astra_review.paths import RUN, primary_panel_csv  # noqa: E402


def ckpt_stem(vehicle: str, od: str, soc: float, local_keys: str) -> str:
    local_txt = local_keys or "none"
    return f"{vehicle}_{od}_{soc}_{local_txt}".replace("|", "_").replace(",", "-")


def main() -> int:
    out = RUN / "phase3" / "portfolio"
    local = read_csv(out / "local_settings.csv")
    prim = {
        (r["vehicle_key"], r["od_id"], str(float(r["soc_frac"])), r["infra_tag"]): r
        for r in read_csv(primary_panel_csv())
    }
    ckpt = out / "checkpoints"
    filled = 0
    missing = []
    for row in local:
        if row["disposition"] != "F":
            continue
        if str(row.get("charge_ok")).lower() == "true" and str(row.get("hos_ok")).lower() == "true":
            continue
        tag = row.get("reuse_tag")
        if not tag:
            missing.append(row["local_id"])
            continue
        src = prim[(row["vehicle_key"], row["od_id"], str(float(row["soc_frac"])), tag)]
        if src["disposition"] != "F" or str(src.get("charge_ok")).lower() != "true" or str(src.get("hos_ok")).lower() != "true":
            raise SystemExit(f"primary reuse flags incomplete: {row['local_id']}")
        row["charge_ok"] = "True"
        row["hos_ok"] = "True"
        row["geometry"] = src.get("geometry")
        filled += 1
        path = ckpt / f"{ckpt_stem(row['vehicle_key'], row['od_id'], float(row['soc_frac']), row.get('local_keys') or '')}.json"
        if path.is_file():
            blob = json.loads(path.read_text(encoding="utf-8"))
            ident = blob.get("identity")
            blob["charge_ok"] = True
            blob["hos_ok"] = True
            blob["geometry"] = src.get("geometry")
            if ident:
                from astra_review.checkpoint import save_atomic

                save_atomic(path, {k: v for k, v in blob.items() if k not in {"schema", "identity"}}, ident)
    write_csv(out / "local_settings.csv", local)
    f_rows = [r for r in local if r["disposition"] == "F"]
    still = [r["local_id"] for r in f_rows if str(r.get("charge_ok")).lower() != "true" or str(r.get("hos_ok")).lower() != "true"]
    print(json.dumps({"filled_reuse": filled, "missing_nonreuse": missing, "still_missing": still}, indent=2))
    return 2 if missing or still else 0


if __name__ == "__main__":
    raise SystemExit(main())
