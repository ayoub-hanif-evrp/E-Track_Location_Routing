"""Pinned graph archive: restore verifies archive SHA-256 before extraction.

Uses small temporary fixtures only (no network, no full graph).
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


pack_mod = _load("pack_mg", "scripts/pack_multiroute_graph_artifact.py")
restore_mod = _load("restore_mg", "scripts/final_evidence/restore_multiroute_graph.py")


def _fixture(tmp_path: Path):
    base = tmp_path / "base"
    base.mkdir()
    (base / "road_nodes.csv").write_text("osm_node_id,lon,lat\n1,-7.0,33.0\n2,-7.1,33.1\n", encoding="utf-8", newline="\n")
    (base / "road_edges.csv").write_text("u,v,length_m\n1,2,1000.0\n", encoding="utf-8", newline="\n")
    (base / "build_manifest.json").write_text('{"task": "fixture"}\n', encoding="utf-8", newline="\n")
    out = tmp_path / "artifact" / "multiroute_graph.zip"
    meta = pack_mod.pack(base, out)
    pin_path = tmp_path / "pin.json"
    pin_path.write_text(json.dumps(meta), encoding="utf-8")
    return base, out, pin_path, meta


def test_pack_members_are_exact_names_and_rowcounts(tmp_path):
    _, out, _, meta = _fixture(tmp_path)
    assert [m["name"] for m in meta["members"]] == list(pack_mod.MEMBERS)
    rows = {m["name"]: m["data_rows"] for m in meta["members"]}
    assert rows["road_nodes.csv"] == 2
    assert rows["road_edges.csv"] == 1
    with zipfile.ZipFile(out) as zf:
        assert sorted(zf.namelist()) == sorted(pack_mod.MEMBERS)


def test_restore_pristine_archive_into_empty_dest(tmp_path):
    _, out, pin_path, _ = _fixture(tmp_path)
    dest = tmp_path / "dest"
    rc = restore_mod.restore(pin_path, dest, archive=out)
    assert rc == 0
    assert restore_mod.check_members(json.loads(pin_path.read_text()), dest) == []


def test_check_only_reports_missing_members(tmp_path):
    _, _, pin_path, _ = _fixture(tmp_path)
    assert restore_mod.restore(pin_path, tmp_path / "empty", check_only=True) == 1


def test_no_source_returns_2(tmp_path):
    _, _, pin_path, _ = _fixture(tmp_path)
    assert restore_mod.restore(pin_path, tmp_path / "dest") == 2


def test_tampered_archive_rejected_before_extraction(tmp_path):
    _, out, pin_path, _ = _fixture(tmp_path)
    bad = tmp_path / "tampered.zip"
    data = bytearray(out.read_bytes())
    data[len(data) // 2] ^= 0xFF
    bad.write_bytes(bytes(data))
    dest = tmp_path / "dest"
    assert restore_mod.restore(pin_path, dest, archive=bad) == 3
    assert not dest.exists()


def test_member_hash_mismatch_nothing_copied(tmp_path):
    _, out, pin_path, meta = _fixture(tmp_path)
    wrong = copy.deepcopy(meta)
    wrong["members"][1]["sha256"] = "0" * 64  # archive still valid, member pin wrong
    pin_path.write_text(json.dumps(wrong), encoding="utf-8")
    dest = tmp_path / "dest"
    assert restore_mod.restore(pin_path, dest, archive=out) == 4
    assert not any((dest / m["name"]).exists() for m in wrong["members"])


def test_unexpected_member_rejected(tmp_path):
    _, out, pin_path, _ = _fixture(tmp_path)
    extra_zip = tmp_path / "extra.zip"
    with zipfile.ZipFile(out) as src, zipfile.ZipFile(extra_zip, "w") as dst:
        for name in src.namelist():
            dst.writestr(name, src.read(name))
        dst.writestr("evil.csv", "x\n")
    meta = json.loads(pin_path.read_text())
    meta["archive_sha256"] = restore_mod.sha256_file(extra_zip)
    pin_path.write_text(json.dumps(meta), encoding="utf-8")
    dest = tmp_path / "dest"
    assert restore_mod.restore(pin_path, dest, archive=extra_zip) == 4
    assert not dest.exists()


def test_path_traversal_name_rejected(tmp_path):
    assert restore_mod._safe_name("../road_nodes.csv", {"road_nodes.csv"}) is False
    assert restore_mod._safe_name("sub/road_nodes.csv", {"road_nodes.csv"}) is False
    assert restore_mod._safe_name("road_nodes.csv", {"road_nodes.csv"}) is True
