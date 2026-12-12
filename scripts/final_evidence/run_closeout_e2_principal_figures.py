#!/usr/bin/env python3
"""Phase E2 — principal figures orchestration + data dictionary + source hashes.

Remap (NEW closeout groups — old Step9 R6/R7/R8 are NOT substitutes):
  R6 = Agadir terrain mechanism (C1)
  R7 = Matched terrain robustness (C4)
  R8 = Mathematical verification (B)
  R9 = Physical sensitivity (reuse Step7/charging/thermal figures with labels)

Never calls stepwise_step9 inspect/all. May call figures phase only for R1/R2/R5.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
FIG_D = FE / "figures" / "dataset"
FIG_R = FE / "figures" / "results"
E2 = FE / "experiments" / "referee_2026_12_07_closeout" / "phase_e" / "e2"
TAB = E2 / "tables"
SCRIPTS = ROOT / "scripts" / "final_evidence"

# group -> (preferred png relative to FE, generators, source paths for staleness)
GROUPS: list[dict[str, Any]] = [
    {
        "group": "D1",
        "kind": "dataset",
        "png": "figures/dataset/D-Figure1_study_area.png",
        "pdf": "figures/dataset/D-Figure1_study_area.pdf",
        "script": "plot_d_figure1_study_area.py",
        "sources": ["figures/dataset/source_data/D-Fig1_candidates.csv", "figures/dataset/source_data/D-Fig1_cities.csv"],
        "content": "Study geography",
        "force_regenerate": True,
    },
    {
        "group": "D2",
        "kind": "dataset",
        "png": "figures/dataset/D-Figure2_graph_reduction.png",
        "pdf": "figures/dataset/D-Figure2_graph_reduction.pdf",
        "script": "plot_d_figure2_graph_reduction.py",
        "sources": ["figures/dataset/source_data/D-Fig2_panel_counts.csv"],
        "content": "Dataset pipeline",
        "force_regenerate": True,
    },
    {
        "group": "D3",
        "kind": "dataset",
        "png": "figures/dataset/D-Figure4_directional_candidates.png",
        "pdf": "figures/dataset/D-Figure4_directional_candidates.pdf",
        "script": "plot_d_figure4_directional_candidates.py",
        "sources": ["figures/dataset/source_data/D-Fig4_candidates.csv"],
        "content": "Directional access",
        "force_regenerate": True,
    },
    {
        "group": "D4",
        "kind": "dataset",
        "png": "figures/dataset/D-Figure5_elevation_profiles.png",
        "pdf": "figures/dataset/D-Figure5_elevation_profiles.pdf",
        "script": "plot_d_figure5_elevation.py",
        "sources": ["figures/dataset/source_data/D-Fig5_panel_summary.csv"],
        "content": "Terrain/weather profiles",
    },
    {
        "group": "D5",
        "kind": "dataset",
        "png": "figures/dataset/D-Figure6_dataset_descriptive_stats.png",
        "pdf": "figures/dataset/D-Figure6_dataset_descriptive_stats.pdf",
        "script": "plot_d_figure6_dataset_stats.py",
        "sources": ["figures/dataset/source_data/D-Fig6b_od_km.csv"],
        "content": "Dataset context/quality",
    },
    {
        "group": "R1",
        "kind": "results",
        "png": "figures/results/R-Figure1_infrastructure_coverage_step9.png",
        "pdf": "figures/results/R-Figure1_infrastructure_coverage_step9.pdf",
        "script": "stepwise_step9_margins_and_figures.py:figures",
        "sources": ["tables/results/R-T37b_corrected_224_coverage.csv"],
        "content": "Infrastructure ladder (legacy_round panel)",
    },
    {
        "group": "R2",
        "kind": "results",
        "png": "figures/results/R-Figure2_volvo_settat_benguerir_matched_step9.png",
        "pdf": "figures/results/R-Figure2_volvo_settat_benguerir_matched_step9.pdf",
        "script": "stepwise_step9_margins_and_figures.py:figures",
        "sources": [
            "tables/results/R-T02b_volvo_settat_vs_benguerir_matched_step8.csv",
            "tables/results/R-T02b_volvo_conservative_floor_pointer.csv",
        ],
        "content": "Volvo matched alternatives (label init policy if showing 50%)",
    },
    {
        "group": "R3",
        "kind": "results",
        "png": "figures/results/R-Figure5_casa_marrakech_operational_profile.png",
        "pdf": "figures/results/R-Figure5_casa_marrakech_operational_profile.pdf",
        "script": None,
        "sources": [],
        "content": "Operational profiles",
    },
    {
        "group": "R4",
        "kind": "results",
        "png": "figures/results/R-Figure14_payload_envelope_heatmap.png",
        "pdf": "figures/results/R-Figure14_payload_envelope_heatmap.pdf",
        "script": "plot_closure_p2_p3_panels.py",
        "sources": [
            "tables/results/R-T28c_authoritative_payload_envelope.csv",
            "tables/results/R-T28_payload_envelope.csv",
            "experiments/referee_2026_12_03_stepwise/step8/STEP8_MERGED_LIMIT_PAYLOAD_SOC.csv",
        ],
        "content": "Payload/SOC envelope (authoritative merged)",
        "force_regenerate": True,
    },
    {
        "group": "R5",
        "kind": "results",
        "png": "figures/results/R-Figure5_operating_margins_step9.png",
        "pdf": "figures/results/R-Figure5_operating_margins_step9.pdf",
        "script": "stepwise_step9_margins_and_figures.py:figures",
        "sources": ["tables/results/R-T44_operating_margins.csv"],
        "content": "Operating margins/reserve",
    },
    {
        "group": "R6",
        "kind": "results",
        "png": "figures/results/R-Figure6_agadir_terrain_mechanism_closeout.png",
        "pdf": "figures/results/R-Figure6_agadir_terrain_mechanism_closeout.pdf",
        "script": "plot_closeout_r6_agadir_terrain_mechanism.py",
        "sources": [
            "experiments/referee_2026_12_07_closeout/phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv",
            "experiments/referee_2026_12_07_closeout/phase_c/c1/C1_GRADE_SUMMARY.json",
        ],
        "content": "NEW Agadir terrain mechanism (C1)",
        "force_regenerate": True,
    },
    {
        "group": "R7",
        "kind": "results",
        "png": "figures/results/R-Figure7_matched_terrain_robustness_closeout.png",
        "pdf": "figures/results/R-Figure7_matched_terrain_robustness_closeout.pdf",
        "script": "plot_closeout_r7_matched_terrain_robustness.py",
        "sources": [
            "experiments/referee_2026_12_07_closeout/phase_c/c4/C4_MA30_VS_MA90_MATCHED.csv",
            "experiments/referee_2026_12_07_closeout/phase_c/c4/C4_STORED_MA30_MA90_MATCHED.csv",
        ],
        "content": "NEW Matched terrain robustness (C4)",
        "force_regenerate": True,
    },
    {
        "group": "R8",
        "kind": "results",
        "png": "figures/results/R-Figure8_mathematical_verification_closeout.png",
        "pdf": "figures/results/R-Figure8_mathematical_verification_closeout.pdf",
        "script": "plot_closeout_r8_mathematical_verification.py",
        "sources": [
            "experiments/referee_2026_12_07_closeout/phase_b/oracle/B2_BENCHMARK_SUMMARY.json",
            "experiments/referee_2026_12_07_closeout/phase_b/certification/B3_CERTIFICATION_SUMMARY.json",
        ],
        "content": "NEW Mathematical verification (B)",
        "force_regenerate": True,
    },
    {
        "group": "R9",
        "kind": "results",
        "png": "figures/results/R-Figure12_charging_constant_vs_taper.png",
        "pdf": "figures/results/R-Figure12_charging_constant_vs_taper.pdf",
        "script": "plot_r_figure12_charging_taper.py",
        "sources": [],
        "content": "Physical sensitivity (charging/thermal; reused with closeout label)",
        "aliases": [
            "figures/results/R-Figure11_refrigeration_contribution.png",
            "figures/results/R-Figure23_vehicle_physics_sensitivity.png",
        ],
    },
]


def _sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _mtime(path: Path) -> float:
    return path.stat().st_mtime if path.is_file() else 0.0


def _needs_regen(meta: dict[str, Any]) -> tuple[bool, str]:
    # meta["png"] is FE-relative, e.g. figures/dataset/D-Figure1_study_area.png
    png = FE / meta["png"]
    if meta.get("force_regenerate"):
        return True, "force_new_closeout_group"
    if not png.is_file():
        return True, "missing_png"
    src_paths = [FE / s for s in (meta.get("sources") or [])]
    existing_srcs = [p for p in src_paths if p.is_file()]
    if not existing_srcs and meta.get("optional_sources"):
        return False, "present_optional_sources_missing"
    if existing_srcs and any(_mtime(s) > _mtime(png) for s in existing_srcs):
        return True, "source_newer_than_png"
    return False, "reused_current"


def _run_script(script_field: str | None) -> tuple[bool, str]:
    if not script_field:
        return False, "no_script"
    if script_field.endswith(":figures"):
        mod = script_field.split(":")[0]
        cmd = [sys.executable, str(SCRIPTS / mod), "figures"]
    else:
        cmd = [sys.executable, str(SCRIPTS / script_field)]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        return False, f"script_failed:{proc.returncode}:{(proc.stderr or proc.stdout)[-500:]}"
    return True, "regenerated"


def write_coverage_compact() -> None:
    panel = FE / "tables/results/R-T37_matched_corrected_224_panel.csv"
    recount = FE / "experiments/referee_2026_12_07_closeout/phase_e/e1/E1_COVERAGE_RECOUNTS.json"
    TAB.mkdir(parents=True, exist_ok=True)
    if recount.is_file():
        data = json.loads(recount.read_text(encoding="utf-8"))
        rows = [
            {
                "metric": k,
                "value": data.get(k),
            }
            for k in (
                "n_rows",
                "n_distinct_physical_keys",
                "n_served_rows",
                "n_distinct_served_keys",
                "n_restricted_infeasible_rows",
                "n_distinct_infeasible_keys",
                "n_distinct_ods",
                "n_nesting_regressions",
            )
        ]
        pd.DataFrame(rows).to_csv(TAB / "E2_coverage_compact.csv", index=False, lineterminator="\n")
    if panel.is_file():
        df = pd.read_csv(panel, usecols=lambda c: c in {
            "vehicle_key", "od_id", "soc_frac", "infra_tag", "soc_scenario",
            "operationally_served", "status", "E_truck_init_kwh", "payload_kg",
        })
        df.head(0)  # ensure load
        # provenance stub
        pd.DataFrame(
            [
                {
                    "artifact": "R-T37_matched_corrected_224_panel.csv",
                    "role": "frozen_stored_baseline",
                    "init_energy_policy": "legacy_round",
                    "n_rows": len(pd.read_csv(panel)),
                }
            ]
        ).to_csv(TAB / "E2_provenance_panel.csv", index=False, lineterminator="\n")


def write_data_dictionary(status_rows: list[dict[str, Any]]) -> None:
    lines = [
        "# E2 data dictionary (principal figures and compact tables)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "",
        "## Figure group remap (closeout)",
        "",
        "| Group | Scientific content | Authoritative sources |",
        "|---|---|---|",
        "| D1–D5 | Dataset geography/pipeline/access/terrain/quality | `figures/dataset/D-Figure*` |",
        "| R1 | Infrastructure ladder; 14-OD denominators; legacy_round panel | R-T37b |",
        "| R2 | Volvo matched Settat vs Benguerir; unlock/loss | R-T02b Step8 + D1/D3 floor pointer |",
        "| R3 | Operational profiles | R-Figure5 casa_marrakech profile |",
        "| R4 | Payload/SOC envelope | R-Figure14 |",
        "| R5 | Operating margins (pp/kWh) | R-T44 |",
        "| **R6 NEW** | Agadir terrain mechanism | Phase C1 segments + grade summary |",
        "| **R7 NEW** | Matched terrain robustness | Phase C4 matched CSVs |",
        "| **R8 NEW** | Mathematical verification | Phase B1/B2/B3 |",
        "| R9 | Physical sensitivity | R-Figure12 (+ refrigeration/physics panels) |",
        "",
        "Old Step9 assignments of R6=triptych / R7=HOS / R8=charging are **not** substitutes for NEW R6–R8.",
        "",
        "## Units and denominators",
        "",
        "- Coverage denominators: distinct OD count from panel rows (typically 14 headline ODs), not national freight.",
        "- Reserve margins: fraction; percentage points = 100 × fraction; kWh = fraction × usable capacity.",
        "- Init policy: production default `legacy_round`; figures showing Volvo 50% under floor must label `conservative_floor_q` / E_init=236.",
        "- Energy-only SKIPPED ≠ False.",
        "",
        "## Compact tables under `phase_e/e2/tables/`",
        "",
        "| File | Content |",
        "|---|---|",
        "| `E2_coverage_compact.csv` | Dynamic recount metrics from E1 |",
        "| `E2_provenance_panel.csv` | Panel provenance / init policy |",
        "| `E2_R6_agadir_mechanism_compact.csv` | First-violation markers by terrain |",
        "| `E2_R7_matched_terrain_compact.csv` | MA30/MA90 and three-profile counts |",
        "| `E2_R8_math_verification_compact.csv` | Oracle + certification counts |",
        "",
        "## Group status snapshot",
        "",
        "| Group | Status | Path | Note |",
        "|---|---|---|---|",
    ]
    for r in status_rows:
        lines.append(
            f"| {r['group']} | {r['status']} | `{r.get('png_path') or ''}` | {r.get('action_note') or ''} |"
        )
    lines.append("")
    (E2 / "E2_DATA_DICTIONARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    E2.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    status_rows: list[dict[str, Any]] = []
    hashes: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "figures": {},
        "sources": {},
    }
    step9_figures_ran = False

    for meta in GROUPS:
        png = FE / meta["png"]
        pdf = FE / meta["pdf"] if meta.get("pdf") else None
        need, reason = _needs_regen(meta)
        action_note = reason
        status = "present"

        if need and meta.get("script"):
            script = meta["script"]
            if script.endswith(":figures"):
                if not step9_figures_ran:
                    ok, msg = _run_script(script)
                    step9_figures_ran = True
                    if ok:
                        status = "regenerated"
                        action_note = msg
                    elif png.is_file():
                        status = "reused"
                        action_note = f"regen_failed_keep_existing:{msg}"
                    else:
                        status = "regen_failed"
                        action_note = msg
                else:
                    action_note = "covered_by_prior_step9_figures_run"
                    status = "regenerated" if png.is_file() else "missing"
            else:
                ok, msg = _run_script(script)
                if ok:
                    status = "regenerated"
                    action_note = msg
                elif png.is_file():
                    # Graph-dependent dataset scripts may fail without restored archive;
                    # keep existing principal figure rather than failing the group.
                    status = "reused"
                    action_note = f"regen_failed_keep_existing:{msg}"
                else:
                    status = "regen_failed"
                    action_note = msg
        elif need and not meta.get("script"):
            if png.is_file():
                status = "reused"
                action_note = reason + "; existing figure retained (no safe regenerator)"
            else:
                status = "missing_no_script"
                action_note = reason + "; no safe regenerator"
        else:
            status = "reused"
            action_note = reason

        if not png.is_file() and status not in {"regenerated"}:
            status = "missing"

        row = {
            "group": meta["group"],
            "kind": meta["kind"],
            "content": meta["content"],
            "png_path": meta["png"] if png.is_file() else "",
            "pdf_path": meta.get("pdf") if pdf and pdf.is_file() else "",
            "png_sha256": _sha256(png) or "",
            "pdf_sha256": _sha256(pdf) if pdf else "",
            "status": status,
            "action_note": action_note,
            "script": meta.get("script") or "",
        }
        status_rows.append(row)
        if png.is_file():
            hashes["figures"][meta["group"]] = {
                "png": meta["png"],
                "sha256": row["png_sha256"],
                "bytes": png.stat().st_size,
            }
        for s in meta.get("sources") or []:
            sp = FE / s
            if sp.is_file():
                hashes["sources"][s] = {"sha256": _sha256(sp), "bytes": sp.stat().st_size}

        for alias in meta.get("aliases") or []:
            ap = FE / alias
            if ap.is_file():
                hashes["figures"][f"{meta['group']}_alias:{Path(alias).name}"] = {
                    "png": alias,
                    "sha256": _sha256(ap),
                    "bytes": ap.stat().st_size,
                }

    # Write R9 label note
    (E2 / "R9_PHYSICAL_SENSITIVITY_NOTE.md").write_text(
        "\n".join(
            [
                "# R9 physical sensitivity (closeout label)",
                "",
                "Primary reused panel: `figures/results/R-Figure12_charging_constant_vs_taper.png`.",
                "Supporting: refrigeration contribution and vehicle physics sensitivity figures.",
                "These are physical-control evidence (charging taper, refrigeration, power/speed), not substitutes for R6–R8.",
                "",
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )

    write_coverage_compact()
    pd.DataFrame(status_rows).to_csv(E2 / "E2_FIGURE_GROUP_STATUS.csv", index=False, lineterminator="\n")
    (E2 / "E2_SOURCE_HASHES.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8", newline="\n")
    write_data_dictionary(status_rows)

    missing = [r["group"] for r in status_rows if r["status"] in {"missing", "regen_failed", "missing_no_script"}]
    print("E2 status:")
    for r in status_rows:
        print(f"  {r['group']}: {r['status']} ({r['action_note']})")
    if missing:
        print(f"E2 incomplete groups: {missing}")
        return 1
    print("E2 OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
