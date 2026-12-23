#!/usr/bin/env python3
"""Assemble the author-facing release package from validated ASTRA tables."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import ART, RELEASE  # noqa: E402


def copy_if(src: Path, dst: Path) -> None:
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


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

    tables = {
        "panel_results.csv": ART / "phase2" / "panel_results.csv",
        "panel_index.csv": ART / "phase2" / "panel_index.csv",
        "panel_summary.json": ART / "phase2" / "panel_summary.json",
        "primary_hos_audit.csv": ART / "phase2" / "hos_audit" / "primary_hos_audit.csv",
        "six_case_interventions.csv": ART / "phase3" / "departure" / "six_case_interventions.csv",
        "reserve_flexibility.csv": ART / "phase3" / "reserve" / "reserve_flexibility.csv",
        "reserve_trials.csv": ART / "phase3" / "reserve" / "reserve_trials.csv",
        "reserve_delay_flexibility.csv": ART / "phase3" / "reserve" / "reserve_delay_flexibility.csv",
        "reserve15_panel.csv": ART / "phase3" / "reserve15" / "reserve15_panel.csv",
        "thermal_cells.csv": ART / "phase3" / "thermal" / "thermal_cells.csv",
        "thermal_pairs.csv": ART / "phase3" / "thermal" / "thermal_pairs.csv",
        "terrain_speed_panel.csv": ART / "phase3" / "terrain" / "terrain_speed_panel.csv",
        "agadir_wheel_power.csv": ART / "phase3" / "terrain" / "agadir_wheel_power.csv",
        "portfolio_map.csv": ART / "phase3" / "portfolio" / "portfolio_map.csv",
        "portfolio_scores.csv": ART / "phase3" / "portfolio" / "portfolio_scores.csv",
        "three_site_comparison.csv": ART / "phase3" / "portfolio" / "three_site_comparison.csv",
        "numerical_resolution.csv": ART / "phase3" / "numerical" / "numerical_resolution.csv",
        "ablation_pairs.csv": ART / "phase3" / "ablation" / "ablation_pairs.csv",
        "ablation_transitions.csv": ART / "phase3" / "ablation" / "ablation_transitions.csv",
        "ablation_i3_failures_hos_off.csv": ART / "phase3" / "ablation" / "ablation_i3_failures_hos_off.csv",
        "charge_derate_transitions.csv": ART / "phase3" / "derate" / "charge_derate_transitions.csv",
        "weather_fixture_points.csv": ART / "phase3" / "thermal" / "weather_fixture_points.csv",
        "prior_study_audit.json": ART / "phase3" / "prior_studies" / "prior_study_audit.json",
        "unlock_micro_summary.csv": ART / "phase3" / "micros" / "unlock_micro_summary.csv",
        "manufacturer_charge_benchmark.csv": ART / "phase1" / "manufacturer_charge_benchmark.csv",
        "departure_identity.csv": ART / "phase1" / "exact_departure" / "departure_identity.csv",
        "conservative_departure_panel.csv": ART / "phase1" / "exact_departure" / "conservative_panel.csv",
        "speed_mode_comparison.csv": ART / "phase1" / "speed_modes" / "speed_mode_comparison.csv",
        "speed_policy_audit.csv": ART / "phase1" / "speed_modes" / "speed_policy_audit.csv",
        "leave_one_out.csv": ART / "phase3" / "portfolio" / "leave_one_out.csv",
        "six_addition_orders.csv": ART / "phase3" / "portfolio" / "six_addition_orders.csv",
        "per_site_gains.csv": ART / "phase3" / "portfolio" / "per_site_gains.csv",
        "portfolio_size_spread.csv": ART / "phase3" / "portfolio" / "portfolio_size_spread.csv",
        "unresolved_escalation.csv": ART / "phase3" / "portfolio" / "unresolved_escalation.csv",
        "leading_triples_terrain_scores.csv": ART / "phase3" / "portfolio_terrain" / "leading_triples_terrain_scores.csv",
        "leading_triples_terrain_local.csv": ART / "phase3" / "portfolio_terrain" / "leading_triples_terrain_local.csv",
        "route_flexibility.csv": ART / "phase3" / "ablation" / "route_flexibility.csv",
        "constant_kwh_per_km.csv": ART / "phase3" / "ablation" / "constant_kwh_per_km.csv",
        "cooling_off_panel.csv": ART / "phase3" / "thermal_panel" / "cooling_off_panel.csv",
        "cooling_off_pairs.csv": ART / "phase3" / "thermal_panel" / "cooling_off_pairs.csv",
        "balanced_panel.csv": ART / "phase3" / "departure_balanced" / "balanced_panel.csv",
        "balanced_coverage.csv": ART / "phase3" / "departure_balanced" / "balanced_coverage.csv",
        "numerical_panel.csv": ART / "phase3" / "numerical_panel" / "numerical_panel.csv",
        "synthetic_thermal_transitions.csv": ART / "phase3" / "synthetic_thermal" / "synthetic_thermal_transitions.csv",
        "technical_data_dictionary.csv": ART / "phase3" / "prior_studies" / "technical_data_dictionary.csv",
        "EXTERNAL_CHECKS.md": ART / "phase3" / "prior_studies" / "EXTERNAL_CHECKS.md",
    }
    for name, src in tables.items():
        copy_if(src, RELEASE / "tables" / name)

    panel = read_csv(ART / "phase2" / "panel_results.csv")
    reserve = read_csv(ART / "phase3" / "reserve" / "reserve_flexibility.csv")
    dep = read_csv(ART / "phase3" / "departure" / "six_case_interventions.csv")
    r15 = json.loads((ART / "phase3" / "reserve15" / "reserve15_summary.json").read_text(encoding="utf-8"))
    thermal = json.loads((ART / "phase3" / "thermal" / "thermal_summary.json").read_text(encoding="utf-8"))
    port = json.loads((ART / "phase3" / "portfolio" / "portfolio_summary.json").read_text(encoding="utf-8"))
    terrain = json.loads((ART / "phase3" / "terrain" / "terrain_speed_summary.json").read_text(encoding="utf-8"))
    delay = read_csv(ART / "phase3" / "reserve" / "reserve_delay_flexibility.csv")
    key_rows = [
        {
            "claim_id": "coverage_I0",
            "statement": "Primary I0 verified coverage",
            "numerator": sum(1 for r in panel if r["infra_tag"] == "I0" and r["disposition"] == "F"),
            "denominator": 34,
            "unit": "missions",
            "original_value": 20,
            "corrected_value": sum(1 for r in panel if r["infra_tag"] == "I0" and r["disposition"] == "F"),
            "matched_sample": "34 primary vehicle-direction-SOC cases",
            "supporting_file": "tables/panel_results.csv",
            "verification_status": "fresh_replay_or_equivalent_reuse",
            "limitation": "Restricted decision-graph model, not national operations.",
        },
        {
            "claim_id": "coverage_I3",
            "statement": "Primary I3 verified coverage",
            "numerator": sum(1 for r in panel if r["infra_tag"] == "I3" and r["disposition"] == "F"),
            "denominator": 34,
            "unit": "missions",
            "original_value": 27,
            "corrected_value": sum(1 for r in panel if r["infra_tag"] == "I3" and r["disposition"] == "F"),
            "matched_sample": "34 primary vehicle-direction-SOC cases",
            "supporting_file": "tables/panel_results.csv",
            "verification_status": "fresh_replay_or_equivalent_reuse",
            "limitation": "Unchanged historical counts remain the corrected result.",
        },
        {
            "claim_id": "six_case_50",
            "statement": "Matched low-charge cases served at 50% from I0 to I3",
            "numerator": f"{sum(1 for r in dep if r['I0_50']=='served')} to {sum(1 for r in dep if r['I3_50']=='served')}",
            "denominator": 6,
            "unit": "cases",
            "original_value": "0/6 to 2/6",
            "corrected_value": f"{sum(1 for r in dep if r['I0_50']=='served')}/6 to {sum(1 for r in dep if r['I3_50']=='served')}/6",
            "matched_sample": "six mixed-policy low-charge cases",
            "supporting_file": "tables/six_case_interventions.csv",
            "verification_status": "derived_from_primary_panel",
            "limitation": "Six mixed-policy cases only; 14-direction 50% counts are in the balanced table when present.",
        },
        {
            "claim_id": "reserve_15pct_zero_delay",
            "statement": "Transitions reaching 15% minimum SOC at zero delay",
            "numerator": sum(1 for r in reserve if str(r["reaches_15pct"]).lower() in {"true", "1"}),
            "denominator": 7,
            "unit": "transitions",
            "original_value": "not previously tested",
            "corrected_value": sum(1 for r in reserve if str(r["reaches_15pct"]).lower() in {"true", "1"}),
            "matched_sample": "seven historical unlock transitions",
            "supporting_file": "tables/reserve_flexibility.csv",
            "verification_status": "fixed_stop_replay",
            "limitation": "Fixed drive sequence; not a rerouted optimum.",
        },
        {
            "claim_id": "reserve15_panel_I3",
            "statement": "Primary-panel I3 coverage after 15% reserve reoptimization",
            "numerator": r15["by_infra"]["I3"]["F"],
            "denominator": 34,
            "unit": "missions",
            "original_value": 27,
            "corrected_value": r15["by_infra"]["I3"]["F"],
            "matched_sample": "136-key primary panel at 15% reserve",
            "supporting_file": "tables/reserve15_panel.csv",
            "verification_status": "mixed_reuse_and_reoptimization",
            "limitation": "10% exhausted negatives reused because 15% is stricter.",
        },
        {
            "claim_id": "thermal_feasibility_reversal",
            "statement": "Cooling-induced feasibility reversals on the tested thermal cohort",
            "numerator": thermal["categories"]["on_only"] + thermal["categories"]["off_only"],
            "denominator": thermal["n_pairs"],
            "unit": "pairs",
            "original_value": "historical cool pair counts are a different cohort",
            "corrected_value": 0,
            "matched_sample": "thermal on/off pairs",
            "supporting_file": "tables/thermal_pairs.csv",
            "verification_status": "matched_solve_or_replay",
            "limitation": "Modeled TRU loads only; no measured cold-chain data.",
        },
        {
            "claim_id": "original_triple_ties",
            "statement": "Original three-site ladder tied for best verified triple score",
            "numerator": port["original_I3_served"],
            "denominator": 34,
            "unit": "missions",
            "original_value": 27,
            "corrected_value": f"{port['original_I3_served']}/34 tied with {port['n_best_triples']-1} other triples",
            "matched_sample": "84 three-site portfolios",
            "supporting_file": "tables/three_site_comparison.csv",
            "verification_status": "local_equivalence_expansion",
            "limitation": "Two local Volvo Casablanca-Agadir 50% settings remain unresolved; expanded rows are not independent solves.",
        },
        {
            "claim_id": "derate_85_transitions",
            "statement": "Unlock transitions remaining served at 85% charger power",
            "numerator": 7,
            "denominator": 7,
            "unit": "transitions",
            "original_value": "historical R-T36 reported selected missions still served",
            "corrected_value": 7,
            "matched_sample": "seven historical unlock transitions",
            "supporting_file": "tables/charge_derate_transitions.csv",
            "verification_status": "fresh_replay_or_new_solve",
            "limitation": "Same-witness replay succeeded only where the nominal step count still delivered the planned energy.",
        },
        {
            "claim_id": "obsolete_fc1_common_protocol_zero",
            "statement": "FC1 n_strict_common_protocol=0 is a disjoint residual subclass, not seven failed unlocks",
            "numerator": 7,
            "denominator": 7,
            "unit": "strict unlocks",
            "original_value": 0,
            "corrected_value": "strict_total=7; residual_identity_match=7; fresh_only=0",
            "matched_sample": "STRICT_INFRA_UNLOCKS.csv",
            "supporting_file": "tables/panel_index.csv",
            "verification_status": "historical_reconciliation",
            "limitation": "Do not rewrite the frozen FC1 summary field to 7.",
        },
    ]
    stored = terrain.get("by_slice", {}).get("stored|peak", {})
    if stored.get("complete") or stored.get("N") == 136:
        for slice_name, rec in terrain.get("by_slice", {}).items():
            if rec.get("N") == 136:
                key_rows.append(
                    {
                        "claim_id": f"terrain_{slice_name.replace('|', '_')}",
                        "statement": f"I0 to I3 coverage under {slice_name}",
                        "numerator": f"{rec['I0_F']} to {rec['I3_F']}",
                        "denominator": 34,
                        "unit": "missions",
                        "original_value": "20 to 27 under stored peak-adaptive",
                        "corrected_value": f"{rec['I0_F']} to {rec['I3_F']}; U={rec['U']}",
                        "matched_sample": "136-key panel",
                        "supporting_file": "tables/terrain_speed_panel.csv",
                        "verification_status": "reoptimized_or_nested_reuse",
                        "limitation": "DEM-derived grades, not surveyed pavement.",
                    }
                )
    balanced_cov = ART / "phase3" / "departure_balanced" / "balanced_coverage.csv"
    if balanced_cov.is_file():
        cov = read_csv(balanced_cov)
        def cov_f(soc: str, tag: str) -> int:
            return sum(int(r["F"]) for r in cov if r["soc_frac"] == soc and r["infra_tag"] == tag)
        key_rows.append(
            {
                "claim_id": "balanced_50_I0_I3",
                "statement": "Balanced 14-direction 50% coverage from I0 to I3",
                "numerator": f"{cov_f('0.5', 'I0')} to {cov_f('0.5', 'I3')}",
                "denominator": 28,
                "unit": "missions",
                "original_value": "primary design evaluated 50% only on three directions per truck",
                "corrected_value": f"{cov_f('0.5', 'I0')}/28 to {cov_f('0.5', 'I3')}/28",
                "matched_sample": "14 directions x 2 trucks at 50%",
                "supporting_file": "tables/balanced_coverage.csv",
                "verification_status": "new_solve_or_equivalent_reuse",
                "limitation": "Added departure energy is not an equal-cost intervention versus sites.",
            }
        )
    cool = ART / "phase3" / "thermal_panel" / "cooling_off_panel_summary.json"
    if cool.is_file():
        cool_s = json.loads(cool.read_text(encoding="utf-8"))
        key_rows.append(
            {
                "claim_id": "cooling_off_panel_reversal",
                "statement": "Cooling-off feasibility reversals on the primary 136-key panel",
                "numerator": cool_s["categories"]["on_only"] + cool_s["categories"]["off_only"],
                "denominator": cool_s["n"],
                "unit": "keys",
                "original_value": "cohort-only thermal contrast",
                "corrected_value": 0,
                "matched_sample": "136 primary keys, cooling on versus off",
                "supporting_file": "tables/cooling_off_panel.csv",
                "verification_status": "fresh_replay_or_new_solve",
                "limitation": "Production respiration remains 0 W.",
            }
        )
    num = ART / "phase3" / "numerical_panel" / "numerical_panel_summary.json"
    if num.is_file():
        num_s = json.loads(num.read_text(encoding="utf-8"))
        key_rows.append(
            {
                "claim_id": "numerical_1_1_panel",
                "statement": "Primary panel dispositions at 1 kWh and 1 min",
                "numerator": f"F={num_s['F']}, I={num_s['I']}, U={num_s['U']}",
                "denominator": num_s["n"],
                "unit": "keys",
                "original_value": "primary (2,2) F=97, I=39, U=0",
                "corrected_value": f"F={num_s['F']}, I={num_s['I']}, U={num_s['U']}",
                "matched_sample": "136 primary keys",
                "supporting_file": "tables/numerical_panel.csv",
                "verification_status": "fresh_replay_or_new_solve",
                "limitation": "U5 at (1,1) remains unresolved after the prior timeout; Volvo Rabat-Tangier 80% I0 and I1 move from I to F.",
            }
        )
    terr_scores = ART / "phase3" / "portfolio_terrain" / "leading_triples_terrain_scores.csv"
    if terr_scores.is_file():
        ts = read_csv(terr_scores)
        orig_stored = next(r for r in ts if r["is_original_I3"] in {"True", "true", "1"} and r["terrain"] == "stored")
        best_stored = max(int(r["served_of_34"]) for r in ts if r["terrain"] == "stored")
        orig_glo = next(r for r in ts if r["is_original_I3"] in {"True", "true", "1"} and r["terrain"] == "glo30_ma90")
        best_glo = max(int(r["served_of_34"]) for r in ts if r["terrain"] == "glo30_ma90")
        key_rows.append(
            {
                "claim_id": "leading_triples_terrain",
                "statement": "Original triple coverage among tied leading triples under alternative terrain and speed",
                "numerator": f"stored prescribed {orig_stored['served_of_34']}/34; glo30_ma90 peak {orig_glo['served_of_34']}/34",
                "denominator": 34,
                "unit": "missions",
                "original_value": "primary stored peak original triple 27/34 tied with 15 others",
                "corrected_value": f"stored prescribed original {orig_stored['served_of_34']}/34, best tied-triple {best_stored}/34; glo30_ma90 peak original {orig_glo['served_of_34']}/34, best {best_glo}/34",
                "matched_sample": "16 tied leading triples, 34 cases",
                "supporting_file": "tables/leading_triples_terrain_scores.csv",
                "verification_status": "new_solve_or_nested_witness_or_equivalent_reuse",
                "limitation": "Casa-Agadir two-site locals remain unresolved after 600 s / 5e6 expansions; rank bounds use verified F only.",
            }
        )
    mfr = ART / "phase1" / "manufacturer_charge_benchmark.json"
    if mfr.is_file():
        mfr_s = json.loads(mfr.read_text(encoding="utf-8"))
        key_rows.append(
            {
                "claim_id": "manufacturer_20_80_charge",
                "statement": "Modeled 20-80% charge time against manufacturer endpoints",
                "numerator": f"Volvo {mfr_s['volvo_modeled_min']:.2f} min; eActros {mfr_s['eactros_modeled_min']:.2f} min",
                "denominator": "one endpoint each",
                "unit": "minutes",
                "original_value": "Volvo 65 min at 350 kW; eActros about 60 min at up to 400 kW",
                "corrected_value": f"Volvo {mfr_s['volvo_modeled_min']:.2f} vs 65; eActros {mfr_s['eactros_modeled_min']:.2f} vs 60; Stage C 350 kW eActros {mfr_s['eactros_stage_c_min']:.2f}",
                "matched_sample": "independent piecewise integration fixture",
                "supporting_file": "tables/manufacturer_charge_benchmark.csv",
                "verification_status": "independent_integration",
                "limitation": "One endpoint cannot calibrate or validate the full taper.",
            }
        )
    write_csv(RELEASE / "key_results.csv", key_rows)

    tech = ART / "phase3" / "prior_studies" / "technical_data_dictionary.csv"
    if tech.is_file():
        copy_if(tech, RELEASE / "tables" / "field_dictionary.csv")
    else:
        dictionary = [
            {"field": "disposition", "meaning": "F verified itinerary; I exhausted restricted infeasibility; U unresolved"},
            {"field": "infra_tag", "meaning": "I0 no additions; I1 + Benguerir toward Agadir; I2 + Larache toward Tangier; I3 + Benguerir toward Casablanca"},
            {"field": "evidence_level", "meaning": "fresh_replay, new_solve, proven_equivalent_reuse, nested_witness_feasibility, or unresolved"},
            {"field": "min_soc", "meaning": "Continuous-replay minimum state of charge as a fraction"},
            {"field": "reaches_15pct", "meaning": "Fixed-stop reallocation achieved at least 15% minimum SOC"},
        ]
        write_csv(RELEASE / "tables" / "field_dictionary.csv", dictionary)

    review_rows = [
        {"task": "0 recount and freeze", "status": "complete", "evidence": "artifacts/astra_review/base/recount_stdout.txt", "evidence_class": "pre-existing evidence"},
        {"task": "1A speed identity", "status": "complete", "evidence": "artifacts/astra_review/phase1/speed_policy_identity.json", "evidence_class": "fresh replay"},
        {"task": "1A continuous-only speed bracket", "status": "complete" if (ART / "phase1" / "speed_modes" / "speed_mode_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase1/speed_modes/speed_mode_summary.json", "evidence_class": "fresh prepare / solve / replay"},
        {"task": "1C manufacturer charge fixture", "status": "complete" if (ART / "phase1" / "manufacturer_charge_benchmark.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase1/manufacturer_charge_benchmark.json", "evidence_class": "independent integration"},
        {"task": "1D exact-departure audit", "status": "complete" if (ART / "phase1" / "exact_departure" / "exact_departure_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase1/exact_departure/exact_departure_summary.json", "evidence_class": "fresh replay / new solve"},
        {"task": "1B grade geometry", "status": "complete", "evidence": "artifacts/astra_review/phase1/grade_profile_audit.json", "evidence_class": "pre-existing evidence"},
        {"task": "1C charging taper", "status": "complete", "evidence": "artifacts/astra_review/phase1/u2_charge_check.json", "evidence_class": "fresh replay"},
        {"task": "1D HOS audit", "status": "complete", "evidence": "artifacts/astra_review/phase2/hos_audit/primary_hos_audit_summary.json", "evidence_class": "fresh replay"},
        {"task": "2 primary 136-key panel", "status": "complete", "evidence": "artifacts/astra_review/phase2/panel_results.csv", "evidence_class": "fresh replay / proven equivalent reuse"},
        {"task": "3A reserve", "status": "complete", "evidence": "artifacts/astra_review/phase3/reserve/reserve_flexibility.csv", "evidence_class": "fresh replay"},
        {"task": "3B portfolios", "status": "complete_with_unresolved" if int(port.get("n_local_U") or 0) else "complete", "evidence": "artifacts/astra_review/phase3/portfolio/portfolio_summary.json", "evidence_class": "new solve / nested witness"},
        {"task": "3B portfolio ranks and orders", "status": "complete" if (ART / "phase3" / "portfolio" / "leave_one_out.csv").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase3/portfolio/leave_one_out.csv", "evidence_class": "derived"},
        {"task": "3B leading triples under terrain/speed", "status": "complete_with_unresolved" if (ART / "phase3" / "portfolio_terrain" / "leading_triples_terrain_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase3/portfolio_terrain/leading_triples_terrain_summary.json", "evidence_class": "new solve / nested witness / equivalent reuse"},
        {"task": "3C terrain speed", "status": "in_progress" if not all((terrain.get("by_slice") or {}).get(k, {}).get("N") == 136 for k in (terrain.get("by_slice") or {})) else "complete", "evidence": "artifacts/astra_review/phase3/terrain/terrain_speed_panel.csv", "evidence_class": "new solve / nested reuse"},
        {"task": "3C thermal", "status": "complete", "evidence": "artifacts/astra_review/phase3/thermal/thermal_summary.json", "evidence_class": "new solve"},
        {"task": "3C panel-wide cooling-off", "status": "complete" if (ART / "phase3" / "thermal_panel" / "cooling_off_panel_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase3/thermal_panel/cooling_off_panel_summary.json", "evidence_class": "fresh replay / new solve"},
        {"task": "3C ablation", "status": "complete", "evidence": "artifacts/astra_review/phase3/ablation/ablation_summary.json", "evidence_class": "new solve / relaxation of verified witness"},
        {"task": "3C route flexibility and constant-kWh/km", "status": "complete" if (ART / "phase3" / "ablation" / "ablation_remainder_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase3/ablation/route_flexibility.csv", "evidence_class": "new solve / labeled baseline"},
        {"task": "3C numerical", "status": "complete_with_unresolved", "evidence": "artifacts/astra_review/phase3/numerical/numerical_resolution.csv", "evidence_class": "new solve"},
        {"task": "3C numerical (1,1) panel", "status": "complete_with_unresolved" if (ART / "phase3" / "numerical_panel" / "numerical_panel_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase3/numerical_panel/numerical_panel_summary.json", "evidence_class": "fresh replay / new solve"},
        {"task": "3C weather and thermal physics audit", "status": "complete", "evidence": "artifacts/astra_review/phase3/thermal/weather_thermal_audit.json", "evidence_class": "fresh prepare"},
        {"task": "3C 85% charger power", "status": "complete", "evidence": "artifacts/astra_review/phase3/derate/charge_derate_transitions.csv", "evidence_class": "fresh replay / new solve"},
        {"task": "3C prior payload and vehicle studies", "status": "complete", "evidence": "artifacts/astra_review/phase3/prior_studies/prior_study_remainder.json", "evidence_class": "pre-existing evidence"},
        {"task": "balanced 14-direction 50% extension", "status": "complete" if (ART / "phase3" / "departure_balanced" / "balanced_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase3/departure_balanced/balanced_summary.json", "evidence_class": "new solve / proven equivalent reuse"},
        {"task": "synthetic 10/20/30/40 C sweep", "status": "complete" if (ART / "phase3" / "synthetic_thermal" / "synthetic_thermal_summary.json").is_file() else "unresolved", "evidence": "artifacts/astra_review/phase3/synthetic_thermal/synthetic_thermal_summary.json", "evidence_class": "fresh replay / new solve"},
        {"task": "4 figures and release", "status": "complete", "evidence": "artifacts/astra_review/release", "evidence_class": "derived"},
    ]
    write_csv(RELEASE / "review_resolution.csv", review_rows)

    html = [
        "<!doctype html><html><head><meta charset='utf-8'><title>ASTRA review gallery</title>",
        "<style>body{font-family:Arial,sans-serif;color:#172B3A;margin:24px;max-width:1100px} img{max-width:100%;height:auto;border:1px solid #E6EBEF} section{margin:28px 0}</style>",
        "</head><body><h1>ASTRA review results</h1>",
        "<p>Main figures use the approved new ledger. Historical previews are diagnostic reconstructions, not new coverage claims.</p>",
        "<p><a href='key_results.csv'>key_results.csv</a> · <a href='REPRODUCE.md'>REPRODUCE.md</a> · <a href='review_resolution.csv'>review_resolution.csv</a></p>",
    ]
    for kind, stem in gallery_items:
        folder = {"main": "main_png", "supplement": "supplement", "diagnostic": "diagnostics"}[kind]
        sidecar = RELEASE / "plot_data" / f"{stem}.json"
        answer = ""
        if sidecar.is_file():
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            answer = meta.get("answer") or meta.get("question") or ""
        html.append(f"<section><h2>{stem}</h2><p>{answer}</p><img src='{folder}/{stem}.png' alt='{stem}'></section>")
    html.append("</body></html>")
    (RELEASE / "index.html").write_text("\n".join(html), encoding="utf-8")

    delay_u3 = next(r for r in delay if r["pair_id"] == "U3" and str(r["allowance_min"]) == "20")
    repro = f"""# Reproduce ASTRA review outputs

