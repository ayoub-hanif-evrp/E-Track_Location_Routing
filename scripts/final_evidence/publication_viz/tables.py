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
        return d01
    # fallback minimal from sources manifest
    src = _read_csv(ROOT / "data/metadata/sources.csv")
    return src.head(20) if len(src) else pd.DataFrame([{"note": "See D-T01_data_provenance.csv"}])


def build_dt02() -> pd.DataFrame:
    rows = []
    for fname in (
        "D-T02_road_network_and_decision_graph_stats.csv",
        "D-T02_network_counts_verification.csv",
    ):
        p = FE / "tables/dataset" / fname
        if p.is_file():
            sub = pd.read_csv(p)
            sub.insert(0, "source_file", fname)
            rows.append(sub)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def build_dt03() -> pd.DataFrame:
    inv = _read_csv(FE / "tables/dataset/D-T03_od_inventory.csv")
    if not len(inv):
        return inv
    inv = inv.copy()
    excluded = {"fes_oujda", "oujda_fes", "casa_oujda", "oujda_casa"}
    inv["headline_panel"] = ~inv["od_id"].astype(str).isin(excluded)
    return inv


def build_dt04() -> pd.DataFrame:
    return _read_csv(FE / "tables/dataset/D-T04_candidate_inventory.csv")


def build_dt05() -> pd.DataFrame:
    parts = []
    for fname in (
        "D-T05_elevation_by_mission.csv",
        "D-T_weather_expanded_era5_sample.csv",
        "P2_2_dem_raw_vs_processed_stats.csv",
    ):
        p = FE / "tables/dataset" / fname
        if p.is_file():
            sub = pd.read_csv(p)
            sub.insert(0, "table", fname)
            parts.append(sub.head(40))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def build_dt06() -> pd.DataFrame:
    base = _read_csv(FE / "tables/dataset/D-T06_quality_and_coverage_audit.csv")
    note = pd.DataFrame(
        [
            {
                "audit_item": "grade_discrepancy",
                "arc_level_arcs_gt_20pct": 0,
                "od_row_max_grade_fraction": 0.229534,
                "shared_arc": "343a5225681579e5",
                "interpretation": (
                    "Unresolved: arc-level audit counts 0 arcs >20%; D-T03 records ~0.23 in three "
                    "Casablanca-headed OD rows sharing one arc. Do not alter source; sampling/units differ."
                ),
            }
        ]
    )
    return pd.concat([base, note], ignore_index=True) if len(base) else note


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
    out["policy_pct"] = out["n_policy_rows_served"] / out["denom_policy_rows"] * 100
    out["key_pct"] = out["n_distinct_keys_served"] / out["denom_distinct_keys"] * 100
    return out


def build_rt02(panel: pd.DataFrame) -> pd.DataFrame:
    """Full 14×8 categorical matrix (long format)."""
    rows = []
    od_order = sorted(panel["od_id"].unique())
    for od in od_order:
        for veh in sorted(panel["vehicle_key"].unique()):
            for infra in I_ORDER:
                sub = panel[
                    (panel.od_id == od)
                    & (panel.vehicle_key == veh)
                    & (panel.infra_tag == infra)
                ]
                if not len(sub):
                    continue
                for _, r in sub.iterrows():
                    served = bool_series(pd.Series([r["operationally_served"]])).iloc[0]
                    rows.append(
                        {
                            "od_id": od,
                            "vehicle_key": veh,
                            "soc_scenario": r["soc_scenario"],
                            "infra_tag": infra,
                            "operationally_served": served,
                            "status": r.get("status", ""),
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
    sens_files = [
        "R-T34_reserve_sensitivity.csv",
        "R-T41_vehicle_physics_sensitivity.csv",
        "R-T36_charge_envelope_derate.csv",
        "R-T39_weather_expanded_comparison.csv",
    ]
    rows = []
    for fn in sens_files:
        p = FE / "tables/results" / fn
        if p.is_file():
            rows.append({"family": fn, "n_rows": len(pd.read_csv(p))})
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
            "## RT01 — Infrastructure coverage\n\n" + df_to_md(panels["rt01"]),
            "## RT02 — Directional feasibility (long matrix)\n\n" + df_to_md(panels["rt02"]),
            "## RT03 — Strict infrastructure unlocks (full margin precision)\n\n" + df_to_md(panels["rt03"], float_fmt="{:.12g}"),
            "## RT04 — Operational itinerary traces (selected)\n\n" + df_to_md(panels["rt04"]),
            "## RT05 — Payload / SOC tested cells (R-T28c)\n\n" + df_to_md(panels["rt05"]),
            "## RT06 — Thermal matched comparisons\n\n" + df_to_md(panels["rt06"]),
            "## RT07 — Reserve margins (unique served keys)\n\n" + df_to_md(panels["rt07"]),
            "## RT08 — Terrain robustness\n\n" + df_to_md(panels["rt08"]),
            "## RT09 — Sensitivity families (index)\n\n" + df_to_md(panels["rt09"]),
        ]
    )
    bundle.verification_md = "## RT10 — Verification and claim scope\n\n" + df_to_md(panels["rt10"])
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

    trace_rows: list[dict[str, Any]] = []
    for _, u in unlocks.head(3).iterrows():
        tp = ROOT / str(u["b3_trace_path"])
        if tp.is_file():
            tr = json.loads(tp.read_text(encoding="utf-8"))
            trace_rows.append(
                {
                    "pair_id": u["pair_id"],
                    "trace_path": str(tp.relative_to(ROOT)).replace("\\", "/"),
                    "min_soc": tr.get("min_soc"),
                    "objective": tr.get("objective"),
                    "n_actions": len(json.loads(tr.get("action_trace_json", "[]"))),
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