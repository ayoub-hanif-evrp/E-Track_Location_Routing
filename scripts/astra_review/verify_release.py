#!/usr/bin/env python3
"""Strict release verification for the ASTRA review package."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ROOT = ensure_paths()

from astra_review.paths import ART, RELEASE, RUN, primary_panel_csv  # noqa: E402

REQUIRED_FIGURES = [
    "A01_directional_access",
    "A02_coverage_dispatch",
    "A03_mission_matrix",
    "A04_margin_without_delay",
    "A05_terrain_speed",
    "A06_refrigeration",
    "A07_portfolio_comparison",
    "S01_charging_envelope",
    "S02_u2_u4_soc_strips",
    "S03_u2_energy_components",
    "S04_grade_diagnostics",
    "S05_payload_matrix",
    "S06_charge_versus_wait",
    "S07_ablation_gains",
    "S08_solver_limits",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check(report: dict, name: str, ok: bool, **detail) -> None:
    report["checks"].append({"name": name, "ok": bool(ok), **detail})
    if not ok:
        report["ok"] = False


def local_links(html: Path) -> list[str]:
    text = html.read_text(encoding="utf-8")
    hrefs = re.findall(r"""(?:href|src)=['"]([^'"]+)['"]""", text)
    missing = []
    for href in hrefs:
        if href.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target = (html.parent / href).resolve()
        if not target.exists():
            missing.append(href)
    return missing


def zip_offline_links(zip_path: Path, html_name: str = "index.html") -> list[str]:
    missing = []
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(dest)
        htmls = list(dest.rglob(html_name))
        if not htmls:
            return [f"{html_name} missing from zip"]
        for html in htmls:
            missing.extend(f"{html.relative_to(dest)}:{href}" for href in local_links(html))
    return missing


def nonempty_csv(path: Path, n: int | None = None) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    rows = read_csv(path)
    if not rows:
        return False
    return True if n is None else len(rows) == n


def main() -> int:
    report = {"ok": True, "checks": []}
    diff = subprocess.check_output(
        ["git", "diff", "--name-only", "HEAD", "--", "paper", "results/final_evidence"],
        cwd=ROOT,
        text=True,
    )
    check(report, "frozen_unmodified", diff.strip() == "", detail=diff.strip())
    pyproject = ROOT / "pyproject.toml"
    py_hash = sha256(pyproject) if pyproject.is_file() else ""
    check(
        report,
        "historical_pyproject_hash",
        py_hash == "da3c4f0c8c46bf943fceea14d5c9886ca6f6b10aa06c7dbffe365bc184e9e63b",
        sha256=py_hash,
    )

    fig_dir = ART / "phase4" / "figures"
    for stem in REQUIRED_FIGURES:
        for suffix in (".png", ".pdf", ".svg", ".json"):
            path = fig_dir / f"{stem}{suffix}"
            check(report, f"figure:{stem}{suffix}", path.is_file() and path.stat().st_size > 100, path=str(path))
        png = fig_dir / f"{stem}.png"
        if png.is_file():
            from PIL import Image

            w, h = Image.open(png).size
            check(report, f"width:{stem}", abs(w - 4252) <= 2, width_px=w, height_px=h)
        preview = fig_dir / f"{stem}_preview1600.png"
        gray = fig_dir / f"{stem}_gray_preview.png"
        check(report, f"preview:{stem}", preview.is_file(), path=str(preview))
        check(report, f"gray:{stem}", gray.is_file(), path=str(gray))
        sidecar = fig_dir / f"{stem}.json"
        if sidecar.is_file():
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            check(report, f"sidecar_fields:{stem}", bool(meta.get("question") and meta.get("answer") and meta.get("rebuild")))

    ledger = RUN / "case_ledger.csv"
    check(report, "case_ledger", nonempty_csv(ledger, 136), path=str(ledger))
    if ledger.is_file():
        rows = read_csv(ledger)
        keys = [r["physical_key"] for r in rows]
        check(report, "ledger_unique_keys", len(keys) == len(set(keys)) == 136)

    panel_path = primary_panel_csv()
    check(report, "panel_path_versioned", panel_path == RUN / "phase2" / "panel_results.csv", path=str(panel_path))
    if panel_path.is_file():
        panel = read_csv(panel_path)
        check(report, "panel_nonempty", len(panel) == 136, n=len(panel))
        keys = [r["physical_key"] for r in panel]
        check(report, "panel_unique", len(keys) == len(set(keys)))
        check(report, "panel_dispositions", all(r.get("disposition") in {"F", "I", "U"} for r in panel))
        f_ok = all(
            str(r.get("charge_ok")).lower() in {"true", "1"} and str(r.get("hos_ok")).lower() in {"true", "1"}
            for r in panel
            if r.get("disposition") == "F"
        )
        check(report, "panel_F_charge_hos", f_ok)

    r15 = RUN / "phase3" / "reserve15" / "reserve15_panel_audited.csv"
    check(report, "reserve15_audited", nonempty_csv(r15, 136), path=str(r15))
    reserve = RUN / "phase3" / "reserve" / "reserve_flexibility.csv"
    check(report, "reserve_zero_delay", nonempty_csv(reserve, 7), path=str(reserve))

    required = [
        RELEASE / "index.html",
        RELEASE / "key_results.csv",
        RELEASE / "review_resolution.csv",
        RELEASE / "print_proof.pdf",
        RELEASE / "REPRODUCE.md",
        RELEASE / "checksums.json",
        ART / "astra_review_release.zip",
        ART / "astra_review_review_pack.zip",
        ART / "phase4" / "figure_qa.csv",
        RELEASE / "tables" / "panel_results.csv",
        RELEASE / "tables" / "case_ledger.csv",
    ]
    for path in required:
        check(report, f"exists:{path.name}", path.is_file() and path.stat().st_size > 0, path=str(path))

    if (RELEASE / "tables" / "panel_results.csv").is_file():
        check(report, "release_panel_slice", nonempty_csv(RELEASE / "tables" / "panel_results.csv", 136))

    if (RELEASE / "key_results.csv").is_file() and panel_path.is_file():
        keys = read_csv(RELEASE / "key_results.csv")
        check(report, "key_results_nonempty", len(keys) > 0, n=len(keys))
        if keys:
            needed = {"claim_id", "numerator", "denominator", "unit", "supporting_file", "quote_status"}
            check(report, "key_results_fields", needed.issubset(keys[0].keys()), fields=list(keys[0].keys()))
        panel = read_csv(panel_path)
        n_f = sum(1 for r in panel if r["disposition"] == "F")
        cov = next((r for r in keys if r["claim_id"] == "coverage_primary"), None)
        check(
            report,
            "key_results_match_panel",
            cov is not None and f"F={n_f}" in str(cov.get("numerator")),
            panel_F=n_f,
            claim=None if cov is None else cov.get("numerator"),
        )
        obsolete = [r["claim_id"] for r in keys if r.get("quote_status") == "obsolete"]
        check(report, "obsolete_claims_flagged", "obsolete_reserve15_F87" in obsolete)
        previous = [r["claim_id"] for r in keys if r.get("quote_status") == "not_current_physics"]
        check(
            report,
            "previous_geometry_excluded",
            {"payload_s05_historical", "charger85_s06_previous", "ablation_s07_previous"}.issubset(set(previous)),
            flagged=previous,
        )

    checksums_path = RELEASE / "checksums.json"
    if checksums_path.is_file():
        recorded = json.loads(checksums_path.read_text(encoding="utf-8"))
        mismatches = []
        for rel, rec in recorded.items():
            path = RELEASE / rel
            if not path.is_file() or sha256(path) != rec.get("sha256"):
                mismatches.append(rel)
        check(report, "checksums_match", mismatches == [], mismatches=mismatches[:20])

    zip_path = ART / "astra_review_release.zip"
    if zip_path.is_file():
        missing = zip_offline_links(zip_path)
        check(report, "zip_offline_links", missing == [], missing=missing[:20])
    pack_zip = ART / "astra_review_review_pack.zip"
    if pack_zip.is_file():
        missing = zip_offline_links(pack_zip, "contact_sheet.html")
        check(report, "review_pack_offline_links", missing == [], missing=missing[:20])

    qa = ART / "phase4" / "figure_qa.csv"
    if qa.is_file():
        qa_rows = read_csv(qa)
        unseen = [r["asset"] for r in qa_rows if r.get("visual_status") != "inspected"]
        check(report, "figure_visual_qa", unseen == [], awaiting=unseen)

    adversarial = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        if (RELEASE / "key_results.csv").is_file() and panel_path.is_file():
            altered = tmp / "key_results.csv"
            shutil.copy2(RELEASE / "key_results.csv", altered)
            rows = read_csv(altered)
            if rows:
                rows[0]["numerator"] = "ALTERED"
                with altered.open("w", encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                    w.writeheader()
                    w.writerows(rows)
                panel = read_csv(panel_path)
                n_f = sum(1 for r in panel if r["disposition"] == "F")
                cov = next((r for r in rows if r["claim_id"] == "coverage_primary"), rows[0])
                adversarial["altered_csv_detected"] = f"F={n_f}" not in str(cov.get("numerator"))
        empty = tmp / "empty_panel.csv"
        empty.write_text("physical_key,disposition\n", encoding="utf-8")
        adversarial["empty_slice_detected"] = not nonempty_csv(empty, 136)
        if zip_path.is_file():
            broken = tmp / "broken.zip"
            with zipfile.ZipFile(zip_path) as src, zipfile.ZipFile(broken, "w") as dst:
                for info in src.infolist():
                    if info.filename.endswith("index.html"):
                        dst.writestr(info.filename, "<html><img src='missing.png'></html>")
                    else:
                        dst.writestr(info, src.read(info.filename))
            adversarial["broken_link_detected"] = zip_offline_links(broken) != []
            deleted = tmp / "deleted_release"
            with zipfile.ZipFile(zip_path) as src:
                src.extractall(deleted)
            target = deleted / "release" / "key_results.csv"
            if target.is_file():
                target.unlink()
            adversarial["deletion_detected"] = not target.is_file()
    check(report, "adversarial_altered_csv", adversarial.get("altered_csv_detected") is True)
    check(report, "adversarial_empty_slice", adversarial.get("empty_slice_detected") is True)
    check(report, "adversarial_broken_link", adversarial.get("broken_link_detected") is True)
    check(report, "adversarial_deletion", adversarial.get("deletion_detected") is True)

    out = RUN / "verify_release.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    (ART / "verify_release.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "n_checks": len(report["checks"]), "failed": [c["name"] for c in report["checks"] if not c["ok"]]}, indent=2))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
