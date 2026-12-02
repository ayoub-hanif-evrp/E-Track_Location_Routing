#!/usr/bin/env python3
"""LF-normalize modified/untracked text files from git status."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXT_SUFFIXES = {".md", ".csv", ".json", ".py", ".ps1", ".txt", ".yaml", ".yml", ".sh"}


def main() -> int:
    out = subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=ROOT, text=True
    )
    n = 0
    for line in out.splitlines():
        if len(line) < 4:
            continue
        rel = line[3:].strip().strip('"')
        if " -> " in rel:
            rel = rel.split(" -> ")[-1]
        p = ROOT / rel
        if not p.is_file() or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        data = p.read_bytes()
        if b"\r\n" in data or b"\r" in data:
            p.write_bytes(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
            n += 1
            print("LF", rel)
    print("normalized", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
