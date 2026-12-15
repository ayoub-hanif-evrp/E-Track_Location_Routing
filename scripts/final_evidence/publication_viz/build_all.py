#!/usr/bin/env python3
"""Build author-facing publication package: F01–F25 PNG and Markdown tables."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

from publication_viz.docs import CAPTIONS, build_provenance, build_readme  # noqa: E402
from publication_viz.fig_enrich import render_enrichment  # noqa: E402
from publication_viz.fig_pack_25 import render_pack_25  # noqa: E402
from publication_viz.io_utils import git_sha, sha256_file  # noqa: E402
from publication_viz.paths import DEFAULT_OUT, FC, FE, FIGURE_IDS, PANEL  # noqa: E402
from publication_viz.tables import load_all_tables  # noqa: E402
from publication_viz.verify import verify_all  # noqa: E402
from build_final_publication_results import compute_vehicle_soc_coverage  # noqa: E402
from run_pv_g0_g2_inventories import build_coverage_recount  # noqa: E402

# Author-facing package must not retain draft reviewer notes.
_PUBLICATION_EXCLUDE = ("REVIEW1.txt", "REVIEW2.txt", "SCIENTIFIC_ENRICHMENT_TABLES.md")


def visual_qa_read(fig_path: Path) -> str:
    try:
        from PIL import Image  # noqa: PLC0415

        with Image.open(fig_path) as im:
            im.load()
            return f"OPENED {fig_path.name} {im.size[0]}x{im.size[1]} mode={im.mode}"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL {fig_path.name}: {exc}"


def meta_from_existing(fig_dir: Path) -> dict[str, dict]:
    """Populate provenance rows from on-disk PNGs when figures are not re-rendered."""
    out: dict[str, dict] = {}
    for fid in FIGURE_IDS:
        p = fig_dir / f"{fid}.png"
        if not p.is_file():
            continue
        try:
            from PIL import Image  # noqa: PLC0415

            with Image.open(p) as im:
                w, h = im.size
                dpi = im.info.get("dpi", (600, 600))
                dpi0 = float(dpi[0]) if isinstance(dpi, tuple) else float(dpi or 600)
        except Exception:  # noqa: BLE001
            w = h = 0
            dpi0 = 600.0
        out[p.name] = {
            "dpi": int(round(dpi0)),
            "width_mm": round(w / dpi0 * 25.4, 1) if dpi0 else "",
            "pixels": f"{w}x{h}",
            "sha256": sha256_file(p),
            "scientific_question": CAPTIONS.get(fid, ""),
            "evidence_class": "active_presentation",
        }
    return out


def delete_superseded(fig_dir: Path) -> list[str]:
    """Remove PNGs that are not part of the current publication figure set."""
    removed = []
    keep = {f"{x}.png" for x in FIGURE_IDS}
    for p in fig_dir.glob("*.png"):
        if p.name not in keep:
            p.unlink()
            removed.append(p.name)
    return removed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--skip-figures", action="store_true")
    parser.add_argument("--keep-legacy-png", action="store_true")
    args = parser.parse_args()
    out: Path = args.out
    fig_dir = out / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    panel = pd.read_csv(PANEL)
    bundle, _ = load_all_tables(panel)

    fig_meta: dict[str, dict] = {}
    if not args.skip_figures:
        fig_meta.update(render_pack_25(fig_dir, panel))
        fig_meta.update(render_enrichment(fig_dir))
        if not args.keep_legacy_png and args.out == DEFAULT_OUT:
            removed = delete_superseded(fig_dir)
            fig_meta["_removed_legacy"] = {"count": len(removed), "files": removed}
    else:
        if not args.keep_legacy_png and args.out == DEFAULT_OUT:
            removed = delete_superseded(fig_dir)
            fig_meta["_removed_legacy"] = {"count": len(removed), "files": removed}
        fig_meta.update(meta_from_existing(fig_dir))

    (out / "DATASET_TABLES.md").write_text("# Dataset tables\n\n" + bundle.dataset_md + "\n", encoding="utf-8")
    (out / "METHODOLOGY_TABLES.md").write_text("# Methodology tables\n\n" + bundle.method_md + "\n", encoding="utf-8")
    (out / "RESULTS_TABLES.md").write_text("# Results tables\n\n" + bundle.results_md + "\n", encoding="utf-8")
    (out / "VERIFICATION_TABLES.md").write_text(bundle.verification_md + "\n", encoding="utf-8")
    for name in _PUBLICATION_EXCLUDE:
        p = out / name
        if p.is_file():
            p.unlink()
    (out / "README.md").write_text(build_readme(out), encoding="utf-8")

    margins = pd.read_csv(FE / "tables/results/R-T44_operating_margins.csv")
    unlocks = pd.read_csv(
        FE
        / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
    )
    terrain = pd.read_csv(FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv")
    fixed = pd.read_csv(FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    energy = pd.read_csv(FC / "g5_energy/INDEPENDENT_ANALYTICAL_CHECKS.csv")
    cov = build_coverage_recount(panel)
    vsc = compute_vehicle_soc_coverage(panel)
    issues = verify_all(panel, cov, vsc, unlocks, margins, terrain, fixed, energy)

    qa_notes = [f"- {visual_qa_read(p)}" for p in sorted(fig_dir.glob("*.png"))]
    (out / "PROVENANCE_AND_QA.md").write_text(build_provenance(fig_meta, issues, qa_notes), encoding="utf-8")

    summary = {
        "git_sha": git_sha(),
        "out": str(out.relative_to(ROOT)).replace("\\", "/"),
        "n_figures": len(list(fig_dir.glob("*.png"))),
        "figure_ids": sorted(p.stem for p in fig_dir.glob("*.png")),
        "verification_issues": issues,
        "removed_legacy": fig_meta.get("_removed_legacy"),
    }
    print(json.dumps(summary, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
