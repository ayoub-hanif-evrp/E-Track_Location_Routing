#!/usr/bin/env python3
"""Restore the multiroute graph members from the pinned archive.

Order of operations (never extracts before the archive hash is verified):
  1. If every pinned member already exists in --dest with the pinned SHA-256,
     exit 0 without touching the network.
  2. Otherwise obtain the archive (--archive path or --url download).
  3. Verify the archive SHA-256 against the pin. Mismatch -> exit 3, nothing written.
  4. Verify the archive member list is exactly the pinned list; reject any other
     or unsafe (path-separator / traversal) names. Mismatch -> exit 4.
  5. Stage members in a temp directory and verify each member SHA-256. -> exit 4.
  6. Copy verified members into --dest.

Exit codes:
  0 members verified (already present or restored)
  1 --check-only and members missing or mismatched
  2 no archive source available (missing file / download failed)
  3 archive SHA-256 mismatch (no extraction)
  4 archive member list or member SHA-256 mismatch (nothing copied to --dest)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PIN = ROOT / "data" / "metadata" / "multiroute_graph_archive_pin.json"
DEFAULT_DEST = ROOT / "data" / "processed" / "multiroute"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_pin(pin_path: Path) -> dict:
    return json.loads(pin_path.read_text(encoding="utf-8"))


def check_members(pin: dict, dest: Path) -> list[str]:
    problems = []
    for m in pin["members"]:
        p = dest / m["name"]
        if not p.exists():
            problems.append(f"missing:{m['name']}")
        elif sha256_file(p) != m["sha256"]:
            problems.append(f"sha_mismatch:{m['name']}")
    return problems


def _safe_name(name: str, expected: set[str]) -> bool:
    return name in expected and "/" not in name and "\\" not in name and ".." not in name


def restore(
    pin_path: Path,
    dest: Path,
    archive: Path | None = None,
    url: str | None = None,
    check_only: bool = False,
    timeout_s: int = 900,
) -> int:
    pin = load_pin(pin_path)
    problems = check_members(pin, dest)
    if not problems:
        print(f"OK: {len(pin['members'])} pinned members verified in {dest}")
        return 0
    print("members not verified:", problems)
    if check_only:
        return 1
    tmp = Path(tempfile.mkdtemp(prefix="graph_restore_"))
    try:
        if archive is None and url is None:
            print("no archive source given (--archive or --url)")
            return 2
        if archive is None:
            archive = tmp / pin["archive_name"]
            try:
                with urllib.request.urlopen(url, timeout=timeout_s) as r, archive.open("wb") as f:
                    shutil.copyfileobj(r, f)
            except Exception as exc:  # noqa: BLE001
                print(f"download failed: {type(exc).__name__}: {exc}")
                return 2
        if not Path(archive).exists():
            print(f"archive not found: {archive}")
            return 2
        got = sha256_file(Path(archive))
        if got != pin["archive_sha256"]:
            print(f"ARCHIVE SHA-256 MISMATCH: got {got}, pinned {pin['archive_sha256']}; nothing extracted")
            return 3
        expected = {m["name"] for m in pin["members"]}
        with zipfile.ZipFile(archive) as zf:
            names = [i.filename for i in zf.infolist()]
            if set(names) != expected or len(names) != len(expected):
                print(f"archive member list mismatch: {sorted(names)} vs pinned {sorted(expected)}")
                return 4
            stage = tmp / "stage"
            stage.mkdir()
            for name in names:
                if not _safe_name(name, expected):
                    print(f"unsafe member name rejected: {name!r}")
                    return 4
                (stage / name).write_bytes(zf.read(name))
        for m in pin["members"]:
            if sha256_file(stage / m["name"]) != m["sha256"]:
                print(f"member SHA-256 mismatch after extraction: {m['name']}; nothing copied")
                return 4
        dest.mkdir(parents=True, exist_ok=True)
        for m in pin["members"]:
            shutil.copyfile(stage / m["name"], dest / m["name"])
        remaining = check_members(pin, dest)
        if remaining:
            print("post-copy verification failed:", remaining)
            return 4
        print(f"OK: restored and verified {len(pin['members'])} members into {dest}")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pin", type=Path, default=DEFAULT_PIN)
    ap.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    ap.add_argument("--archive", type=Path, default=None)
    ap.add_argument("--url", default=None)
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    return restore(args.pin, args.dest, archive=args.archive, url=args.url, check_only=args.check_only)


if __name__ == "__main__":
    sys.exit(main())
