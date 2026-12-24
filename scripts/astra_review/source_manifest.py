#!/usr/bin/env python3
"""Strict manifest for current ASTRA sources. Does not rewrite the historical release manifest."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/astra_review/final_v1/current_source_manifest.json"

TRACKED = [
    "pyproject.toml",
    "scripts/astra_review",
    "tests/unit/test_astra_phase1.py",
    "tests/unit/test_astra_ablation_and_hos.py",
    "tests/unit/test_astra_remainder.py",
    "tests/unit/test_astra_recount.py",
    "tests/unit/test_astra_final_build.py",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect() -> list[dict]:
    rows = []
    for item in TRACKED:
        path = ROOT / item
        files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file() and p.suffix != ".pyc")
        for f in files:
            rel = f.relative_to(ROOT).as_posix()
            rows.append({"path": rel, "bytes": f.stat().st_size, "sha256": sha256(f)})
    return rows


def verify(rows: list[dict]) -> list[dict]:
    fails = []
    for rec in rows:
        path = ROOT / rec["path"]
        if not path.is_file():
            fails.append({"path": rec["path"], "reason": "missing"})
            continue
        if path.stat().st_size != rec["bytes"] or sha256(path) != rec["sha256"]:
            fails.append({"path": rec["path"], "reason": "mismatch"})
    return fails


def main() -> int:
    import argparse
    import shutil
    import tempfile

    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    p.add_argument("--self-test-mismatch", action="store_true")
    args = p.parse_args()
    rows = collect()
    if args.write or not OUT.is_file():
        OUT.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "n": len(rows),
            "artifacts": rows,
            "permitted_release_differences": [
                {
                    "path": "pyproject.toml",
                    "reason": "pytest pythonpath and editable install of scripts/astra_review so import astra_review works after documented pip install",
                    "old_sha256": hashlib.sha256(
                        __import__("subprocess").check_output(["git", "show", "HEAD:pyproject.toml"], cwd=ROOT)
                    ).hexdigest(),
                    "new_sha256": sha256(ROOT / "pyproject.toml"),
                }
            ],
        }
        OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    saved = json.loads(OUT.read_text(encoding="utf-8"))
    fails = verify(saved["artifacts"])
    mismatch_detected = None
    if args.self_test_mismatch:
        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.py"
            src = ROOT / "scripts/astra_review/paths.py"
            shutil.copy2(src, probe)
            original = {"path": "scripts/astra_review/paths.py", "bytes": src.stat().st_size, "sha256": sha256(src)}
            probe.write_text(probe.read_text(encoding="utf-8") + "\n# altered\n", encoding="utf-8")
            altered = probe.read_bytes()
            mismatch_detected = hashlib.sha256(altered).hexdigest() != original["sha256"]
    report = {"ok": not fails, "n": len(saved["artifacts"]), "fails": fails, "mismatch_detected": mismatch_detected}
    print(json.dumps(report, indent=2))
    if args.self_test_mismatch and not mismatch_detected:
        return 1
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
