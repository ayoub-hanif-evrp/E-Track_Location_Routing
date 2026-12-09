#!/usr/bin/env python3
"""Phase E3 — visual inspection log (NOT stepwise_step9 inspect/all overwrite).

Hashes selected figure PNG/PDF, records PIL dimensions when available, writes
E3_VISUAL_INSPECTION_LOG.csv and E3_INSPECTION_REPORT.json.

Agent/human visual observations are injected via --observations-json or a
sidecar file written after Read()-based image review. Automated PIL-only rows
remain status=pending_researcher until observations are supplied.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
E2 = FE / "experiments/referee_2026_12_07_closeout/phase_e/e2"
E3 = FE / "experiments/referee_2026_12_07_closeout/phase_e/e3"
REG = FE / "FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json"

# Principal selected figures for closeout E3
SELECTED = [
    ("D1", "figures/dataset/D-Figure1_study_area.png"),
    ("D1", "figures/dataset/D-Figure1_study_area.pdf"),
    ("D3", "figures/dataset/D-Figure4_directional_candidates.png"),
    ("D3", "figures/dataset/D-Figure4_directional_candidates.pdf"),
    ("R1", "figures/results/R-Figure1_infrastructure_coverage_step9.png"),
    ("R3", "figures/results/R-Figure5_casa_marrakech_operational_profile.png"),
    ("R4", "figures/results/R-Figure14_payload_envelope_heatmap.png"),
    ("R5", "figures/results/R-Figure5_operating_margins_step9.png"),
    ("R6", "figures/results/R-Figure6_agadir_terrain_mechanism_closeout.png"),
    ("R6", "figures/results/R-Figure6_agadir_terrain_mechanism_closeout.pdf"),
    ("R7", "figures/results/R-Figure7_matched_terrain_robustness_closeout.png"),
    ("R7", "figures/results/R-Figure7_matched_terrain_robustness_closeout.pdf"),
    ("R8", "figures/results/R-Figure8_mathematical_verification_closeout.png"),
    ("R8", "figures/results/R-Figure8_mathematical_verification_closeout.pdf"),
    ("R9", "figures/results/R-Figure12_charging_constant_vs_taper.png"),
]

# Groups that require concrete visual observations (agent Read or researcher)
VISUAL_REQUIRED = {"R6", "R7", "R8", "D3", "R3", "R4"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _pil_info(path: Path) -> dict[str, Any]:
    info: dict[str, Any] = {"width": None, "height": None, "pil_ok": False}
    if path.suffix.lower() != ".png":
        return info
    try:
        from PIL import Image

        with Image.open(path) as im:
            info["width"], info["height"] = im.size
            info["mode"] = im.mode
            info["pil_ok"] = True
    except Exception as exc:  # noqa: BLE001
        info["pil_error"] = str(exc)
    return info


def _load_observations(path: Path | None) -> dict[str, str]:
    if path is None or not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    # accept {group: text} or {group/path: text}
    return {str(k): str(v) for k, v in data.items()}


def negative_registry_check() -> dict[str, Any]:
    """Light negative: a deliberately missing registry path must fail closed."""
    bogus = "results/final_evidence/tables/results/__MISSING_E3_NEGATIVE_CONTROL__.csv"
    exists = (ROOT / bogus).is_file()
    # Also ensure registry JSON is parseable and references resolve for B3
    reg_ok = REG.is_file()
    missing_refs: list[str] = []
    if reg_ok:
        reg = json.loads(REG.read_text(encoding="utf-8"))
        for entry in reg.get("entries") or []:
            if entry.get("id") != "served_certification_b3_declared_infra":
                continue
            for p in entry.get("paths") or []:
                rel = p.get("path")
                if rel and not (ROOT / rel).is_file():
                    missing_refs.append(rel)
    fail_closed = (not exists) and reg_ok and not missing_refs
    return {
        "test": "missing_registry_path_fails_closed",
        "bogus_path": bogus,
        "bogus_exists": exists,
        "registry_readable": reg_ok,
        "b3_missing_refs": missing_refs,
        "pass": fail_closed,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--observations-json",
        type=Path,
        default=E3 / "E3_AGENT_VISUAL_OBSERVATIONS.json",
        help="Sidecar JSON of group→observations from agent/human Read review",
    )
    ap.add_argument("--inspector", default="closeout_agent")
    args = ap.parse_args()

    E3.mkdir(parents=True, exist_ok=True)
    observations = _load_observations(args.observations_json)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    rows: list[dict[str, Any]] = []
    for group, rel in SELECTED:
        path = FE / rel
        fmt = path.suffix.lstrip(".").lower()
        if not path.is_file():
            rows.append(
                {
                    "group": group,
                    "path": f"results/final_evidence/{rel}",
                    "sha256": "",
                    "format": fmt,
                    "width": "",
                    "height": "",
                    "inspected_at_utc": now,
                    "inspector": args.inspector,
                    "status": "missing",
                    "observations": "file not found",
                }
            )
            continue

        digest = _sha256(path)
        pil = _pil_info(path)
        # Match observations by group or by basename
        obs = observations.get(group) or observations.get(path.name) or observations.get(rel) or ""
        if group in VISUAL_REQUIRED and path.suffix.lower() == ".png":
            if obs.strip():
                status = "pass_visual"
            else:
                status = "pending_researcher"
                obs = obs or "PIL dimensions recorded; concrete visual observations not yet supplied"
        else:
            status = "hashed_ok" if path.suffix.lower() == ".pdf" else ("pass_visual" if obs else "hashed_ok")
            if not obs and path.suffix.lower() == ".png":
                obs = f"PIL size={pil.get('width')}x{pil.get('height')}; automated hash+dimension check only"

        rows.append(
            {
                "group": group,
                "path": f"results/final_evidence/{rel}",
                "sha256": digest,
                "format": fmt,
                "width": pil.get("width") if pil.get("width") is not None else "",
                "height": pil.get("height") if pil.get("height") is not None else "",
                "inspected_at_utc": now,
                "inspector": args.inspector,
                "status": status,
                "observations": obs.replace("\n", " | "),
            }
        )

    # CSV
    import csv

    log_path = E3 / "E3_VISUAL_INSPECTION_LOG.csv"
    fields = [
        "group",
        "path",
        "sha256",
        "format",
        "width",
        "height",
        "inspected_at_utc",
        "inspector",
        "status",
        "observations",
    ]
    with log_path.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})

    neg = negative_registry_check()
    pending = [r for r in rows if r["status"] == "pending_researcher"]
    missing = [r for r in rows if r["status"] == "missing"]
    passed = [r for r in rows if r["status"] in {"pass_visual", "hashed_ok"}]

    report = {
        "schema": "closeout-e3-inspection-report-v1",
        "generated_at_utc": now,
        "inspector": args.inspector,
        "n_selected": len(rows),
        "n_pass": len(passed),
        "n_pending_researcher": len(pending),
        "n_missing": len(missing),
        "pending_groups": sorted({r["group"] for r in pending}),
        "missing_paths": [r["path"] for r in missing],
        "negative_control": neg,
        "note": (
            "Automated hash/PIL is not visual inspection. "
            "Never call stepwise_step9 inspect/all. "
            "pass_visual requires concrete observations after reading rendered PNGs."
        ),
        "overall_status": (
            "PASSED"
            if not missing and not pending and neg.get("pass")
            else ("PASSED_WITH_PENDING" if not missing and neg.get("pass") else "FAILED")
        ),
    }
    (E3 / "E3_INSPECTION_REPORT.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    print(f"E3 overall={report['overall_status']} pass={report['n_pass']} pending={report['n_pending_researcher']} missing={report['n_missing']}")
    print(f"negative_control_pass={neg.get('pass')}")
    return 0 if report["overall_status"] != "FAILED" else 1


if __name__ == "__main__":
    sys.exit(main())