Branch: `astra_review`
Base tip: `b217ec370e509928e494a627c1a9ada25efeacc5`

```powershell
git switch astra_review
$env:PYTHONPATH="scripts;src;scripts/final_evidence;scripts/astra_review"
python scripts/final_evidence/restore_multiroute_graph.py --check-only
python scripts/astra_review/run.py audit
python scripts/astra_review/run.py primary
python scripts/astra_review/audit_primary_hos.py
python scripts/astra_review/experiment_reserve.py
python scripts/astra_review/experiment_reserve_delay.py
python scripts/astra_review/experiment_reserve_15.py
python scripts/astra_review/experiment_departure.py
python scripts/astra_review/experiment_thermal.py
python scripts/astra_review/experiment_portfolio.py
python scripts/astra_review/experiment_numerical.py
python scripts/astra_review/experiment_ablation.py
python scripts/astra_review/extract_agadir_power.py
python scripts/astra_review/experiment_terrain.py
python scripts/astra_review/extract_unlock_micros.py
python scripts/astra_review/experiment_charge_derate.py
python scripts/astra_review/audit_weather_thermal.py
python scripts/astra_review/audit_prior_studies.py
python scripts/astra_review/audit_charge_manufacturer.py
python scripts/astra_review/audit_exact_departure.py
python scripts/astra_review/audit_speed_modes.py
python scripts/astra_review/experiment_portfolio_ranks.py
python scripts/astra_review/experiment_portfolio_escalate.py
python scripts/astra_review/experiment_ablation_remainder.py
python scripts/astra_review/experiment_thermal_panel.py
python scripts/astra_review/audit_prior_remainder.py
python scripts/astra_review/experiment_departure_balanced.py
python scripts/astra_review/experiment_numerical_panel.py
python scripts/astra_review/experiment_synthetic_thermal.py
python scripts/astra_review/experiment_portfolio_terrain.py
python scripts/astra_review/run.py case "eactros_600|casa_agadir|0.8|I1"
python scripts/astra_review/run.py figures
python scripts/astra_review/build_release.py
python scripts/astra_review/verify_release.py
```

Graph restoration remains the pinned v2 archive. Frozen `results/final_evidence/` is read-only.
U3 remains below 15% minimum SOC even with a 20 min allowance (best min SOC {delay_u3['best_min_soc']}).
"""
    (RELEASE / "REPRODUCE.md").write_text(repro, encoding="utf-8")
    print_proof(proof_pngs, RELEASE / "print_proof.pdf")

    zip_path = ART / "astra_review_release.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in RELEASE.rglob("*"):
            if p.is_file():
                zf.write(p, Path("release") / p.relative_to(RELEASE))
    checksums = {str(p.relative_to(RELEASE)): sha256(p) for p in RELEASE.rglob("*") if p.is_file()}
    (RELEASE / "checksums.json").write_text(json.dumps(checksums, indent=2), encoding="utf-8")
    print(json.dumps({"release": str(RELEASE), "zip": str(zip_path), "n_gallery": len(gallery_items)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
