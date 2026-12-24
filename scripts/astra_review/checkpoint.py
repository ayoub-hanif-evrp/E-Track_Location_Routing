"""Identity-matched atomic checkpoints. Filename alone never authorizes reuse."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

SCHEMA = "astra-ckpt-v2"
REUSE_LOG: list[dict[str, Any]] = []


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, default=str, separators=(",", ":"))


def digest(obj: Any) -> str:
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()


def make_identity(
    *,
    case_key: str,
    graph: str | None,
    inputs: dict[str, Any],
    settings: dict[str, Any],
    code_hashes: dict[str, str],
    solver_budget: dict[str, Any],
    schema: str = SCHEMA,
) -> dict[str, Any]:
    payload = {
        "case_key": case_key,
        "graph": graph,
        "inputs": inputs,
        "settings": settings,
        "code_hashes": code_hashes,
        "solver_budget": solver_budget,
        "schema": schema,
    }
    payload["identity_sha256"] = digest(payload)
    return payload


def load_matched(path: Path, expect: dict[str, Any]) -> dict[str, Any] | None:
    if not path.is_file():
        REUSE_LOG.append({"path": str(path), "decision": "miss"})
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        REUSE_LOG.append({"path": str(path), "decision": "reject_partial"})
        return None
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        REUSE_LOG.append({"path": str(path), "decision": "reject_schema"})
        return None
    got = (data.get("identity") or {}).get("identity_sha256")
    want = expect.get("identity_sha256")
    if not got or got != want:
        REUSE_LOG.append({"path": str(path), "decision": "reject_identity", "got": got, "want": want})
        return None
    REUSE_LOG.append({"path": str(path), "decision": "reuse"})
    return data


def save_atomic(path: Path, row: dict[str, Any], identity: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(row)
    payload["schema"] = SCHEMA
    payload["identity"] = identity
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    tmp.replace(path)
