"""Build DT/MT/RT Markdown table bodies from frozen CSV sources."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from .io_utils import bool_series, df_to_md, load_yaml_scalar
from .paths import (
    CLOSE,
    FC,
    FE,
    I_ORDER,
    MARGIN_KEY,
    PANEL_RECIPROCAL,
    PHYS_KEY_COLS,
    RES,
    RESERVE_FRAC,
    ROOT,
    STRESSED_ODS,
    UNLOCKS,
)
from .verify import margin_bins_unique, unlock_margins_pp

# Reuse validated table builders from the prior publication script.
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))
from build_final_publication_results import (  # noqa: E402
    build_direction_matched_panel,
    build_thermal_t10,
    build_vehicle_table,
    compute_scope_t01,
    compute_vehicle_soc_coverage,
)
from fc_admission import admit_negative_certificate  # noqa: E402
from run_pv_g0_g2_inventories import (  # noqa: E402
    build_coverage_recount,
    build_dispatch_soc_paired,
)


class TableBundle:
    def __init__(self) -> None:
        self.dataset_md = ""
        self.method_md = ""
        self.results_md = ""
        self.verification_md = ""


def _read_csv(p: Path) -> pd.DataFrame:
    return pd.read_csv(p) if p.is_file() else pd.DataFrame()


def build_dt01() -> pd.DataFrame:
    d01 = _read_csv(FE / "tables/dataset/D-T01_data_provenance.csv")
    if len(d01):
        keep = [
            c
            for c in ["name", "url", "access_date", "data_date_or_snapshot", "licence", "intended_use", "limitations"]
            if c in d01.columns
        ]
        return d01[keep] if keep else d01
    # fallback minimal from sources manifest
    src = _read_csv(ROOT / "data/metadata/sources.csv")
    return src.head(20) if len(src) else pd.DataFrame([{"note": "See D-T01_data_provenance.csv"}])


def build_dt02() -> pd.DataFrame:
    stats = _read_csv(FE / "tables/dataset/D-T02_road_network_and_decision_graph_stats.csv")
    if not len(stats):
        return stats
    keep = [
        c
        for c in [
            "network",
            "n_nodes",
            "n_edges",
            "directed_length_km",
            "unique_physical_length_km_approx",
            "undirected_components",
        ]
        if c in stats.columns
    ]
    out = stats[keep].copy()
    # Compact verification footnote counts
    ver = _read_csv(FE / "tables/dataset/D-T02_network_counts_verification.csv")
    if len(ver) and {"metric", "verified"}.issubset(ver.columns):
        note = "; ".join(f"{r.metric}={int(r.verified)}" for _, r in ver.iterrows() if pd.notna(r.verified))
        out.attrs["note"] = note
    return out


def build_dt03() -> pd.DataFrame:
    inv = _read_csv(FE / "tables/dataset/D-T03_od_inventory.csv")
    if not len(inv):
        return inv
    inv = inv.copy()
    excluded = {"fes_oujda", "oujda_fes", "casa_oujda", "oujda_casa"}
    inv["headline_panel"] = ~inv["od_id"].astype(str).isin(excluded)
    keep = [
        c
        for c in [
            "od_id",
            "headline_panel",
            "is_oujda_related",
            "n_path_alts",
            "length_m_shortest",
            "length_m_longest",
            "max_jaccard_vs_shortest",
            "cum_gain_m",
            "cum_loss_m",
            "max_abs_grade",
            "continuity_ok",
        ]
        if c in inv.columns
    ]
    out = inv[keep].copy()
    if "length_m_shortest" in out.columns:
        out["shortest_km"] = (out["length_m_shortest"] / 1000.0).round(1)
        out["longest_km"] = (out["length_m_longest"] / 1000.0).round(1)
        out = out.drop(columns=["length_m_shortest", "length_m_longest"])
    return out


def build_dt04() -> pd.DataFrame:
    cand = _read_csv(FE / "tables/dataset/D-T04_candidate_inventory.csv")
    if not len(cand):
        return cand
    keep = [
        c
        for c in [
            "official_name",
            "travel_direction",
            "name_token",
            "lat",
            "lon",
            "location_match_status",
            "directed_access_status",
            "hgv_access_status",
            "entrance_path_m",
            "exit_path_m",
            "retained_in_headline_candidate_pool",
            "inclusion_exclusion_reason",
        ]
        if c in cand.columns
    ]
    return cand[keep]


def build_dt05() -> pd.DataFrame:
    elev = _read_csv(FE / "tables/dataset/D-T05_elevation_by_mission.csv")
    if len(elev):
        keep = [c for c in elev.columns if c.lower() in {
            "od_id", "route_method", "path_length_m", "cum_gain_m", "cum_loss_m",
            "max_abs_grade", "dem_coverage_frac", "continuity_ok", "n_missing_profiles",
        } or c in elev.columns]
        prefer = [
            c
            for c in [
                "od_id",
                "route_method",
                "path_length_m",
                "cum_gain_m",
                "cum_loss_m",
                "max_abs_grade",
                "dem_coverage_frac",
                "continuity_ok",
            ]
            if c in elev.columns
        ]
        return elev[prefer] if prefer else elev.head(20)
    return elev


def build_dt06() -> pd.DataFrame:
    # Authoritative quality source per publication spec.
    base = _read_csv(FE / "tables/dataset/D-T06_quality_checks.csv")
    if not len(base):
        base = _read_csv(FE / "tables/dataset/D-T06_quality_and_coverage_audit.csv")
    note = pd.DataFrame(
        [
            {
                "check": "grade_discrepancy_note",
                "result": "unresolved sampling/units difference",
                "detail": (
                    "Arc-level audit reports 0 arcs >20% while D-T03 records max_abs_grade≈0.23 "
                    "on shared Casablanca-headed arcs; retain both records."
                ),
            }
        ]
    )
    if len(base):
        # Keep a readable subset of columns if wide
        prefer = [c for c in ["check", "metric", "value", "status", "result", "notes", "detail"] if c in base.columns]
        if prefer:
            base = base[prefer]
        return pd.concat([base, note], ignore_index=True, sort=False)
    return note


def build_dt07() -> pd.DataFrame:
    return pd.DataFrame(
        [
            ("policy_row", "vehicle×OD×soc_scenario×infra", "224 rows R-T37"),
            ("physical_key", "adds numeric soc_frac, payload_kg", "136 distinct keys"),
            ("operationally_served", "bool after replay/HOS", "not raw solver OPTIMAL alone"),
            ("reserve_margin_pp", "100*(min_soc - reserve)", "reserve=0.10; unrounded min_soc"),
            ("infra_tag", "I0–I3 ladder", "I_MAP in protocol"),
            ("missing_TRU_kWh", "—", "NA not zero"),
        ],
        columns=["id_type", "definition", "provenance"],
    )


def build_mt01(panel: pd.DataFrame) -> pd.DataFrame:
    return build_vehicle_table(panel)


def build_mt02() -> pd.DataFrame:
    return _read_csv(FE / "tables/dataset/D-T07_vehicle_battery_refrig_charging_params.csv")


def build_mt03() -> pd.DataFrame:
    row0 = _read_csv(FE / "tables/results/R-T37_matched_corrected_224_panel.csv").iloc[0]
    return pd.DataFrame(
        [
            ("q_kwh", row0.get("q", 2.0), "energy quantum"),
            ("time_step_min", row0.get("time_step_min", 2.0), "discrete step"),
            ("soc_min_reserve", RESERVE_FRAC, "operating reserve"),
            ("deadline_wall_h", row0.get("deadline_wall_h", 20.0), "single-duty scope"),
            ("hos_duty_scope", "SINGLE_DUTY", "panel primary"),
            ("apply_taper", row0.get("apply_taper", True), "CCS taper model"),
        ],
        columns=["parameter", "value", "note"],
    )


def build_mt04() -> pd.DataFrame:
    return pd.DataFrame(
        [
            ("I0", "none", "baseline"),
            ("I1", "y_benguerir_ca", "Benguerir CA (hypothetical)"),
            ("I2", "y_benguerir_ca, y_larache_rt", "add Larache RT"),
            ("I3", "y_benguerir_ca, y_larache_rt, y_benguerir_ac", "add Benguerir AC"),
        ],
        columns=["infra_tag", "installed_y_ids", "note"],
    )


def build_mt05(panel: pd.DataFrame) -> pd.DataFrame:
    n_keys = panel.drop_duplicates(PHYS_KEY_COLS).shape[0]
    stressed = ", ".join(sorted(STRESSED_ODS))
    return pd.DataFrame(
        [
            ("headline_ODs", 14, "of 18 constructed"),
            ("policy_rows", len(panel), "14×2×2×4"),
            ("distinct_physical_keys", n_keys, "88 repeats from stressed policy mix"),
            ("payload_kg_primary", 5300, "5.3 t"),
            ("soc_policy", f"80% common; 50% on {stressed}", "stressed_mixed"),
        ],
        columns=["quantity", "value", "note"],
    )


def build_rt01(panel: pd.DataFrame, cov: pd.DataFrame) -> pd.DataFrame:
    out = cov[
        [
            "infra_tag",
            "n_policy_rows_served",
            "denom_policy_rows",
            "n_distinct_keys_served",
            "denom_distinct_keys",
            "installed_ids",
        ]
    ].copy()
    out["policy_pct"] = (out["n_policy_rows_served"] / out["denom_policy_rows"] * 100).round(1)
    out["key_pct"] = (out["n_distinct_keys_served"] / out["denom_distinct_keys"] * 100).round(1)
    # Append vehicle×policy OD coverage (served / 14)
    vsc = compute_vehicle_soc_coverage(panel)
    rows = []
    for _, r in out.iterrows():
        rows.append(
            {
                "block": "aggregate",
                "vehicle_or_scope": "all",
                "soc_scenario": "—",
                "infra_tag": r.infra_tag,
                "served": int(r.n_policy_rows_served),
                "denominator": int(r.denom_policy_rows),
                "pct": float(r.policy_pct),
                "note": f"distinct keys {int(r.n_distinct_keys_served)}/{int(r.denom_distinct_keys)}",
            }
        )
    for _, r in vsc.iterrows():
        rows.append(
            {
                "block": "vehicle_od",
                "vehicle_or_scope": r.vehicle_key,
                "soc_scenario": r.soc_scenario,
                "infra_tag": r.infra_tag,
                "served": int(r.n_ods_served),
                "denominator": 14,
                "pct": round(100.0 * float(r.n_ods_served) / 14.0, 1),
                "note": "served directional ODs / 14",
            }
        )
    return pd.DataFrame(rows)


def build_rt02(panel: pd.DataFrame) -> pd.DataFrame:
    """Complete directional outcomes + first-served compression (nesting-verified in figure)."""
    rows = []
    for od in PANEL_RECIPROCAL:
        for od_id in od:
            for veh in sorted(panel["vehicle_key"].unique()):
                for scen in ["common_soc_80", "stressed_mixed"]:
                    first = "—"
                    ladder = []
                    for infra in I_ORDER:
                        hit = panel[
                            (panel.od_id == od_id)
                            & (panel.vehicle_key == veh)
                            & (panel.soc_scenario == scen)
                            & (panel.infra_tag == infra)
                        ]
                        if not len(hit):
                            ladder.append("missing")
                            continue
                        served = bool(bool_series(hit["operationally_served"]).iloc[0])
                        ladder.append("served" if served else "no")
                        if served and first == "—":
                            first = infra
                    rows.append(
                        {
                            "od_id": od_id,
                            "vehicle": veh,
                            "soc_scenario": scen,
                            "first_served": first,
                            "I0": ladder[0],
                            "I1": ladder[1],
                            "I2": ladder[2],
                            "I3": ladder[3],
                        }
                    )
    return pd.DataFrame(rows)


def build_rt03(unlocks: pd.DataFrame) -> pd.DataFrame:
    u = unlocks.copy()
    u["reserve_margin_pp"] = unlock_margins_pp(u, RESERVE_FRAC)
    cols = [
        "pair_id",
        "vehicle_key",
        "od_id",
        "soc_frac",
        "pred_infra",
        "succ_infra",
        "delta_site",
        "succ_replay_min_soc",
        "reserve_margin_pp",
        "succ_replay_arrival_soc",
        "claim_level",
    ]
    return u[[c for c in cols if c in u.columns]]


def build_rt04(traces: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(traces)


def build_rt05(r28: pd.DataFrame) -> pd.DataFrame:
    if not len(r28):
        return r28
    keep = [
        "vehicle_key", "od_id", "payload_kg", "soc_frac", "infra_tag",
        "status", "operationally_served", "solver_status",
    ]
    return r28[[c for c in keep if c in r28.columns]]


def build_rt06(r17: pd.DataFrame, r43: pd.DataFrame, grid: pd.DataFrame) -> pd.DataFrame:
    t10 = build_thermal_t10(r17, r43)
    if len(grid):
        g = grid.copy()
        g.insert(0, "section", "grid_sensitivity")
        return pd.concat([t10, g], ignore_index=True, sort=False)
    return t10


def build_rt07(margins: pd.DataFrame) -> pd.DataFrame:
    ms = margins[bool_series(margins["operationally_served"])].drop_duplicates(MARGIN_KEY)
    pp = ms["reserve_margin_pp"].astype(float)
    return pd.DataFrame(
        [
            ("n_unique_served", len(ms)),
            ("min_pp", pp.min()),
            ("median_pp", pp.median()),
            ("q25_pp", pp.quantile(0.25)),
            ("q75_pp", pp.quantile(0.75)),
            ("n_lt_2pp", (pp < 2).sum()),
            ("n_lt_5pp", (pp < 5).sum()),
        ],
        columns=["metric", "value"],
    )


def build_rt08(terrain: pd.DataFrame, fixed: pd.DataFrame) -> pd.DataFrame:
    parts = []
    if len(terrain):
        parts.append(terrain.groupby("outcome_cell").size().reset_index(name="n_reopt_cells"))
    if len(fixed):
        parts.append(
            fixed.groupby("replay_ok").size().reset_index(name="n_fixed_cells").rename(
                columns={"replay_ok": "outcome_cell"}
            )
        )
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def build_rt09(panel: pd.DataFrame) -> pd.DataFrame:
    """Compact sensitivity findings (not filename inventories)."""
    rows = [
        {
            "family": "Reserve margin (97 unique served keys)",
            "finding": "10 / 11 / 76 keys in <2 / [2,5) / ≥5 pp; all 7 unlocks <5 pp",
            "source": "R-T44 + STRICT_INFRA_UNLOCKS",
        },
        {
            "family": "Reserve boundary (corrected)",
            "finding": "Selected missions 4/4 served at 10% reserve; 1/4 at 15%. Step-6: reopt can serve when fixed itinerary fails (0/8 replay)",
            "source": "R-T34 corrected + STEP6_RESERVE_FIRST_FAILURE",
        },
        {
            "family": "Charge-power derate (85%)",
            "finding": "eActros 50%: 64→74 min; eActros 80%: 30→36 min with wait 16→10 (Σ46); Volvo 80%: 54→62 min; all still served",
            "source": "R-T36 / STEP7_CHARGING_DERATE_PRESERVED",
        },
        {
            "family": "Corridor energy intensity",
            "finding": "11 jointly served I3·80%·5.3 t ODs; corridor deltas ≫ vehicle deltas; Marrakech→Agadir uses different drive-arc sequences",
            "source": "B3 certified traces + energy_account",
        },
        {
            "family": "Battery capacity controls",
            "finding": "Equal discrete dispatchable 332 kWh: all 4 D2 cells served; 600 kWh pack is hypothetical",
            "source": "D2_EQUAL_DISPATCHABLE_SOLVES",
        },
        {
            "family": "Vehicle physics (unequal Δ)",
            "finding": "eActros Casa→Marrakech 80%: Crr+20% ≈ −4.05 pp min SOC; all five configs remain served",
            "source": "R-T41",
        },
        {
            "family": "Thermal grid (hot)",
            "finding": "Charge duration +2 min in matched pairs; no feasibility reversal",
            "source": "THERMAL_GRID_SENSITIVITY",
        },
        {
            "family": "Terrain MA30/MA90",
            "finding": "20 matched reopt keys: both_served=3, ma90_only=2, neither=15; fixed itinerary 8/18 pass",
            "source": "TERRAIN_MATCHED_REOPT + FIXED_ITINERARY",
        },
        {
            "family": "Payload–SOC–infra",
            "finding": "64 R-T28c cells: 15 verified served, 48 restricted infeasible, 1 LIMIT; no interpolated frontier",
            "source": "R-T28c",
        },
        {
            "family": "Settat vs Benguerir (D3 conservative)",
            "finding": "3 Volvo 50% pairs @ 236 kWh: 0 jointly served — categorical only, no paired cost/energy deltas",
            "source": "D3_PAIRED_DELTAS + D3_COST_CLAIM_SCOPE",
        },
    ]
    return pd.DataFrame(rows)


def build_rt10(panel: pd.DataFrame) -> pd.DataFrame:
    b3_path = CLOSE / "phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
    neg_path = RES / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv"
    energy_path = FC / "g5_energy/INDEPENDENT_ANALYTICAL_CHECKS.csv"
    b3 = _read_csv(b3_path)
    n_b3 = int(bool_series(b3["verified_feasible_witness"]).sum()) if len(b3) else 0
    n_hos = (
        int(bool_series(b3["hos_audit_ok_current"]).sum())
        if len(b3) and "hos_audit_ok_current" in b3.columns
        else None
    )
    b2_sum = CLOSE / "phase_b/oracle/B2_BENCHMARK_SUMMARY.json"
    b2_agree, b2_n = 0, 0
    if b2_sum.is_file():
        b2j = json.loads(b2_sum.read_text(encoding="utf-8"))
        b2_agree = int(b2j.get("n_agree", 0))
        b2_n = int(b2j.get("n_cases", 0))
    neg_ok, neg_n = 0, 0
    if neg_path.is_file():
        neg = pd.read_csv(neg_path)
        neg_n = len(neg)
        for r in neg.to_dict(orient="records"):
            ok, _ = admit_negative_certificate(r)
            if ok:
                neg_ok += 1
    energy = _read_csv(energy_path)
    rows = [
        ("B3 verified witnesses", f"{n_b3}/{len(b3) if len(b3) else 0}", "not optimality proofs"),
        ("B3 HOS audit ok", f"{n_hos}/{len(b3) if len(b3) else 0}", "served-key replay"),
        ("B2 oracle agree", f"{b2_agree}/{b2_n}", "nonlinear charging benchmark"),
        ("G1 admitted negatives", f"{neg_ok}/{neg_n}", "restricted INFEASIBLE"),
        ("Fresh primary optimality proofs", "0", "none in freeze"),
    ]
    if len(energy):
        for veh in energy["vehicle_key"].unique():
            flat = energy[(energy.vehicle_key == veh) & (energy.case == "flat_no_wind_1km")]
            if len(flat):
                rows.append(
                    (f"Analytical flat kWh/km {veh}", float(flat["kwh_per_km"].iloc[0]), "not field validation")
                )
    return pd.DataFrame(rows, columns=["check", "result", "qualification"])


def assemble_markdown(bundle: TableBundle, panels: dict[str, pd.DataFrame]) -> TableBundle:
    bundle.dataset_md = "\n\n".join(
        [
            "## DT01 — Data provenance\n\n" + df_to_md(panels["dt01"]),
            "## DT02 — Network and decision graph statistics\n\n" + df_to_md(panels["dt02"]),
            "## DT03 — Full directional OD inventory (18 rows)\n\n" + df_to_md(panels["dt03"]),
            "## DT04 — Directional candidate inventory\n\n" + df_to_md(panels["dt04"]),
            "## DT05 — Environment (elevation / weather)\n\n" + df_to_md(panels["dt05"]),
            "## DT06 — Quality audit and grade discrepancy note\n\n" + df_to_md(panels["dt06"]),
            "## DT07 — Schema and identifier conventions\n\n" + df_to_md(panels["dt07"]),
        ]
    )
    bundle.method_md = "\n\n".join(
        [
            "## MT01 — Vehicle parameters\n\n" + df_to_md(panels["mt01"]),
            "## MT02 — Refrigeration / thermal parameters\n\n" + df_to_md(panels["mt02"]),
            "## MT03 — Solver and operating constraints\n\n" + df_to_md(panels["mt03"]),
            "## MT04 — Infrastructure ladder\n\n" + df_to_md(panels["mt04"]),
            "## MT05 — Experimental design\n\n" + df_to_md(panels["mt05"]),
        ]
    )
    bundle.results_md = "\n\n".join(
        [
            "## RT01 — Infrastructure coverage (aggregate + vehicle OD / 14)\n\n"
            + df_to_md(panels["rt01"])
            + "\n\n*Em dash (—) marks unavailable quantities. Aggregate uses policy-row and distinct-key denominators; vehicle block uses 14 headline ODs.*",
            "## RT02 — Directional feasibility and first-served infrastructure\n\n" + df_to_md(panels["rt02"]),
            "## RT03 — Seven strict infrastructure unlocks\n\n" + df_to_md(panels["rt03"], float_fmt="{:.6g}"),
            "## RT04 — Operational itinerary and energy balance (unlock witnesses)\n\n"
            + df_to_md(panels["rt04"])
            + "\n\n*Auxiliaries and refrigeration are split into driving vs stationary. "
            "`E_aux_total` / `E_refrig_total` are mission totals; do not treat driving-only columns as totals. "
            "Balance residual uses recorded initial SOC × usable pack energy.*",
            "## RT05 — Payload / SOC / infrastructure tested outcomes (R-T28c)\n\n" + df_to_md(panels["rt05"]),
            "## RT06 — Matched thermal comparisons\n\n" + df_to_md(panels["rt06"]),
            "## RT07 — Reserve-margin statistics (97 unique served keys)\n\n" + df_to_md(panels["rt07"]),
            "## RT08 — Terrain robustness (separate denominators)\n\n" + df_to_md(panels["rt08"]),
            "## RT09 — Sensitivity findings\n\n" + df_to_md(panels["rt09"]),
        ]
    )
    bundle.verification_md = (
        "# Verification tables\n\n"
        "## VT01 — Mathematical, operational and analytical verification\n\n"
        + df_to_md(panels["rt10"])
        + "\n\n*Restricted-model feasibility is not field feasibility. DEM grades are not pavement surveys.*"
    )
    return bundle


def load_all_tables(panel: pd.DataFrame | None = None) -> tuple[TableBundle, dict[str, pd.DataFrame]]:
    if panel is None:
        panel = pd.read_csv(FE / "tables/results/R-T37_matched_corrected_224_panel.csv")
    cov = build_coverage_recount(panel)
    unlocks = pd.read_csv(UNLOCKS)
    margins = pd.read_csv(FE / "tables/results/R-T44_operating_margins.csv")
    terrain = pd.read_csv(FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv")
    fixed = pd.read_csv(FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    r28 = _read_csv(FE / "tables/results/R-T28c_authoritative_payload_envelope.csv")
    r17 = _read_csv(FE / "tables/results/R-T17_refrigeration_controlled.csv")
    r43 = _read_csv(FE / "tables/results/R-T43b_merged_thermal_adverse_step8.csv")
    grid = _read_csv(FC / "g4_thermal/THERMAL_GRID_SENSITIVITY.csv")

    from publication_viz.energy_account import EnergyAccountError, account_unlock  # noqa: PLC0415

    trace_rows: list[dict[str, Any]] = []
    for _, u in unlocks.iterrows():
        usable = 600.0 if "eactros" in str(u["vehicle_key"]) else 475.0
        try:
            acc = account_unlock(str(u["pair_id"]), usable_kwh=usable)
        except (EnergyAccountError, KeyError, FileNotFoundError, ValueError):
            continue
        trace_rows.append(
            {
                "pair_id": u["pair_id"],
                "vehicle": u["vehicle_key"],
                "od_id": u["od_id"],
                "dep_soc": float(u["soc_frac"]),
                "infra": u["succ_infra"],
                "distance_km": round(float(acc["distance_km"]), 3),
                "drive_min": round(float(acc["drive_min"]), 1),
                "charge_min": round(float(acc["charge_min"]), 1),
                "wait_min": round(float(acc["wait_min"]), 1),
                "E_traction_kWh": round(float(acc["traction_kwh"]), 2),
                "E_regen_kWh": round(float(acc["regen_credit_kwh"]), 2),
                "E_aux_drive_kWh": round(float(acc["aux_drive_kwh"]), 2),
                "E_aux_stat_kWh": round(float(acc["aux_stationary_kwh"]), 2),
                "E_aux_total_kWh": round(float(acc["aux_total_kwh"]), 2),
                "E_refrig_drive_kWh": round(float(acc["refrig_drive_kwh"]), 3),
                "E_refrig_stat_kWh": round(float(acc["refrig_stationary_kwh"]), 3),
                "E_refrig_total_kWh": round(float(acc["refrig_total_kwh"]), 3),
                "E_net_kWh": round(float(acc["net_accounted_kwh"]), 2),
                "E_charged_kWh": round(float(acc["charged_kwh"]), 1),
                "intensity_kWh_per_km": round(float(acc["intensity_kwh_per_km"]), 3),
                "balance_resid_kWh": round(float(acc["balance_residual_kwh"]), 6),
                "arrival_SOC": round(float(u["succ_replay_arrival_soc"]), 4),
                "min_SOC": round(float(u["succ_replay_min_soc"]), 4),
            }
        )

    panels = {
        "dt01": build_dt01(),
        "dt02": build_dt02(),
        "dt03": build_dt03(),
        "dt04": build_dt04(),
        "dt05": build_dt05(),
        "dt06": build_dt06(),
        "dt07": build_dt07(),
        "mt01": build_mt01(panel),
        "mt02": build_mt02(),
        "mt03": build_mt03(),
        "mt04": build_mt04(),
        "mt05": build_mt05(panel),
        "rt01": build_rt01(panel, cov),
        "rt02": build_rt02(panel),
        "rt03": build_rt03(unlocks),
        "rt04": build_rt04(trace_rows),
        "rt05": build_rt05(r28),
        "rt06": build_rt06(r17, r43, grid),
        "rt07": build_rt07(margins),
        "rt08": build_rt08(terrain, fixed),
        "rt09": build_rt09(panel),
        "rt10": build_rt10(panel),
    }
    bundle = assemble_markdown(TableBundle(), panels)
    return bundle, panels