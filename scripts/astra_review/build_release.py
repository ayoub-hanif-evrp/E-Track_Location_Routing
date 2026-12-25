#!/usr/bin/env python3
"""Assemble the author-facing release package from validated ASTRA tables."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import ART, RELEASE, RUN, primary_panel_csv, reserve_flexibility_csv  # noqa: E402


def copy_if(src: Path, dst: Path) -> None:
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def first_existing(*paths: Path) -> Path | None:
    for path in paths:
        if path.is_file():
            return path
    return None


def print_proof(pngs: list[Path], dest: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from PIL import Image

    dest.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(dest) as pdf:
        for png in pngs:
            im = Image.open(png)
            w_in = im.size[0] / 600.0
            h_in = im.size[1] / 600.0
            fig = plt.figure(figsize=(w_in, h_in))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.imshow(im)
            ax.axis("off")
            pdf.savefig(fig)
            plt.close(fig)


def served_count(panel: list[dict[str, str]], tag: str) -> int:
    return sum(1 for r in panel if r["infra_tag"] == tag and r["disposition"] == "F")


def claim(**kwargs) -> dict:
    return kwargs


def main() -> int:
    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    for sub in ("main_png", "vector", "supplement", "plot_data", "tables", "diagnostics"):
        (RELEASE / sub).mkdir(parents=True, exist_ok=True)

    fig = ART / "phase4" / "figures"
    main_stems = [
        "A01_directional_access",
        "A02_coverage_dispatch",
        "A03_mission_matrix",
        "A04_margin_without_delay",
        "A05_terrain_speed",
        "A06_refrigeration",
        "A07_portfolio_comparison",
    ]
    supp_stems = [
        "S01_charging_envelope",
        "S02_u2_u4_soc_strips",
        "S03_u2_energy_components",
        "S04_grade_diagnostics",
        "S05_payload_matrix",
        "S06_charge_versus_wait",
        "S07_ablation_gains",
        "S08_solver_limits",
        "H01_taper_production",
        "H02_thermal_cool_pairs",
    ]
    gallery_items = []
    proof_pngs = []
    for stem in main_stems:
        png = fig / f"{stem}.png"
        if not png.is_file():
            continue
        copy_if(png, RELEASE / "main_png" / png.name)
        copy_if(fig / f"{stem}.pdf", RELEASE / "vector" / f"{stem}.pdf")
        copy_if(fig / f"{stem}.svg", RELEASE / "vector" / f"{stem}.svg")
        copy_if(fig / f"{stem}.json", RELEASE / "plot_data" / f"{stem}.json")
        copy_if(fig / f"{stem}_gray_preview.png", RELEASE / "main_png" / f"{stem}_gray_preview.png")
        copy_if(fig / f"{stem}_preview1600.png", RELEASE / "main_png" / f"{stem}_preview1600.png")
        gallery_items.append(("main", stem))
        proof_pngs.append(png)
    for stem in supp_stems:
        src_dir = fig if (fig / f"{stem}.png").is_file() else ART / "historical_preview"
        png = src_dir / f"{stem}.png"
        if not png.is_file():
            continue
        dest_root = RELEASE / "diagnostics" if stem.startswith("H") else RELEASE / "supplement"
        copy_if(png, dest_root / png.name)
        copy_if(src_dir / f"{stem}.pdf", RELEASE / "vector" / f"{stem}.pdf")
        copy_if(src_dir / f"{stem}.svg", RELEASE / "vector" / f"{stem}.svg")
        copy_if(src_dir / f"{stem}.json", RELEASE / "plot_data" / f"{stem}.json")
        copy_if(src_dir / f"{stem}_gray_preview.png", dest_root / f"{stem}_gray_preview.png")
        gallery_items.append(("diagnostic" if stem.startswith("H") else "supplement", stem))
        if not stem.startswith("H"):
            proof_pngs.append(png)
    plot_data = ART / "phase4" / "plot_data"
    if plot_data.is_dir():
        for p in plot_data.glob("*"):
            copy_if(p, RELEASE / "plot_data" / p.name)

    panel_path = primary_panel_csv()
    reserve_path = reserve_flexibility_csv()
    reserve15_path = first_existing(
        RUN / "phase3" / "reserve15" / "reserve15_panel_audited.csv",
        RUN / "phase3" / "reserve15" / "reserve15_panel.csv",
    )
    delay_path = first_existing(RUN / "phase3" / "reserve" / "reserve_delay_flexibility.csv")
    six_path = first_existing(
        RUN / "phase3" / "departure" / "six_case_interventions.csv",
        ART / "phase3" / "departure" / "six_case_interventions.csv",
    )
    tables = {
        "panel_results.csv": panel_path,
        "panel_index.csv": first_existing(RUN / "phase2" / "panel_index.csv", ART / "phase2" / "panel_index.csv"),
        "panel_summary.json": first_existing(RUN / "phase2" / "panel_summary.json", ART / "phase2" / "panel_summary.json"),
        "case_ledger.csv": RUN / "case_ledger.csv",
        "negative_audit.csv": RUN / "negative_audit.csv",
        "negative_audit_after_solve.csv": RUN / "negative_audit_after_solve.csv",
        "negative_audit_after_solve.json": RUN / "negative_audit_after_solve.json",
        "geometry_segment_compare.json": RUN / "geometry_segment_compare.json",
        "six_case_interventions.csv": six_path,
        "reserve_flexibility.csv": reserve_path,
        "reserve_trials.csv": first_existing(RUN / "phase3" / "reserve" / "reserve_trials.csv"),
        "reserve_delay_flexibility.csv": delay_path,
        "reserve15_panel_audited.csv": reserve15_path,
        "reserve15_audit_summary.json": RUN / "phase3" / "reserve15" / "reserve15_audit_summary.json",
        "portfolio_bounds.json": RUN / "portfolio_bounds.json",
        "unresolved_triples.csv": RUN / "unresolved_triples.csv",
        "science_table_audit.json": RUN / "science_table_audit.json",
        "thermal_cells.csv": first_existing(RUN / "phase3" / "thermal" / "thermal_cells.csv", ART / "phase3" / "thermal" / "thermal_cells.csv"),
        "thermal_pairs.csv": first_existing(RUN / "phase3" / "thermal" / "thermal_pairs.csv", ART / "phase3" / "thermal" / "thermal_pairs.csv"),
        "terrain_speed_panel.csv": first_existing(RUN / "phase3" / "terrain" / "terrain_speed_panel.csv", ART / "phase3" / "terrain" / "terrain_speed_panel.csv"),
        "agadir_wheel_power.csv": first_existing(RUN / "phase3" / "terrain" / "agadir_wheel_power.csv", ART / "phase3" / "terrain" / "agadir_wheel_power.csv"),
        "portfolio_scores.csv": first_existing(RUN / "phase3" / "portfolio" / "portfolio_scores.csv", ART / "phase3" / "portfolio" / "portfolio_scores.csv"),
        "three_site_comparison.csv": first_existing(RUN / "phase3" / "portfolio" / "three_site_comparison.csv", ART / "phase3" / "portfolio" / "three_site_comparison.csv"),
        "numerical_resolution.csv": first_existing(RUN / "phase3" / "numerical" / "numerical_resolution.csv"),
        "numerical_panel.csv": first_existing(RUN / "phase3" / "numerical_panel" / "numerical_panel.csv", ART / "phase3" / "numerical_panel" / "numerical_panel.csv"),
        "numerical_sensitive_report.json": RUN / "phase3" / "numerical" / "numerical_sensitive_report.json",
        "volvo_rabat_tangier_energy_walk.json": RUN / "phase3" / "numerical" / "volvo_rabat_tangier_energy_walk.json",
        "balanced_panel.csv": first_existing(RUN / "phase3" / "departure_balanced" / "balanced_panel.csv", ART / "phase3" / "departure_balanced" / "balanced_panel.csv"),
        "balanced_coverage.csv": first_existing(RUN / "phase3" / "departure_balanced" / "balanced_coverage.csv", ART / "phase3" / "departure_balanced" / "balanced_coverage.csv"),
        "cooling_off_panel.csv": first_existing(RUN / "phase3" / "thermal_panel" / "cooling_off_panel.csv", ART / "phase3" / "thermal_panel" / "cooling_off_panel.csv"),
        "cooling_off_pairs.csv": first_existing(RUN / "phase3" / "thermal_panel" / "cooling_off_pairs.csv", ART / "phase3" / "thermal_panel" / "cooling_off_pairs.csv"),
        "leading_triples_terrain_scores.csv": first_existing(RUN / "phase3" / "portfolio_terrain" / "leading_triples_terrain_scores.csv"),
        "terrain_changed_case.json": first_existing(RUN / "phase3" / "terrain" / "terrain_changed_case.json"),
        "terrain_f_witness_audit.csv": first_existing(RUN / "phase3" / "terrain" / "terrain_f_witness_audit.csv"),
        "ablation_pairs.csv": ART / "phase3" / "ablation" / "ablation_pairs.csv",
        "manufacturer_charge_benchmark.csv": ART / "phase1" / "manufacturer_charge_benchmark.csv",
        "figure_qa.csv": first_existing(RUN / "figure_qa.csv", ART / "phase4" / "figure_qa.csv"),
        "charge_revalidate.csv": RUN / "charge_revalidate" / "charge_revalidate.csv",
        "charge_revalidate_summary.json": RUN / "charge_revalidate" / "charge_revalidate_summary.json",
        "local_settings.csv": first_existing(RUN / "phase3" / "portfolio" / "local_settings.csv"),
    }
    copied = {}
    for name, src in tables.items():
        if src is None:
            continue
        copy_if(src, RELEASE / "tables" / name)
        if (RELEASE / "tables" / name).is_file():
            copied[name] = str(src)

    panel = read_csv(panel_path)
    reserve = read_csv(reserve_path) if reserve_path is not None else []
    dep = read_csv(six_path) if six_path is not None else []
    r15 = json.loads((RUN / "phase3" / "reserve15" / "reserve15_audit_summary.json").read_text(encoding="utf-8"))
    bounds = json.loads((RUN / "portfolio_bounds.json").read_text(encoding="utf-8"))
    delay = read_csv(delay_path) if delay_path is not None else []
    n_f = sum(1 for r in panel if r["disposition"] == "F")
    n_i = sum(1 for r in panel if r["disposition"] == "I")
    n_u = sum(1 for r in panel if r["disposition"] == "U")
    n15 = sum(1 for r in reserve if str(r.get("reaches_15pct")).lower() in {"true", "1"})
    n_same = sum(1 for r in reserve if abs(float(r.get("physical_elapsed_diff_s") or 0)) <= 1.0)
    n_gain = sum(
        1
        for r in reserve
        if float(r.get("new_margin_pp") or 0) > float(r.get("original_margin_pp") or 0) + 1e-12
    )
    i3_lo = int(r15["by_infra"]["I3"]["F"])
    i3_hi = i3_lo + int(r15["by_infra"]["I3"]["U"])
    key_rows = [
        claim(
            claim_id="coverage_primary",
            statement="Corrected primary 136-key coverage",
            numerator=f"F={n_f}, I={n_i}, U={n_u}",
            denominator=136,
            unit="physical keys",
            original_value="historical F=97, I=39",
            corrected_value=f"F={n_f}, I={n_i}, U={n_u}; I0-I3={served_count(panel,'I0')}/{served_count(panel,'I1')}/{served_count(panel,'I2')}/{served_count(panel,'I3')} of 34",
            matched_sample="34 cases x 4 infrastructure stages",
            supporting_file="tables/panel_results.csv",
            verification_status="fresh_replay_and_fresh_solve",
            limitation="Restricted decision-graph model. Geometry astra_atan2_horizontal.",
            quote_status="quotable",
        ),
        claim(
            claim_id="six_case_departure",
            statement="Matched six-case departure versus sites",
            numerator=f"50% {sum(1 for r in dep if r['I0_50']=='served')}/6 to {sum(1 for r in dep if r['I3_50']=='served')}/6; 80% {sum(1 for r in dep if r['I0_80']=='served')}/6 to {sum(1 for r in dep if r['I3_80']=='served')}/6",
            denominator=6,
            unit="cases",
            original_value="0/6 to 2/6 at 50%; 4/6 to 6/6 at 80%",
            corrected_value=f"50% {sum(1 for r in dep if r['I0_50']=='served')}/6 to {sum(1 for r in dep if r['I3_50']=='served')}/6; 80% {sum(1 for r in dep if r['I0_80']=='served')}/6 to {sum(1 for r in dep if r['I3_80']=='served')}/6",
            matched_sample="six mixed-policy low-charge cases from the verified primary panel",
            supporting_file="tables/six_case_interventions.csv",
            verification_status="derived_from_verified_primary",
            limitation="The six-case table uses the mixed primary design. The balanced 224-key table covers all 14 directions at 50% and 80%.",
            quote_status="quotable",
        ),
        claim(
            claim_id="reserve_zero_delay",
            statement="Fixed-stop reserve at unchanged arrival",
            numerator=f"{n15}/7 reach 15%; {n_gain}/7 gain reserve; {n_same}/7 same arrival within 1 s",
            denominator=7,
            unit="transitions",
            original_value="previous zero-delay table used previous geometry",
            corrected_value=f"{n15}/7 reach 15%; {n_gain}/7 gain; {n_same}/7 same arrival",
            matched_sample="seven historical unlock transitions",
            supporting_file="tables/reserve_flexibility.csv",
            verification_status="fresh_replay_corrected_geometry",
            limitation="First-stop fixed-route search; not a global optimum.",
            quote_status="quotable" if reserve else "blocked",
        ),
        claim(
            claim_id="reserve15_panel",
            statement="Primary panel at 15% reserve after charge audit",
            numerator=f"F={r15['F']}, I={r15['I']}, U={r15['U']}; I3 {i3_lo}-{i3_hi}/34",
            denominator=136,
            unit="physical keys",
            original_value="obsolete first-pass F=87 or unaudited F=83",
            corrected_value=f"F={r15['F']}, I={r15['I']}, U={r15['U']}",
            matched_sample="136-key primary panel at 15% reserve",
            supporting_file="tables/reserve15_panel_audited.csv",
            verification_status="replay_and_charge_audit",
            limitation="Three Volvo Casablanca-Agadir 80% witnesses failed the independent charge-duration audit and remain U.",
            quote_status="bounded",
        ),
        claim(
            claim_id="portfolio_bounds",
            statement="Original triple versus equal-size alternatives",
            numerator=f"verified best {bounds.get('verified_best_triple')}/34; ties {bounds.get('n_tied_at_verified_best')}; unresolved triples {bounds.get('unresolved_triples')}",
            denominator=84,
            unit="three-site portfolios",
            original_value="obsolete claim of 15 ties and two unresolved local cases",
            corrected_value=f"verified best {bounds.get('verified_best_triple')}/34 with {bounds.get('n_tied_at_verified_best')} ties; upper bounds {bounds.get('triple_upper_bounds')}",
            matched_sample="84 triples expanded from corrected-geometry local cases",
            supporting_file="tables/portfolio_bounds.json",
            verification_status="corrected_geometry_bounds",
            limitation=(
                f"{bounds.get('unresolved_triples')} triples remain unresolved because "
                f"{bounds.get('unresolved_local_n')} local settings are U. Do not quote a unique optimum."
            ),
            quote_status="bounded",
        ),
        claim(
            claim_id="terrain_other_slices",
            statement="Terrain and speed treatments other than stored peak",
            numerator="six slices",
            denominator=6,
            unit="treatments",
            original_value="previous campaign stored peak 20 to 27; other slices as previously reported",
            corrected_value="stored peak 20 to 27; stored prescribed 17 to 22; MA30 peak 8 to 10; MA30 prescribed 1 to 1; MA90 peak 17 to 19; MA90 prescribed 5 to 6 of 34",
            matched_sample="136-key panel under six terrain and speed treatments",
            supporting_file="tables/terrain_speed_panel.csv",
            verification_status="corrected_geometry_replay_and_solve",
            limitation="Gains depend on the terrain and speed treatment. DEM grades are not surveyed pavement.",
            quote_status="quotable",
        ),
        claim(
            claim_id="thermal_previous",
            statement="Cooling feasibility and matched weather pairs",
            numerator="cohort both=18 neither=8; cooling-off both=97 neither=39",
            denominator="26 cohort pairs; 136 cooling-off keys",
            unit="pairs or keys",
            original_value="previous-geometry cohort both=18 neither=8; cooling-off both=97 neither=39",
            corrected_value="cohort both=18 neither=8; cooling-off both=97 neither=39; one respiration cell remains U",
            matched_sample="matched weather cohort kept separate from the full cooling-off panel",
            supporting_file="tables/thermal_pairs.csv",
            verification_status="corrected_geometry",
            limitation="One hot respiration witness failed the charge-duration audit and remains U. Cooling-off changes no primary feasibility.",
            quote_status="bounded",
        ),
        claim(
            claim_id="numerical_sensitive",
            statement="Numerical (1 kWh, 1 min) panel under corrected geometry",
            numerator="F=96, I=37, U=3; U5 I2 F via I3 witness; Volvo Rabat-Tangier 80% I0/I1 F at (1,1)",
            denominator="136",
            unit="physical keys",
            original_value="previous (1,1) panel F=98 I=37 U=1",
            corrected_value="F=96 I=37 U=3; U5 I3 witness min SOC 0.11320 is legal under I2; Volvo (1,1) actions fail the (2,2) tractor floor",
            matched_sample="136-key panel at q=1 kWh and 1 min",
            supporting_file="tables/numerical_panel.csv",
            verification_status="fresh_replay_and_fresh_solve",
            limitation="Three Volvo Casablanca-Agadir 80% witnesses failed the independent charge-duration audit and remain U. Do not quote previous-geometry F=98 I=37 U=1.",
            quote_status="bounded",
        ),
        claim(
            claim_id="payload_s05_historical",
            statement="S05 payload envelope is a historical audit, not corrected-geometry physics",
            numerator="15 served, 48 not served, 1 historical limit",
            denominator=64,
            unit="tested cells",
            original_value="historical 64-cell envelope",
            corrected_value="not recomputed under astra_atan2_horizontal",
            matched_sample="saved R-T28c payload envelope",
            supporting_file="plot_data/S05_payload_matrix.json",
            verification_status="historical_audit",
            limitation="Do not quote these cells as current corrected-geometry coverage.",
            quote_status="not_current_physics",
        ),
        claim(
            claim_id="charger85_s06_previous",
            statement="S06 85% charger comparison remains previous geometry",
            numerator="7/7 previous-geometry itineraries remain served",
            denominator=7,
            unit="transition itineraries",
            original_value="7/7 remain served at 85% charger power",
            corrected_value="not recomputed under astra_atan2_horizontal",
            matched_sample="seven unlock transitions from the previous-geometry campaign",
            supporting_file="plot_data/S06_charge_versus_wait.json",
            verification_status="previous_geometry",
            limitation="Do not quote the 85% charger result as current corrected-geometry physics.",
            quote_status="not_current_physics",
        ),
        claim(
            claim_id="ablation_s07_previous",
            statement="S07 ablation comparison remains previous geometry",
            numerator="2 full-model successes become infeasible",
            denominator=7,
            unit="transition missions",
            original_value="previous-geometry ablation table",
            corrected_value="not recomputed under astra_atan2_horizontal",
            matched_sample="seven transition missions from the previous-geometry campaign",
            supporting_file="tables/ablation_pairs.csv",
            verification_status="previous_geometry",
            limitation="HOS-off searches were not repeated. Do not quote S07 as current corrected-geometry physics.",
            quote_status="not_current_physics",
        ),
        claim(
            claim_id="obsolete_reserve15_F87",
            statement="Previous 15% reserve F=87, I=49, U=0 is obsolete",
            numerator=87,
            denominator=136,
            unit="keys",
            original_value="F=87, I=49, U=0",
            corrected_value=f"F={r15['F']}, I={r15['I']}, U={r15['U']}",
            matched_sample="136-key panel at 15%",
            supporting_file="tables/reserve15_panel_audited.csv",
            verification_status="obsolete",
            limitation="Stop using F=87 and the unaudited first-pass F=83.",
            quote_status="obsolete",
        ),
        claim(
            claim_id="obsolete_portfolio_two_unresolved",
            statement="Previous portfolio claim of two unresolved local cases and 15 ties is obsolete",
            numerator=2,
            denominator=84,
            unit="local cases vs triples",
            original_value="2 unresolved local settings; 15 ties; upper bound 28",
            corrected_value=f"{bounds.get('unresolved_triples')} unresolved triples; {bounds.get('unresolved_portfolios')} unresolved portfolios; {bounds.get('n_tied_at_verified_best')} ties",
            matched_sample="84 triples / 512 portfolios",
            supporting_file="tables/portfolio_bounds.json",
            verification_status="obsolete",
            limitation="A local unresolved case is not a triple count.",
            quote_status="obsolete",
        ),
    ]
    if delay:
        u3 = next((r for r in delay if r["pair_id"] == "U3" and str(r["allowance_min"]) == "20"), None)
        key_rows.append(
            claim(
                claim_id="reserve_delay",
                statement="Delay-allowance reserve for transitions still below 15%",
                numerator="; ".join(
                    f"{r['pair_id']}+{r['allowance_min']}min min_soc={r.get('best_min_soc')} reach15={r.get('reaches_15pct')}"
                    for r in delay
                ),
                denominator=len({r["pair_id"] for r in delay}),
                unit="transitions",
                original_value="previous delay table used previous geometry",
                corrected_value="see reserve_delay_flexibility.csv",
                matched_sample="zero-delay transitions that stayed below 15%",
                supporting_file="tables/reserve_delay_flexibility.csv",
                verification_status="fresh_replay_corrected_geometry",
                limitation="Fixed-stop search with +5/+10/+20 min allowances. Not a rerouted optimum.",
                quote_status="quotable",
            )
        )
        if u3:
            key_rows[-1]["limitation"] += f" U3 at 20 min best min SOC {u3.get('best_min_soc')}."
    else:
        key_rows.append(
            claim(
                claim_id="reserve_delay",
                statement="Delay-allowance reserve for transitions still below 15%",
                numerator="pending",
                denominator=4,
                unit="transitions",
                original_value="previous delay table used previous geometry",
                corrected_value="unresolved until the versioned delay table is written",
                matched_sample="U1, U3, U4, U6",
                supporting_file="tables/reserve_delay_flexibility.csv",
                verification_status="unresolved",
                limitation="Do not quote the previous delay outcomes.",
                quote_status="unresolved",
            )
        )
    write_csv(RELEASE / "key_results.csv", key_rows)

    review_rows = [
        {"task": "restore working build", "status": "complete", "evidence": "tests/unit/test_astra_final_build.py", "evidence_class": "unit test / CLI"},
        {"task": "frozen source isolation", "status": "complete", "evidence": "artifacts/astra_review/final_v1/current_source_manifest.json", "evidence_class": "hash check"},
        {"task": "primary 136-key ledger", "status": "complete" if n_u == 0 else "complete_with_unresolved", "evidence": "artifacts/astra_review/final_v1/case_ledger.csv", "evidence_class": "fresh replay / fresh solve"},
        {"task": "negative audit", "status": "complete", "evidence": "artifacts/astra_review/final_v1/negative_audit_after_solve.csv", "evidence_class": "historical reuse rejected; 39/39 fresh solves with raw exhaustion"},
        {"task": "grade geometry compare", "status": "complete", "evidence": "artifacts/astra_review/final_v1/geometry_segment_compare.json", "evidence_class": "real-arc compare"},
        {"task": "zero-delay reserve", "status": "complete" if reserve else "unresolved", "evidence": "artifacts/astra_review/final_v1/phase3/reserve/reserve_flexibility.csv", "evidence_class": "fresh replay"},
        {"task": "15% reserve panel", "status": "complete_with_unresolved", "evidence": "artifacts/astra_review/final_v1/phase3/reserve15/reserve15_panel_audited.csv", "evidence_class": "replay / charge audit / solve"},
        {"task": "delay allowances", "status": "complete" if delay else "unresolved", "evidence": "artifacts/astra_review/final_v1/phase3/reserve/reserve_delay_flexibility.csv", "evidence_class": "fresh replay"},
        {"task": "balanced 224-key design", "status": "complete", "evidence": "artifacts/astra_review/final_v1/phase3/departure_balanced/balanced_panel.csv", "evidence_class": "corrected geometry; 136 common keys agree with the primary panel"},
        {"task": "terrain and speed", "status": "complete", "evidence": "artifacts/astra_review/final_v1/phase3/terrain/terrain_speed_panel.csv", "evidence_class": "corrected geometry; 316 F witnesses charge and HOS audited"},
        {"task": "thermal", "status": "complete_with_unresolved", "evidence": "artifacts/astra_review/final_v1/phase3/thermal/thermal_pairs.csv", "evidence_class": "corrected geometry; one respiration cell remains U after charge-duration audit"},
        {"task": "portfolio ranking", "status": "complete_with_unresolved", "evidence": "artifacts/astra_review/final_v1/portfolio_bounds.json", "evidence_class": f"corrected-geometry bounds; {bounds.get('unresolved_triples')} unresolved triples"},
        {"task": "numerical (1,1)", "status": "complete_with_unresolved", "evidence": "artifacts/astra_review/final_v1/phase3/numerical_panel/numerical_panel.csv", "evidence_class": "corrected geometry; three charge-audit U keys"},
        {"task": "figures", "status": "inspected_after_rebuild", "evidence": "artifacts/astra_review/final_v1/figure_qa.csv", "evidence_class": "visual inspection"},
        {"task": "release packaging", "status": "complete", "evidence": "artifacts/astra_review/release/index.html", "evidence_class": "derived"},
        {"task": "GitHub CI on new SHA", "status": "pending_until_push", "evidence": "push astra_review after local verification", "evidence_class": "remote"},
    ]
    write_csv(RELEASE / "review_resolution.csv", review_rows)

    dictionary = [
        {"field": "disposition", "meaning": "F verified itinerary; I exhausted restricted infeasibility; U unresolved"},
        {"field": "infra_tag", "meaning": "I0 no additions; I1 + Benguerir toward Agadir; I2 + Larache toward Tangier; I3 + Benguerir toward Casablanca"},
        {"field": "quote_status", "meaning": "quotable, bounded, not_current_physics, obsolete, unresolved, or blocked"},
        {"field": "min_soc", "meaning": "Continuous-replay minimum state of charge as a fraction"},
        {"field": "reaches_15pct", "meaning": "Fixed-stop reallocation achieved at least 15% minimum SOC"},
    ]
    write_csv(RELEASE / "tables" / "field_dictionary.csv", dictionary)

    html = [
        "<!doctype html><html><head><meta charset='utf-8'><title>ASTRA review gallery</title>",
        "<style>body{font-family:Arial,sans-serif;color:#172B3A;margin:24px;max-width:1100px} img{max-width:100%;height:auto;border:1px solid #E6EBEF} section{margin:28px 0} .note{color:#5C6B73}</style>",
        "</head><body><h1>ASTRA review results</h1>",
        "<p>Main figures use the verified primary ledger where available. Previous-geometry campaigns are marked in the figure captions and key results.</p>",
        "<p><a href='key_results.csv'>key_results.csv</a> · <a href='REPRODUCE.md'>REPRODUCE.md</a> · <a href='review_resolution.csv'>review_resolution.csv</a> · <a href='tables/case_ledger.csv'>case_ledger.csv</a></p>",
    ]
    for kind, stem in gallery_items:
        folder = {"main": "main_png", "supplement": "supplement", "diagnostic": "diagnostics"}[kind]
        sidecar = RELEASE / "plot_data" / f"{stem}.json"
        answer = ""
        limitation = ""
        if sidecar.is_file():
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            answer = meta.get("answer") or meta.get("question") or ""
            limitation = meta.get("limitation") or meta.get("limitations") or ""
        html.append(f"<section><h2>{stem}</h2><p>{answer}</p>")
        if limitation:
            html.append(f"<p class='note'>{limitation}</p>")
        html.append(f"<img src='{folder}/{stem}.png' alt='{stem}'></section>")
    html.append("</body></html>")
    (RELEASE / "index.html").write_text("\n".join(html), encoding="utf-8")

    delay_note = (
        "Delay table is present under final_v1."
        if delay
        else "Delay allowances remain unresolved; do not quote the previous delay table."
    )
    repro = f"""# Reproduce ASTRA review outputs

