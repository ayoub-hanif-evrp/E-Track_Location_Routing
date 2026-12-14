#!/usr/bin/env python3
"""Build author-facing publication/ PNG + Markdown package (no solvers)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

from publication_viz.docs import build_provenance, build_readme  # noqa: E402
from publication_viz.fig_dataset import render_all as render_dataset  # noqa: E402
from publication_viz.fig_method import render_all as render_method  # noqa: E402
from publication_viz.fig_results import render_all as render_results  # noqa: E402
from publication_viz.io_utils import git_sha  # noqa: E402
from publication_viz.paths import DEFAULT_OUT, FC, FE, PANEL  # noqa: E402
from publication_viz.tables import load_all_tables  # noqa: E402
from publication_viz.verify import verify_all  # noqa: E402
from build_final_publication_results import compute_vehicle_soc_coverage  # noqa: E402
from run_pv_g0_g2_inventories import build_coverage_recount  # noqa: E402


def visual_qa_read(fig_path: Path) -> str:
    try:
        from PIL import Image  # noqa: PLC0415

        with Image.open(fig_path) as im:
            im.load()
            return f"OK {fig_path.name} {im.size[0]}x{im.size[1]} mode={im.mode}"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL {fig_path.name}: {exc}"


def cleanup_legacy(publication: Path, manifests: Path) -> dict:
    manifests.mkdir(parents=True, exist_ok=True)
    moved = []
    for name in ("CLEANUP_LEDGER.csv", "TABLE_FIGURE_SOURCES.csv", "CLEANUP_SUMMARY.md", "FINAL_HANDOVER.md"):
        src = publication / name
        if src.is_file():
            dst = manifests / name
            shutil.move(str(src), str(dst))
            moved.append(name)
    deleted_f = []
    fig_dir = publication / "figures"
    for old in fig_dir.glob("F*.png"):
        old.unlink()
        deleted_f.append(old.name)
    for md in ("FINAL_RESULTS.md",):
        p = publication / md
        if p.is_file():
            p.unlink()
            deleted_f.append(md)
    return {"moved_to_manifests": moved, "deleted_publication": deleted_f}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--skip-cleanup", action="store_true")
    parser.add_argument("--skip-figures", action="store_true")
    args = parser.parse_args()
    out: Path = args.out
    fig_dir = out / "figures"
    out.mkdir(parents=True, exist_ok=True)

    panel = pd.read_csv(PANEL)
    bundle, _panels = load_all_tables(panel)

    fig_meta: dict[str, dict] = {}
    if not args.skip_figures:
        fig_meta.update(render_dataset(fig_dir))
        fig_meta.update(render_method(fig_dir))
        fig_meta.update(render_results(fig_dir, panel))

    (out / "DATASET_TABLES.md").write_text("# Dataset tables\n\n" + bundle.dataset_md + "\n", encoding="utf-8")
    (out / "METHODOLOGY_TABLES.md").write_text("# Methodology tables\n\n" + bundle.method_md + "\n", encoding="utf-8")
    (out / "RESULTS_TABLES.md").write_text("# Results tables\n\n" + bundle.results_md + "\n", encoding="utf-8")
    (out / "VERIFICATION_TABLES.md").write_text(bundle.verification_md + "\n", encoding="utf-8")
    (out / "README.md").write_text(build_readme(out), encoding="utf-8")

    margins = pd.read_csv(FE / "tables/results/R-T44_operating_margins.csv")
    unlocks = pd.read_csv(FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv")
    terrain = pd.read_csv(FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv")
    fixed = pd.read_csv(FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    energy = pd.read_csv(FC / "g5_energy/INDEPENDENT_ANALYTICAL_CHECKS.csv")
    cov = build_coverage_recount(panel)
    vsc = compute_vehicle_soc_coverage(panel)
    issues = verify_all(panel, cov, vsc, unlocks, margins, terrain, fixed, energy)

    qa_notes = []
    for png in sorted(fig_dir.glob("*.png")):
        qa_notes.append(f"- {visual_qa_read(png)}")

    (out / "PROVENANCE_AND_QA.md").write_text(
        build_provenance(fig_meta, issues, qa_notes), encoding="utf-8"
    )

    cleanup_report = {}
    if not args.skip_cleanup and args.out == DEFAULT_OUT:
        cleanup_report = cleanup_legacy(out, FE / "manifests")

    summary = {
        "git_sha": git_sha(),
        "out": str(out.relative_to(ROOT)).replace("\\", "/"),
        "n_figures": len(list(fig_dir.glob("*.png"))),
        "verification_issues": issues,
        "cleanup": cleanup_report,
    }
    print(json.dumps(summary, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())