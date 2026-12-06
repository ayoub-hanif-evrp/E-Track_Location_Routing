#!/usr/bin/env python3
"""Fail on any skipped test that is not in tests/skip_policy.json (Step 10, S10-02).

Usage:
  pytest -m "not integration" --junitxml=unit.xml
  python scripts/final_evidence/check_test_skips.py unit.xml [--json out.json]

Exit 0: every skip is allowlisted with a category and reason.
Exit 1: at least one unlisted skip (mandatory skip -> job fails).
Exit 2: junit file missing or unreadable.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "tests" / "skip_policy.json"


def collect(junit: Path) -> tuple[int, int, list[dict]]:
    root = ET.parse(junit).getroot()
    total = skipped_n = 0
    skips = []
    for tc in root.iter("testcase"):
        total += 1
        sk = tc.find("skipped")
        if sk is None:
            continue
        skipped_n += 1
        key = f"{tc.get('classname')}::{tc.get('name')}"
        skips.append({"key": key, "message": sk.get("message") or (sk.text or "").strip()})
    return total, skipped_n, skips


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("junit", type=Path)
    ap.add_argument("--policy", type=Path, default=POLICY)
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()
    if not args.junit.exists():
        print(f"junit file missing: {args.junit}")
        return 2
    try:
        total, n_skip, skips = collect(args.junit)
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"cannot read inputs: {type(exc).__name__}: {exc}")
        return 2
    allowed = {e["key"]: e for e in policy.get("allowed_skips", [])}
    unexpected = [s for s in skips if s["key"] not in allowed]
    seen = {s["key"] for s in skips}
    stale = [k for k in allowed if k not in seen]
    summary = {
        "junit": str(args.junit),
        "policy": str(args.policy.relative_to(ROOT)).replace("\\", "/") if args.policy.is_relative_to(ROOT) else str(args.policy),
        "total_tests": total,
        "skipped": n_skip,
        "allowlisted_skips": len(skips) - len(unexpected),
        "unexpected_skips": unexpected,
        "allowlisted_not_occurring": stale,
        "passed": not unexpected,
    }
    print(json.dumps(summary, indent=2))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    if unexpected:
        print(f"FAIL: {len(unexpected)} unallowlisted skipped test(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