Branch: `astra_review`
Run directory: `artifacts/astra_review/final_v1`
Geometry: `astra_atan2_horizontal`

```powershell
git switch astra_review
python -m pip install -e ".[dev]"
python -c "import astra_review"
python scripts/final_evidence/restore_multiroute_graph.py --check-only
python scripts/astra_review/run.py audit
python scripts/astra_review/run.py primary --resume
python scripts/astra_review/experiment_reserve.py
python scripts/astra_review/experiment_reserve_15.py
python scripts/astra_review/audit_reserve15.py
python scripts/astra_review/experiment_reserve_delay.py
python scripts/astra_review/experiment_departure.py
python scripts/astra_review/experiment_departure_balanced.py
python scripts/astra_review/experiment_terrain.py
python scripts/astra_review/experiment_numerical_panel.py
python scripts/astra_review/experiment_thermal.py
python scripts/astra_review/experiment_thermal_panel.py
python scripts/astra_review/experiment_portfolio.py
python scripts/astra_review/experiment_portfolio_terrain.py
python scripts/astra_review/run.py figures
python scripts/astra_review/build_release.py
python scripts/astra_review/verify_release.py
python scripts/astra_review/run.py case "eactros_600|casa_agadir|0.8|I1"
```

Graph restoration remains the pinned v2 archive. Frozen `results/final_evidence/` is read-only.
Do not run `prepare_mission` in parallel. Do not repeat unchanged timeouts.
{delay_note}
Primary corrected coverage: F={n_f}, I={n_i}, U={n_u}.
15% reserve after charge audit: F={r15['F']}, I={r15['I']}, U={r15['U']}.
"""
    (RELEASE / "REPRODUCE.md").write_text(repro, encoding="utf-8")
    limitations = f"""# Outstanding limitations

