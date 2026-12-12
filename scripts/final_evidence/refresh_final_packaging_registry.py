#!/usr/bin/env python3
"""Refresh FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json for residual packaging freeze.

Recomputes path hashes/bytes from the working tree (commit afterward), upserts
residual B2/B3/C4/R4/payload-envelope evidence, updates release_status, and
optionally validates against the release manifest artifact list.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
REG = FE / "FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json"
MAN = FE / "manifests/release_manifest_sha256.json"
CLOSEOUT = FE / "experiments/referee_2026_12_07_closeout"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _path_meta(rel: str) -> dict[str, Any]:
    p = ROOT / rel
    if p.is_file():
        return {"path": rel, "bytes": p.stat().st_size, "sha256_or_tree": _sha256(p)}
    if p.is_dir():
        return {"path": rel, "bytes": 0, "sha256_or_tree": f"dir:{rel}"}
    return {"path": rel, "bytes": 0, "sha256_or_tree": None, "missing": True}


def upsert(entries: list[dict], entry: dict) -> None:
    by = {e["id"]: i for i, e in enumerate(entries)}
    if entry["id"] in by:
        entries[by[entry["id"]]].update(entry)
    else:
        entries.append(entry)


def refresh_all_hashes(reg: dict) -> int:
    n = 0
    for e in reg.get("entries") or []:
        new_paths = []
        for p in e.get("paths") or []:
            rel = p.get("path")
            if not rel:
                continue
            meta = _path_meta(rel)
            new_paths.append(meta)
            n += 1
        e["paths"] = new_paths
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate-manifest", action="store_true")
    args = ap.parse_args()

    reg = json.loads(REG.read_text(encoding="utf-8"))
    old = reg.get("registry_version")
    reg["registry_version"] = "2026-12-12+residual_packaging"
    reg["supersedes"] = old
    reg["release_status"] = (
        "frozen_residual_packaging: residual R1–R8 complete; B2 38/38 AGREE; "
        "B3 97/97 with independent HOS clocks; C4 fully_matched=16 missing=4 "
        "intersection=3; R4 39/39 preserve_qualified_incomplete_identity; "
        "authoritative payload envelope R-T28c; CI green on packaging tip after remanifest"
    )
    if "claim_disposition_vocabulary_f4" not in reg:
        reg["claim_disposition_vocabulary_f4"] = [
            "SUPPORTED_WITHIN_RESTRICTED_MODEL",
            "VERIFIED_PHYSICAL_WITNESS",
            "CURRENT_FINITE_MODEL_OPTIMUM",
            "CONDITIONAL_SENSITIVITY",
            "WITHDRAWN",
            "UNRESOLVED",
        ]

    entries: list[dict] = reg.get("entries") or []

    # Ensure Step8 served cert is historical.
    for e in entries:
        if e.get("id") == "served_certification_step8":
            e["status"] = "historical"
            e["role"] = "historical_station_auth"
            e["replaced_by"] = "served_certification_b3_declared_infra"

    upsert(
        entries,
        {
            "id": "served_certification_b3_declared_infra",
            "role": "primary",
            "status": "active",
            "paths": [
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"),
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_b/certification/B3_CERTIFICATION_SUMMARY.json"),
            ],
            "protocol": "declared-infra authorization + continuous/discrete replay + independent HOS clocks",
            "source_attempt_ids": ["CLOSEOUT-B3", "RESIDUAL-R3"],
            "replaces": "served_certification_step8",
            "replaced_by": None,
            "claim_scope": "97 served keys; hos_audit_ok_current 97/97; optimality_proven_current=0",
            "reason": "Authoritative witness certification; HOS clocks persisted independently of ReplayReport.",
        },
    )
    upsert(
        entries,
        {
            "id": "closeout_b2_nonlinear_oracle",
            "role": "verification",
            "status": "active",
            "paths": [
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_b/oracle/B2_BENCHMARK_SUMMARY.json"),
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_b/oracle/B2_BENCHMARK_RECORDS.csv"),
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_b/b2_fixtures/B2_FIXTURE_INVENTORY.json"),
            ],
            "protocol": "independent nonlinear oracle vs reference/MRLS; AGREE requires status+objective+arrival+replay",
            "source_attempt_ids": ["CLOSEOUT-B2", "RESIDUAL-R1", "RESIDUAL-R2"],
            "replaces": None,
            "replaced_by": None,
            "claim_scope": "38/38 AGREE; T13 binding taper vs T13b; T11 WAIT replay fixed; LIMIT≠AGREE",
            "reason": "Residual packaging verification benchmark.",
        },
    )
    upsert(
        entries,
        {
            "id": "closeout_c4_matched_terrain",
            "role": "closeout",
            "status": "active",
            "paths": [
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_c/c4/C4_MATCHED_BOUNDS_SUMMARY.json"),
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_c/c4/C4_STORED_MA30_MA90_MATCHED.csv"),
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/phase_c/c4/C4_MA30_VS_MA90_MATCHED.csv"),
            ],
            "protocol": "fail-closed effective-infrastructure match across stored/MA30/MA90",
            "source_attempt_ids": ["CLOSEOUT-C4", "RESIDUAL-R5"],
            "replaces": "matched_terrain_reopt_step6",
            "replaced_by": None,
            "claim_scope": "fully_matched=16; stored_missing=4; robust intersection=3",
            "reason": "Unresolved matches remain unresolved (no fallback).",
        },
    )
    upsert(
        entries,
        {
            "id": "residual_r4_infeas_identity",
            "role": "certificate_identity",
            "status": "conditional",
            "paths": [
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/residual_corrections/r4/R4_INFEAS_IDENTITY_SUMMARY.json"),
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/residual_corrections/r4/R4_INFEAS_IDENTITY_AUDIT.csv"),
                _path_meta(f"{CLOSEOUT.relative_to(ROOT).as_posix()}/residual_corrections/r4/R4_GRAPH_PIN_CHECK.json"),
            ],
            "protocol": "content-identity audit vs panel scalars + digests + graph pin; no blanket reopt",
            "source_attempt_ids": ["RESIDUAL-R4"],
            "replaces": None,
            "replaced_by": None,
            "claim_scope": "39 historical restricted_discrete_infeasible certificates",
            "reason": (
                "39/39 scalar/protocol compatible but identity incomplete (missing terrain_hash and "
                "weather_fixture digests). Preserved as preserve_qualified_incomplete_identity — "
                "not full resolved-current-identity verification."
            ),
        },
    )
    upsert(
        entries,
        {
            "id": "authoritative_payload_envelope_r28c",
            "role": "ladders",
            "status": "active",
            "paths": [
                _path_meta("results/final_evidence/tables/results/R-T28c_authoritative_payload_envelope.csv"),
                _path_meta("results/final_evidence/figures/results/source_data/R-Fig14_authoritative_payload_envelope.csv"),
                _path_meta(
                    f"{CLOSEOUT.relative_to(ROOT).as_posix()}/residual_corrections/payload_soc/P1_PAYLOAD_ENVELOPE_MERGE_SUMMARY.json"
                ),
                _path_meta("results/final_evidence/figures/results/R-Figure14_payload_envelope_heatmap.png"),
            ],
            "protocol": "R-T28 base + STEP8_MERGED_LIMIT_PAYLOAD_SOC OPTIMAL successors; exact key identity",
            "source_attempt_ids": ["PACKAGING-P1"],
            "replaces": "tables/results/R-T28_payload_envelope.csv (historical LIMIT cells)",
            "replaced_by": None,
            "claim_scope": "64 envelope cells; 2 LIMIT→OPTIMAL replacements (eActros 10t 80% casa_agadir/casa_tangier); 1 unresolved LIMIT preserved",
            "reason": "Authoritative heatmap source; historical R-T28 retained.",
        },
    )

    reg["entries"] = entries
    n = refresh_all_hashes(reg)
    missing = [
        p["path"]
        for e in entries
        for p in e.get("paths") or []
        if p.get("missing")
    ]
    REG.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"wrote": str(REG.relative_to(ROOT).as_posix()), "n_path_metas": n, "missing": missing[:20]}, indent=2))

    if args.validate_manifest:
        if not MAN.is_file():
            print("REFUSE: missing release manifest", file=sys.stderr)
            return 2
        man = json.loads(MAN.read_text(encoding="utf-8"))
        arts = {a["path"]: a for a in (man.get("artifacts") or [])}
        fails = []
        for e in entries:
            for p in e.get("paths") or []:
                rel = p.get("path")
                if not rel or p.get("sha256_or_tree", "").startswith("dir:"):
                    continue
                if rel not in arts:
                    # registry may include paths outside manifest inventory
                    continue
                a = arts[rel]
                if a.get("sha256") != p.get("sha256_or_tree") or a.get("bytes") != p.get("bytes"):
                    fails.append(
                        {
                            "path": rel,
                            "registry_sha": p.get("sha256_or_tree"),
                            "manifest_sha": a.get("sha256"),
                            "registry_bytes": p.get("bytes"),
                            "manifest_bytes": a.get("bytes"),
                        }
                    )
        print(json.dumps({"manifest_crosscheck_failures": len(fails), "sample": fails[:10]}, indent=2))
        return 1 if fails else 0
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
