#!/usr/bin/env python3
"""Read-only inventory of frozen evidence and working-tree hashes."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import ART, FE, ROOT


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    out = ART / "base"
    out.mkdir(parents=True, exist_ok=True)
    figs = sorted((FE / "publication/figures").glob("*.png"))
    inv = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
        "n_publication_png": len(figs),
        "publication_png": [{"name": p.name, "bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in figs],
    }
    (out / "publication_inventory.json").write_text(json.dumps(inv, indent=2), encoding="utf-8")
    status = subprocess.check_output(["git", "status", "--short", "--branch"], cwd=ROOT, text=True)
    (out / "git_status_pre.txt").write_text(status, encoding="utf-8")
    print(f"publication PNGs: {len(figs)}")
    print(status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