This package is a bounded review, not an unrestricted readiness claim.

## Unresolved research cases

- 15% reserve: `volvo_475|casa_agadir|0.8|I1/I2/I3` remain U after the corrected physical charge auditor. I1-I3 coverage stays a range.
- Numerical (1,1): the same three Volvo Casablanca-Agadir 80% keys remain U after witness retry and a fresh solve.
- Thermal: `cohort|volvo_475|casa_agadir|0.8|I1|hot|transmission_respiration` remains U after the corrected charge auditor.
- Portfolio local U: `eactros_600|casa_agadir|0.8|settat_ca`, `eactros_600|casa_agadir|0.8|amskroud_ca,settat_ca`, `volvo_475|casa_agadir|0.5|benguerir_ca,settat_ca`, `volvo_475|casa_agadir|0.5|amskroud_ca,benguerir_ca,settat_ca`.
- Portfolio-terrain: eight `max_seconds` locals on `benguerir_ca,settat_ca` were not repeated.
- HOS-off search optimality remains unresolved by relaxation.
- Pavement grade is not surveyed alignment. No field telemetry.

## Not current physics

S05 historical payload envelope, S06 85% charger table and S07 ablation table are previous-geometry records. They are excluded from corrected-physics claims.

## Charge revalidation

`tables/charge_revalidate.csv` records the corrected-auditor replay. One portfolio local changed U to F: `volvo_475|casa_tangier|0.8|bouznika_cr`. The timeout local `volvo_475|casa_tangier|0.8|bouznika_cr,larache_rt` was then certified by nested replay of that witness. Verified best triple remains {bounds.get('verified_best_triple')}/34 with {bounds.get('n_tied_at_verified_best')} ties; {bounds.get('unresolved_triples')} triples remain unresolved.

