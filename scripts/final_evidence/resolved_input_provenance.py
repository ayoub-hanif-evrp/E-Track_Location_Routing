#!/usr/bin/env python3
"""Canonical resolved-input provenance (Phase A3, closeout 2026-12-07).

Identity layers (kept separate):
  (i)   physical/preparation identity
  (ii)  evaluated infrastructure/optimization identity
  (iii) attempt/budget identity
  (iv)  result/trace digest

Loaders must return digests at the point of resolution. Profile labels alone are
never sufficient. Fail closed for missing real weather/DEM inputs; synthetic
modes are explicit and separately typed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

IDENTITY_SCHEMA_VERSION = "closeout-a3-v1"
ROOT = Path(__file__).resolve().parents[2]

GRAPH_MEMBER_NAMES = (
    "build_manifest.json",
    "road_edges.csv",
    "road_nodes.csv",
)
GRAPH_RELATED_TRACKED = (
    "decision_graph.json",
    "path_alternatives.csv",
    "od_anchors.json",
    "path_diversity_audit.csv",
    "hgv_audit.csv",
)


class ProvenanceError(ValueError):
    """Fail-closed identity / input resolution error."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def repo_rel(path: Path, root: Path = ROOT) -> str:
    p = Path(path)
    try:
        return p.resolve().relative_to(root.resolve()).as_posix()
    except Exception:
        return p.as_posix().replace("\\", "/")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"), default=str)


def digest_obj(obj: Any) -> str:
    return sha256_bytes(canonical_json(obj).encode("utf-8"))


def graph_member_provenance(
    *,
    member_dir: Path | None = None,
    root: Path = ROOT,
    require_present: bool = True,
) -> dict[str, Any]:
    """Exact graph member hashes (pinned scientific CSVs + tracked companions)."""
    base = Path(member_dir) if member_dir is not None else root / "data" / "processed" / "multiroute"
    members: dict[str, Any] = {}
    missing: list[str] = []
    for name in GRAPH_MEMBER_NAMES + GRAPH_RELATED_TRACKED:
        p = base / name
        if not p.is_file():
            missing.append(name)
            continue
        data = p.read_bytes()
        entry: dict[str, Any] = {
            "path": repo_rel(p, root),
            "bytes": len(data),
            "sha256": sha256_bytes(data),
        }
        if name.endswith(".csv"):
            entry["data_rows"] = max(len(data.splitlines()) - 1, 0)
        members[name] = entry
    if require_present and any(n not in members for n in GRAPH_MEMBER_NAMES):
        raise ProvenanceError(
            "INPUT_FAILED: required graph members missing: "
            + ", ".join(n for n in GRAPH_MEMBER_NAMES if n not in members)
        )
    return {
        "member_dir": repo_rel(base, root),
        "members": members,
        "missing": sorted(missing),
        "inventory_sha256": digest_obj({k: members[k]["sha256"] for k in sorted(members)}),
    }


def terrain_directory_provenance(
    elevation_dir: Path,
    *,
    profile_version: str,
    root: Path = ROOT,
    require_profiles: bool = True,
) -> dict[str, Any]:
    """Digest every arc_*.json profile under the resolved elevation directory."""
    d = Path(elevation_dir)
    if not d.is_dir():
        raise ProvenanceError(f"INPUT_FAILED: elevation directory missing: {d}")
    profiles: dict[str, Any] = {}
    for p in sorted(d.glob("arc_*.json"), key=lambda x: x.name):
        data = p.read_bytes()
        profiles[p.name] = {
            "path": repo_rel(p, root),
            "bytes": len(data),
            "sha256": sha256_bytes(data),
        }
    if require_profiles and not profiles:
        raise ProvenanceError(
            f"INPUT_FAILED: terrain_profile_version={profile_version!r} has no arc_*.json under {d}"
        )
    inventory = {k: v["sha256"] for k, v in profiles.items()}
    return {
        "profile_type": "dem_directory",
        "profile_version": str(profile_version),
        "elevation_dir": repo_rel(d, root),
        "n_profiles": len(profiles),
        "profiles": profiles,
        "content_digest_sha256": digest_obj(inventory),
        "interpolation_smoothing": None,
        "parent_profile": None,
        "fallback_reason": None,
    }


def synthetic_terrain_provenance(*, profile_version: str, reason: str) -> dict[str, Any]:
    """Explicit synthetic/flat terrain identity (no fake real-file hash)."""
    payload = {
        "profile_type": "synthetic_or_flat",
        "profile_version": str(profile_version),
        "reason": str(reason),
    }
    return {
        **payload,
        "elevation_dir": None,
        "n_profiles": 0,
        "profiles": {},
        "content_digest_sha256": digest_obj(payload),
        "interpolation_smoothing": None,
        "parent_profile": None,
        "fallback_reason": str(reason),
    }


