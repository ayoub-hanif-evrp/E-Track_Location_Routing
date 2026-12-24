#!/usr/bin/env python3
"""Tiny stage used to exercise run.py fixture chaining without solver calls."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/astra_review/final_v1/fixture"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["ok", "unresolved", "fail"])
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    counter = OUT / "calls.json"
    payload = {"calls": []}
    if counter.is_file():
        payload = json.loads(counter.read_text(encoding="utf-8"))
    payload["calls"].append({"mode": args.mode, "resume": args.resume})
    counter.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if args.mode == "fail":
        return 1
    if args.mode == "unresolved":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
