#!/usr/bin/env python3
"""Pack the multiroute graph members into the pinned CI archive.

Members (exact file names that exist in data/processed/multiroute/):
  road_nodes.csv, road_edges.csv, build_manifest.json

The two CSVs are git-ignored (too large for git), so a clean checkout has no
graph. The archive is the only source CI uses. Its SHA-256 and every member
SHA-256 are written to data/metadata/multiroute_graph_archive_pin.json
(with --write-pin) and checked by scripts/final_evidence/restore_multiroute_graph.py
BEFORE any extraction.

Zip metadata is fixed (1980-01-01, sorted names) so repacking the same member
bytes gives the same archive on one zlib build. The pin fixes the published
bytes; it does not require bit-identical rebuilds across zlib versions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE = ROOT / "data" / "processed" / "multiroute"
DEFAULT_OUT = ROOT / "artifacts" / "multiroute_graph.zip"
DEFAULT_PIN = ROOT / "data" / "metadata" / "multiroute_graph_archive_pin.json"
MEMBERS = ("build_manifest.json", "road_edges.csv", "road_nodes.csv")  # sorted
ARTIFACT_ID = "multiroute-graph-v1"
RELEASE_URL = (
    "https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/"
    "download/multiroute-graph-v1/multiroute_graph.zip"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def member_bytes(base: Path, name: str) -> bytes:
    """Bytes packed for one member.

    A member tracked at HEAD is packed from its committed blob. Git stores these files as LF
    (.gitattributes eol=lf); a Windows working copy may hold CRLF. Packing the working copy
    would make a clean restore modify a tracked file. Untracked members (the git-ignored graph
    CSVs) are packed from the working tree, and their digests are pinned.
    """
    try:
        rel = (base / name).resolve().relative_to(ROOT).as_posix()
    except ValueError:  # base outside this repository (e.g. a test fixture directory)
        return (base / name).read_bytes()
    probe = subprocess.run(
        ["git", "-C", str(ROOT), "cat-file", "-e", f"HEAD:{rel}"], capture_output=True
    )
    if probe.returncode == 0:
        return subprocess.run(
            ["git", "-C", str(ROOT), "cat-file", "blob", f"HEAD:{rel}"], check=True, capture_output=True
        ).stdout
    return (base / name).read_bytes()


def count_data_rows(name: str, data: bytes) -> int | None:
    if not name.endswith(".csv"):
        return None
    return max(len(data.splitlines()) - 1, 0)


def pack(base: Path, out: Path) -> dict:
    missing = [m for m in MEMBERS if not (base / m).exists()]
    if missing:
        raise SystemExit(f"Missing graph members in {base}: {missing}")
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {name: member_bytes(base, name) for name in MEMBERS}
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for name in MEMBERS:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, payload[name], compresslevel=9)
    members = []
    for name in MEMBERS:
        data = payload[name]
        members.append(
            {
                "name": name,
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
                "data_rows": count_data_rows(name, data),
            }
        )
    return {
        "artifact_id": ARTIFACT_ID,
        "archive_name": out.name,
        "archive_sha256": sha256_file(out),
        "archive_bytes": out.stat().st_size,
        "members": members,
        "member_dir": "data/processed/multiroute",
        "release_asset_url": RELEASE_URL,
        "licence": (
            "Derived from OpenStreetMap (c) OpenStreetMap contributors, ODbL 1.0 "
            "(https://www.openstreetmap.org/copyright). Derived graph inherits ODbL obligations."
        ),
        "osm_source": {
            "snapshot": "morocco-261106",
            "raw_pbf_present_in_workspace": False,
            "source_build_manifest": "data/processed/multiroute/build_manifest.json",
        },
        "restore_command": (
            "python scripts/final_evidence/restore_multiroute_graph.py "
            "--pin data/metadata/multiroute_graph_archive_pin.json --url <release-asset-url>"
        ),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--write-pin", action="store_true", help="write the tracked pin JSON")
    ap.add_argument("--pin", type=Path, default=DEFAULT_PIN)
    args = ap.parse_args()
    meta = pack(args.base, args.out)
    meta_path = args.out.with_suffix(".json")
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    if args.write_pin:
        args.pin.parent.mkdir(parents=True, exist_ok=True)
        args.pin.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("pin written:", args.pin)
    print(json.dumps({k: meta[k] for k in ("archive_sha256", "archive_bytes")}, indent=2))


if __name__ == "__main__":
    main()
