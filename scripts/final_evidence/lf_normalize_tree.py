#!/usr/bin/env python3
"""LF-normalize every manifest-covered text file under results/final_evidence.

The release manifest hashes on-disk bytes; Git (eol=lf) stores LF. Any CRLF
file left on disk therefore produces a manifest that fails in a clean Linux
checkout. Normalizing only git-status files misses unmodified CRLF files.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
TEXT_SUFFIXES = {".md", ".csv", ".json", ".py", ".txt", ".yaml", ".yml", ".svg"}


def main() -> int:
    n = 0
    total = 0
    for p in sorted(FE.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        total += 1
        data = p.read_bytes()
        if b"\r\n" in data or b"\r" in data:
            p.write_bytes(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
            n += 1
            print("LF", p.relative_to(ROOT))
    print(f"normalized {n} of {total} text files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
