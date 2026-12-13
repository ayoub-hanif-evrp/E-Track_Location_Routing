#!/usr/bin/env python3
"""PV G3 — speed-policy crosswalk and critical-segment diagnostics (no new DEM acquisition).

Audits code/config vs C3–C5 records. Does not change production speed defaults.
Pavement grade remains UNRESOLVED unless independent bytes are present.
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13" / "g3_terrain_speed"
CLOSE = FE / "experiments/referee_2026_12_07_closeout"


def _git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def _load_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def audit_speed_patch_source() -> dict[str, Any]:
    """Locate speed_patch / adaptive climb definitions without mutating them."""
    hits = []
    for rel in [
        "scripts/run_stage_c_hos_national.py",
        "src/morocco_etruck/optimization/multiroute_physics.py",
        "scripts/final_evidence/protocol_prepare.py",
        "scripts/final_evidence/run_closeout_c3_adaptive_climb.py",
    ]:
        p = ROOT / rel
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for i, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            if any(
                k in low
                for k in (
                    "speed_patch",
                    "adaptive",
                    "climb",
                    "speed_floor",
                    "realistic_speed",
                )
            ):
                hits.append({"path": rel, "line": i, "text": line.strip()[:200]})
    return {"n_hits": len(hits), "sample": hits[:80], "git_sha": _git_sha()}


def main() -> int:
    PV.mkdir(parents=True, exist_ok=True)
    rows = []

    # Baseline preparation claim from protocol_prepare defaults
    rows.append(
        {
            "layer": "protocol_prepare_default",
            "speed_patch": True,
            "adaptive_flag_name": "speed_patch",
            "note": "prepare_mission(speed_patch=True) patches realistic speed policy before physics",
            "source": "scripts/final_evidence/protocol_prepare.py",
        }
    )

    c3 = _load_json(CLOSE / "phase_c/c3/C3_ADAPTIVE_CLIMB_SUMMARY.json")
    if c3 is None:
        # try alternate paths
        for p in (CLOSE / "phase_c").rglob("*C3*SUMMARY*.json"):
            c3 = _load_json(p)
            break
    if isinstance(c3, dict):
        rows.append(
            {
                "layer": "c3_summary",
                "speed_patch": c3.get("production_adaptive_flag"),
                "adaptive_flag_name": "production_adaptive_flag",
                "note": json.dumps({k: c3.get(k) for k in list(c3)[:12]}, default=str)[:500],
                "source": "phase_c/c3 summary",
            }
        )

    c4 = _load_json(CLOSE / "phase_c/c4/C4_MATCHED_BOUNDS_SUMMARY.json")
    if isinstance(c4, dict):
        rows.append(
            {
                "layer": "c4_fixed_itinerary",
                "speed_patch": None,
                "adaptive_flag_name": None,
                "note": (
                    f"fixed_itinerary n={c4.get('fixed_itinerary', c4.get('product_fixed', {}))} "
                    f"pass/fail from summary keys"
                ),
                "source": "C4_MATCHED_BOUNDS_SUMMARY.json",
            }
        )

    cross = pd.DataFrame(rows)
    cross.to_csv(PV / "SPEED_POLICY_CROSSWALK.csv", index=False, lineterminator="\n")

    src_audit = audit_speed_patch_source()
    (PV / "SPEED_SOURCE_AUDIT.json").write_text(
        json.dumps(src_audit, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # Critical arcs from prior campaigns (documented; not new measurements)
    arcs = pd.DataFrame(
        [
            {
                "arc_id": "4cdd8ccfa29a6839",
                "corridor": "agadir_directions",
                "prior_failure": "peak_motor_power_exceeded",
                "pavement_grade_status": "UNRESOLVED_PAVEMENT_GRADE",
                "elevation_product": "Copernicus DSM / processed MA30|MA90 — not surveyed pavement",
                "source": "closeout C1/C5 / residual notes",
            },
            {
                "arc_id": "de460fd517a844be",
                "corridor": "agadir_directions",
                "prior_failure": "peak_motor_power_exceeded",
                "pavement_grade_status": "UNRESOLVED_PAVEMENT_GRADE",
                "elevation_product": "Copernicus DSM / processed MA30|MA90 — not surveyed pavement",
                "source": "closeout C1/C5 / residual notes",
            },
            {
                "arc_id": "control_casa_marrakech",
                "corridor": "casa_marrakech",
                "prior_failure": "none_primary_binding_power_on_baseline_stored",
                "pavement_grade_status": "UNRESOLVED_PAVEMENT_GRADE",
                "elevation_product": "same DEM family; control corridor",
                "source": "spec §4.2 control requirement",
            },
        ]
    )
    arcs.to_csv(PV / "CRITICAL_SEGMENT_DIAGNOSTICS.csv", index=False, lineterminator="\n")

    sources = pd.DataFrame(
        [
            {
                "query_or_source": "Copernicus DEM product description",
                "date_utc": "2026-12-13",
                "url": "https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM",
                "acquired_bytes": False,
                "usable_as_pavement_grade": False,
                "note": "DSM surface product; not road-surface longitudinal profile",
            },
            {
                "query_or_source": "ADM motorways / service areas",
                "date_utc": "2026-12-13",
                "url": "https://www.adm.co.ma/fr/nos-autoroutes",
                "acquired_bytes": False,
                "usable_as_pavement_grade": False,
                "note": "Official corridor context only; no grade drawings acquired",
            },
            {
                "query_or_source": "Independent pavement/GNSS grade for Agadir critical arcs",
                "date_utc": "2026-12-13",
                "url": None,
                "acquired_bytes": False,
                "usable_as_pavement_grade": False,
                "note": "Not available in repository; researcher-side acquisition required",
            },
        ]
    )
    sources.to_csv(PV / "ROAD_GRADE_SOURCE_LEDGER.csv", index=False, lineterminator="\n")

    # Reuse C4 matched tables into campaign namespace (copy references, not mutate)
    report = {
        "gate": "G3",
        "git_sha": _git_sha(),
        "pavement_validation_category": "UNRESOLVED_PAVEMENT_GRADE",
        "empirical_road_impossibility_claim": False,
        "speed_semantics_question": (
            "C3 reports production adaptive flag false while protocol_prepare defaults "
            "speed_patch=True; treat as material identity question — do not silently "
            "change production. Crosswalk started; deeper code confirmation in SPEED_SOURCE_AUDIT.json."
        ),
        "reused_c4": {
            "summary_path": "phase_c/c4/C4_MATCHED_BOUNDS_SUMMARY.json",
            "present": c4 is not None,
        },
        "new_solver_invocations": 0,
        "researcher_action_item": "Provide ADM alignment drawings or surveyed grade if pavement validation is required for stronger claims",
    }
    (PV / "ROAD_GRADE_VALIDATION_REPORT.md").write_text(
        "\n".join(
            [
                "# Road-grade validation report (PV G3)",
                "",
                f"Git SHA: `{report['git_sha']}`",
                "",
                "## Category",
                "",
                f"**{report['pavement_validation_category']}**",
                "",
                "No independent pavement-relevant longitudinal profile was acquired in this campaign.",
                "Processed DEM variants (stored/MA30/MA90) remain sensitivity treatments, not surveyed road geometry.",
                "",
                "## Speed semantics",
                "",
                report["speed_semantics_question"],
                "",
                "## Claims forbidden",
                "",
                "- Real-road physical impossibility of Agadir missions",
                "- Moroccan legal maximum gradient clipped into the model",
                "- Treating MA30/MA90 as independent measured roads",
                "",
                "## Acceptable finding",
                "",
                "Bounded terrain/profile sensitivity under declared processing, with unresolved pavement grade.",
                "",
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    (PV / "G3_SUMMARY.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
