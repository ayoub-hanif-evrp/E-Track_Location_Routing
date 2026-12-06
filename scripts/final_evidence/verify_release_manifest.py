#!/usr/bin/env python3
"""Read-only verification of results/final_evidence/manifests/release_manifest_sha256.json.

For every listed artifact: the working-tree file must exist, its byte count must equal
the listed count, and its SHA-256 must equal the listed digest. Any missing file, size or
hash mismatch, or self-inclusion of the manifest is a failure.

Read-only contract:
  * never regenerates or edits the manifest;
  * writes nothing to the repository by default;
  * writes a JSON report only when --report-json PATH is given explicitly (PATH outside
    the hashed evidence package is recommended, e.g. a temporary directory).

Optional --git compares each listed digest against the committed blob (git cat-file)
at HEAD, so a working-tree that differs from the commit (e.g. CRLF) is detected too.

Exit codes: 0 verified; 1 any failure; 2 manifest missing or unreadable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAN_REL = "results/final_evidence/manifests/release_manifest_sha256.json"
MAN = ROOT / MAN_REL


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_blobs(rels: list[str]) -> dict[str, bytes | None]:
    """Committed blob bytes at HEAD for each path, read in one `git cat-file --batch` call."""
    req = "".join(f"HEAD:{r}\n" for r in rels).encode("utf-8")
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "cat-file", "--batch"],
            check=True,
            capture_output=True,
            input=req,
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {r: None for r in rels}
    result: dict[str, bytes | None] = {}
    pos = 0
    for rel in rels:
        eol = out.index(b"\n", pos)
        header = out[pos:eol].split()
        if len(header) < 3 or header[1] != b"blob":
            result[rel] = None
            pos = eol + 1
            continue
        size = int(header[2])
        result[rel] = out[eol + 1 : eol + 1 + size]
        pos = eol + 1 + size + 1
    return result


def verify(man: dict, use_git: bool) -> dict:
    arts = man.get("artifacts") or []
    fails: list[dict] = []
    if any(a.get("path") == MAN_REL for a in arts):
        fails.append({"path": MAN_REL, "reason": "manifest_included_in_self"})
    seen: set[str] = set()
    blobs = _git_blobs([a.get("path", "") for a in arts]) if use_git else {}
    for a in arts:
        rel = a.get("path")
        if rel in seen:
            fails.append({"path": rel, "reason": "duplicate_entry"})
        seen.add(rel)
        p = ROOT / rel
        if not p.is_file():
            fails.append({"path": rel, "reason": "missing"})
            continue
        size = p.stat().st_size
        if a.get("bytes") is not None and size != a.get("bytes"):
            fails.append({"path": rel, "reason": "byte_count_mismatch", "expected": a.get("bytes"), "actual": size})
        actual = _sha256_file(p)
        if actual != a.get("sha256"):
            fails.append(
                {"path": rel, "reason": "hash_mismatch", "expected": a.get("sha256"), "actual": actual}
            )
        if use_git:
            blob = blobs.get(rel)
            if blob is None:
                fails.append({"path": rel, "reason": "not_in_HEAD_tree"})
            elif _sha256_bytes(blob) != a.get("sha256") or len(blob) != a.get("bytes"):
                fails.append({"path": rel, "reason": "committed_blob_differs_from_manifest"})
    return {
        "manifest": MAN_REL,
        "manifest_sha256": _sha256_file(MAN),
        "n_artifacts": len(arts),
        "n_failures": len(fails),
        "passed": len(fails) == 0,
        "git_blob_comparison": use_git,
        "failures": fails[:200],
        "read_only": True,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--git", action="store_true", help="also compare against committed blobs at HEAD")
    ap.add_argument("--report-json", type=Path, default=None, help="optional path to write a JSON report")
    args = ap.parse_args(argv)

    if not MAN.is_file():
        print("FAIL: manifest missing", MAN_REL)
        return 2
    try:
        man = json.loads(MAN.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("FAIL: manifest unreadable", exc)
        return 2

    report = verify(man, use_git=args.git)
    if args.report_json is not None:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")

    if not report["passed"]:
        print(f"MANIFEST_VERIFY_FAIL n={report['n_artifacts']} failures={report['n_failures']}")
        for f in report["failures"][:10]:
            print(" ", f)
        return 1
    print(f"VERIFIED ok n={report['n_artifacts']} git_blob_comparison={report['git_blob_comparison']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
