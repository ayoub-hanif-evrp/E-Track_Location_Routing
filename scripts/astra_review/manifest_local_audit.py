#!/usr/bin/env python3
"""Classify local release-manifest mismatches without rewriting frozen evidence."""
from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAN = ROOT / "results/final_evidence/manifests/release_manifest_sha256.json"
OUT = ROOT / "artifacts/astra_review/final_v1/manifest_local_audit.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    man = json.loads(MAN.read_text(encoding="utf-8"))
    rows = []
    for art in man.get("artifacts") or []:
        rel = art["path"]
        path = ROOT / rel
        rec = {"path": rel, "status": "ok"}
        if not path.is_file():
            rec["status"] = "missing"
            rows.append(rec)
            continue
        raw = path.read_bytes()
        if sha256(raw) == art["sha256"] and len(raw) == art["bytes"]:
            continue
        rec["status"] = "mismatch"
        rec["actual_bytes"] = len(raw)
        rec["expected_bytes"] = art["bytes"]
        lf = raw.replace(b"\r\n", b"\n")
        rec["crlf_normalized_match"] = sha256(lf) == art["sha256"] and len(lf) == art["bytes"]
        try:
            blob = subprocess.check_output(["git", "show", f"HEAD:{rel}"], cwd=ROOT)
            rec["head_blob_match"] = sha256(blob) == art["sha256"]
        except subprocess.CalledProcessError:
            rec["head_blob_match"] = False
        rows.append(rec)
    summary = {
        "n_artifacts": len(man.get("artifacts") or []),
        "n_mismatch": len(rows),
        "by_status": dict(Counter(r["status"] for r in rows)),
        "n_crlf_explained": sum(1 for r in rows if r.get("crlf_normalized_match")),
        "n_head_blob_match": sum(1 for r in rows if r.get("head_blob_match")),
        "rows": rows,
        "note": "Working-tree CRLF on frozen text is a checkout issue. Do not rewrite frozen evidence or the historical manifest.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in summary if k != "rows"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
