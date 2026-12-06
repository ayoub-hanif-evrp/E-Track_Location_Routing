#!/usr/bin/env python3
"""Generate the release manifest from the COMMITTED bytes at HEAD.

Generation is separate from verification (verify_release_manifest.py is read-only).
Run this only after the evidence commit exists and the tracked tree is clean:

    python scripts/final_evidence/generate_release_manifest.py
    git add results/final_evidence/manifests/release_manifest_sha256.json
    git commit -m "release manifest for <commit>"

Hashing uses `git cat-file --batch` on the blob at HEAD, so the digests equal what a fresh
clone with `.gitattributes` (eol=lf) produces, independent of the local CRLF/LF state.

Excluded from the inventory (documented in the manifest itself):
  * the manifest (self-reference);
  * mutable verification reports (clean_checkout_verification.*, step10 run logs);
  * process trackers and the Step-10 checkpoint, which are updated after the release commit
    and therefore cannot be part of the bytes that the release manifest pins.
"""
from __future__ import annotations

import fnmatch
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAN_REL = "results/final_evidence/manifests/release_manifest_sha256.json"
STEPWISE = "results/final_evidence/experiments/referee_2026_12_03_stepwise"
EXCLUDE_PATTERNS = [
    MAN_REL,
    "results/final_evidence/validation/clean_checkout_verification.*",
    "results/final_evidence/manifests/clean_checkout_verification.*",
    f"{STEPWISE}/STEP_CHECKLIST.csv",
    f"{STEPWISE}/REVIEW_REQUIREMENTS_MATRIX.csv",
    f"{STEPWISE}/EXPERIMENT_INVENTORY.csv",
    f"{STEPWISE}/checkpoints/step10_checkpoint.md",
    f"{STEPWISE}/step10/*",
]


def _git(*args: str, input_bytes: bytes | None = None) -> bytes:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], check=True, capture_output=True, input=input_bytes
    ).stdout


def _excluded(rel: str) -> bool:
    return any(fnmatch.fnmatch(rel, pat) for pat in EXCLUDE_PATTERNS)


def main() -> int:
    # The manifest file itself is the output and may be modified; everything else must be committed.
    dirty = (
        _git("status", "--porcelain", "--untracked-files=no", "--", ".", f":(exclude){MAN_REL}")
        .decode()
        .strip()
    )
    if dirty:
        print("REFUSE: tracked files have uncommitted changes; commit first.")
        print(dirty)
        return 2

    commit = _git("rev-parse", "HEAD").decode().strip()
    listing = _git("ls-tree", "-r", "-z", "--full-tree", "HEAD")
    entries: list[tuple[str, str]] = []  # (sha, path) for blobs only
    for rec in listing.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, otype, sha = meta.split(b" ")
        if otype != b"blob":
            continue
        rel = path.decode("utf-8")
        if _excluded(rel):
            continue
        entries.append((sha.decode(), rel))

    # Read all blob contents in one batch (exact committed bytes).
    req = "".join(f"{sha}\n" for sha, _ in entries).encode()
    out = _git("cat-file", "--batch", input_bytes=req)
    pos = 0
    artifacts = []
    import hashlib

    for _sha, rel in entries:
        eol = out.index(b"\n", pos)
        header = out[pos:eol].split()
        size = int(header[2])
        content = out[eol + 1 : eol + 1 + size]
        pos = eol + 1 + size + 1  # trailing LF after each object
        artifacts.append(
            {
                "path": rel,
                "bytes": size,
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
    artifacts.sort(key=lambda a: a["path"])

    manifest = {
        "manifest_version": "2026-12-06-step10",
        "generated_from_commit": commit,
        "generator": "scripts/final_evidence/generate_release_manifest.py",
        "verifier": "scripts/final_evidence/verify_release_manifest.py (read-only)",
        "hash_source": "committed blobs at generated_from_commit (git cat-file)",
        "manifest_excludes_self": True,
        "exclusion_patterns": EXCLUDE_PATTERNS,
        "exclusion_rationale": (
            "mutable verification reports, process trackers and the Step-10 checkpoint are updated "
            "after the release commit and cannot be pinned by it"
        ),
        "n_artifacts": len(artifacts),
        "artifacts": artifacts,
    }
    dest = ROOT / MAN_REL
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"WROTE {MAN_REL} n={len(artifacts)} generated_from_commit={commit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