def weather_fixture_provenance(
    paths: Sequence[Path],
    *,
    weather_id: str,
    weather_date: str | None,
    weather_points: Sequence[str],
    weather_assumed: bool,
    mode: str,
    root: Path = ROOT,
    require_real: bool = True,
) -> dict[str, Any]:
    """Resolved weather file digests and assignment metadata."""
    resolved: dict[str, Any] = {}
    for p in paths:
        pp = Path(p)
        if not pp.is_file():
            continue
        data = pp.read_bytes()
        resolved[repo_rel(pp, root)] = {
            "bytes": len(data),
            "sha256": sha256_bytes(data),
        }
    if require_real and not weather_assumed and not resolved:
        raise ProvenanceError(
            f"INPUT_FAILED: historical weather_id={weather_id!r} resolved zero fixture files "
            f"(date={weather_date!r}, points={list(weather_points)}, mode={mode!r})"
        )
    if weather_assumed:
        kind = "synthetic_assumed"
    elif resolved:
        kind = "historical_fixtures"
    else:
        kind = "unresolved"
    return {
        "kind": kind,
        "weather_id": str(weather_id),
        "weather_date": None if weather_date is None else str(weather_date),
        "weather_points_mode": str(mode),
        "weather_points_effective": sorted(str(x) for x in weather_points),
        "weather_assumed": bool(weather_assumed),
        "fixture_paths": sorted(resolved.keys()),
        "fixture_sha256": {k: v["sha256"] for k, v in sorted(resolved.items())},
        "content_digest_sha256": digest_obj(
            {k: v["sha256"] for k, v in sorted(resolved.items())}
            if resolved
            else {"kind": kind, "weather_id": weather_id, "assumed": weather_assumed}
        ),
        "sampling_assignment": "corridor_weather_points_nearest",
        "units": {"temperature": "C", "wind_speed": "m/s", "pressure": "hPa"},
    }


def build_physical_preparation_identity(
    *,
    graph: Mapping[str, Any],
    terrain: Mapping[str, Any],
    weather: Mapping[str, Any],
    vehicle_yaml_sha256: str | None,
    fridge_yaml_sha256: str | None,
    effective_vehicle_digest: str | None,
    effective_fridge_digest: str | None,
    speed_policy_digest: str | None,
    energy: Mapping[str, Any],
    hos: Mapping[str, Any],
    grids: Mapping[str, Any],
    route_mask_hash: str | None,
    od_id: str,
    treatment_labels: Mapping[str, Any],
    code_identity: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Layer (i): physical/preparation identity."""
    if terrain.get("content_digest_sha256") in (None, ""):
        raise ProvenanceError("INPUT_FAILED: terrain content_digest_sha256 is mandatory")
    if weather.get("kind") == "historical_fixtures" and not weather.get("fixture_sha256"):
        raise ProvenanceError("INPUT_FAILED: historical weather must have nonempty fixture digests")
    body = {
        "identity_schema_version": IDENTITY_SCHEMA_VERSION,
        "layer": "physical_preparation",
        "od_id": str(od_id),
        "graph": dict(graph),
        "terrain": dict(terrain),
        "weather": dict(weather),
        "vehicle_yaml_sha256": vehicle_yaml_sha256,
        "fridge_yaml_sha256": fridge_yaml_sha256,
        "effective_vehicle_digest": effective_vehicle_digest,
        "effective_fridge_digest": effective_fridge_digest,
        "speed_policy_digest": speed_policy_digest,
        "energy": dict(energy),
        "hos": dict(hos),
        "grids": dict(grids),
        "route_mask_hash": route_mask_hash,
        "treatment_labels": dict(treatment_labels),
        "code_identity": dict(code_identity or {}),
    }
    body["identity_sha256"] = digest_obj(body)
    return body


def build_infrastructure_identity(
    *,
    declared_station_ids: Iterable[str],
    effective_station_powers_kw: Mapping[str, float],
    hos_rest_nodes: Iterable[str],
    installation_label: str | None = None,
) -> dict[str, Any]:
    """Layer (ii): evaluated infrastructure / optimization identity."""
    body = {
        "identity_schema_version": IDENTITY_SCHEMA_VERSION,
        "layer": "infrastructure_optimization",
        "installation_label": installation_label,
        "declared_station_ids": sorted(str(x) for x in declared_station_ids),
        "effective_station_powers_kw": {
            str(k): float(v) for k, v in sorted(effective_station_powers_kw.items())
        },
        "hos_rest_nodes": sorted(str(x) for x in hos_rest_nodes),
    }
    body["identity_sha256"] = digest_obj(body)
    return body


def build_attempt_identity(
    *,
    solver_name: str,
    time_limit_s: float | None,
    expansion_budget: int | None,
    seed: int | None,
    dominance_mode: str,
) -> dict[str, Any]:
    """Layer (iii): attempt / budget identity."""
    body = {
        "identity_schema_version": IDENTITY_SCHEMA_VERSION,
        "layer": "attempt_budget",
        "solver_name": str(solver_name),
        "time_limit_s": None if time_limit_s is None else float(time_limit_s),
        "expansion_budget": None if expansion_budget is None else int(expansion_budget),
        "seed": None if seed is None else int(seed),
        "dominance_mode": str(dominance_mode),
    }
    body["identity_sha256"] = digest_obj(body)
    return body


def build_full_run_identity(
    *,
    physical: Mapping[str, Any],
    infrastructure: Mapping[str, Any],
    attempt: Mapping[str, Any] | None = None,
    result_trace_digest: str | None = None,
) -> dict[str, Any]:
    """Combine layers (i)–(iv) into one canonical run identity."""
    body = {
        "identity_schema_version": IDENTITY_SCHEMA_VERSION,
        "physical_preparation": dict(physical),
        "infrastructure_optimization": dict(infrastructure),
        "attempt_budget": None if attempt is None else dict(attempt),
        "result_trace_digest": result_trace_digest,
    }
    body["run_identity_sha256"] = digest_obj(body)
    return body