Identical timeouts were not repeated.
"""
    (RELEASE / "OUTSTANDING_LIMITATIONS.md").write_text(limitations, encoding="utf-8")
    print_proof(proof_pngs, RELEASE / "print_proof.pdf")

    zip_path = ART / "astra_review_release.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in RELEASE.rglob("*"):
            if p.is_file():
                zf.write(p, Path("release") / p.relative_to(RELEASE))

    pack = ART / "astra_review_review_pack"
    if pack.exists():
        shutil.rmtree(pack)
    pack.mkdir(parents=True, exist_ok=True)
    for stem in main_stems + [s for s in supp_stems if not s.startswith("H")]:
        copy_if(fig / f"{stem}_preview1600.png", pack / "previews" / f"{stem}_preview1600.png")
        copy_if(fig / f"{stem}_gray_preview.png", pack / "previews" / f"{stem}_gray_preview.png")
    copy_if(RELEASE / "print_proof.pdf", pack / "print_proof.pdf")
    copy_if(RELEASE / "key_results.csv", pack / "key_results.csv")
    copy_if(RELEASE / "review_resolution.csv", pack / "review_resolution.csv")
    copy_if(RUN / "case_ledger.csv", pack / "case_ledger.csv")
    copy_if(ART / "unit.xml", pack / "test_logs" / "unit.xml")
    copy_if(ART / "integration.xml", pack / "test_logs" / "integration.xml")
    copy_if(ART / "skip_unit.json", pack / "test_logs" / "skip_unit.json")
    copy_if(ART / "skip_integration.json", pack / "test_logs" / "skip_integration.json")
    copy_if(RUN / "lightweight.xml", pack / "test_logs" / "lightweight.xml")
    copy_if(RUN / "validator-report.json", pack / "test_logs" / "validator-report.json")
    copy_if(RUN / "figure_rebuild_compare.json", pack / "figure_rebuild_compare.json")
    if reserve15_path is not None:
        unresolved = [r for r in read_csv(reserve15_path) if r.get("disposition") == "U"]
        write_csv(pack / "unresolved_reserve15.csv", unresolved or [{"physical_key": "", "reason": "none"}])
    copy_if(first_existing(RUN / "figure_qa.csv", ART / "phase4" / "figure_qa.csv") or Path("missing"), pack / "figure_qa.csv")
    contact = pack / "contact_sheet.html"
    thumbs = []
    for stem in main_stems:
        thumbs.append(f"<figure><img src='previews/{stem}_preview1600.png' alt='{stem}'><figcaption>{stem}</figcaption></figure>")
    contact.write_text(
        "<!doctype html><html><head><meta charset='utf-8'><title>ASTRA contact sheet</title>"
        "<style>body{font-family:Arial,sans-serif} figure{display:inline-block;width:46%;margin:1%} img{width:100%}</style>"
        "</head><body><h1>ASTRA review contact sheet</h1>" + "".join(thumbs) + "</body></html>",
        encoding="utf-8",
    )
    pack_zip = ART / "astra_review_review_pack.zip"
    if pack_zip.exists():
        pack_zip.unlink()
    with zipfile.ZipFile(pack_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in pack.rglob("*"):
            if p.is_file():
                zf.write(p, Path("review_pack") / p.relative_to(pack))

    checksums = {
        str(p.relative_to(RELEASE)).replace("\\", "/"): {"sha256": sha256(p), "bytes": p.stat().st_size}
        for p in RELEASE.rglob("*")
        if p.is_file()
    }
    (RELEASE / "checksums.json").write_text(json.dumps(checksums, indent=2), encoding="utf-8")
    summary = {
        "release": str(RELEASE),
        "zip": str(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "zip_sha256": sha256(zip_path),
        "review_pack": str(pack_zip),
        "review_pack_bytes": pack_zip.stat().st_size,
        "review_pack_sha256": sha256(pack_zip),
        "n_gallery": len(gallery_items),
        "copied_tables": copied,
    }
    (RUN / "release_build.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
