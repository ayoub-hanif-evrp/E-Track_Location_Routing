#!/usr/bin/env python3
"""Phase C4 — two matched terrain robustness products (closeout successor).

Product A: MA30 vs MA90 on the frozen 40-cell inventory (20 physical keys).
Product B: stored vs MA30 vs MA90 with R-T37 stored alignment via canonical
effective-station keys (not literal installed strings).
Does not overwrite historical STEP6_ROBUSTNESS_BOUNDS.* .
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4"
STEP6 = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step6"
INV = STEP6 / "STEP6_MATCHED_PANEL_INVENTORY.csv"
REOPT = STEP6 / "STEP6_MATCHED_TERRAIN_REOPT.csv"
REPLAY = STEP6 / "STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv"
PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
LEDGER = ROOT / "results/final_evidence/FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv"
PRIMARY_ODS = ("casa_agadir", "agadir_casa", "casa_marrakech")


def _canon_installed(cell: Any) -> str:
    if cell is None or (isinstance(cell, float) and math.isnan(cell)):
        return ""
    s = str(cell).strip()
    if not s or s.lower() == "none":
        return ""
    if s.startswith("[") and s.endswith("]"):
        try:
            parts = [str(x).strip() for x in json.loads(s.replace("'", '"'))]
            return ",".join(sorted(p for p in parts if p))
        except Exception:  # noqa: BLE001
            pass
    parts = [x.strip() for x in s.split(",") if x.strip()]
    return ",".join(sorted(parts))


def _phys_key(vehicle: str, od: str, soc: float, installed_canon: str) -> str:
    return f"{vehicle}|{od}|{float(soc):.1f}|{installed_canon}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = pd.read_csv(INV)
    primary = inv[inv["phase"] == "primary_matched_reopt"].copy()
    primary["installed_canon"] = primary["installed"].map(_canon_installed)
    primary["soc_frac"] = primary["soc_frac"].astype(float)
    phys = primary.drop_duplicates(
        ["vehicle_key", "od_id", "soc_frac", "installed_canon"]
    )
    assert len(primary) == 40, len(primary)
    assert len(phys) == 20, len(phys)

    reopt = pd.read_csv(REOPT)
    reopt["installed_canon"] = reopt["installed"].map(_canon_installed)
    reopt["soc_frac"] = reopt["soc_frac"].astype(float)
    reopt["served"] = reopt["operationally_served"].fillna(False).astype(bool)

    # --- Product A: MA30 vs MA90 ---
    rows_a: list[dict[str, Any]] = []
    for r in phys.itertuples():
        g = reopt[
            (reopt["vehicle_key"] == r.vehicle_key)
            & (reopt["od_id"] == r.od_id)
            & (reopt["soc_frac"] == float(r.soc_frac))
            & (reopt["installed_canon"] == r.installed_canon)
        ]
        m30 = g[g["terrain_profile_version"] == "glo30_ma30"]
        m90 = g[g["terrain_profile_version"] == "glo30_ma90"]
        s30 = bool(m30.iloc[0]["served"]) if len(m30) == 1 else None
        s90 = bool(m90.iloc[0]["served"]) if len(m90) == 1 else None
        st30 = str(m30.iloc[0]["status"]) if len(m30) == 1 else None
        st90 = str(m90.iloc[0]["status"]) if len(m90) == 1 else None
        if s30 is None or s90 is None:
            cell = "unresolved_missing"
        elif s30 and s90:
            cell = "both_served"
        elif s30 and not s90:
            cell = "ma30_only"
        elif s90 and not s30:
            cell = "ma90_only"
        else:
            cell = "neither"
        rows_a.append(
            {
                "physical_key": _phys_key(
                    r.vehicle_key, r.od_id, float(r.soc_frac), r.installed_canon
                ),
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "installed_canon": r.installed_canon,
                "ma30_served": s30,
                "ma90_served": s90,
                "ma30_status": st30,
                "ma90_status": st90,
                "outcome_cell": cell,
                "evidence_ma30": str(m30.iloc[0]["trace_path"]) if len(m30) == 1 else None,
                "evidence_ma90": str(m90.iloc[0]["trace_path"]) if len(m90) == 1 else None,
            }
        )
    a_df = pd.DataFrame(rows_a)
    a_df.to_csv(OUT / "C4_MA30_VS_MA90_MATCHED.csv", index=False, lineterminator="\n")
    counts_a = a_df["outcome_cell"].value_counts(dropna=False).to_dict()
    per_od_a = (
        a_df.groupby(["od_id", "outcome_cell"]).size().unstack(fill_value=0).to_dict()
    )

    # --- Product B: stored (R-T37) vs MA30 vs MA90 ---
    panel = pd.read_csv(PANEL)
    panel = panel[panel["od_id"].isin(PRIMARY_ODS)].copy()
    # Prefer infra_tag mapping to installed via same strings used in inventory
    if "installed" not in panel.columns and "infra_tag" in panel.columns:
        # Derive from infra when needed — R-T37 uses infra_tag; join on vehicle/od/soc + effective sites from inventory
        panel["installed_canon"] = ""
    else:
        panel["installed_canon"] = panel.get("installed", pd.Series([""] * len(panel))).map(
            _canon_installed
        )
    panel["soc_frac"] = panel["soc_frac"].astype(float)
    # Build stored map: for each inventory physical key, take panel row(s) with same vehicle/od/soc
    # and matching installed_canon when panel has installed; else match via infra_tag_representative
    inv_map = primary.drop_duplicates(
        ["vehicle_key", "od_id", "soc_frac", "installed_canon"]
    )[
        ["vehicle_key", "od_id", "soc_frac", "installed_canon", "infra_tag_representative"]
    ]

    rows_b: list[dict[str, Any]] = []
    for r in inv_map.itertuples():
        pk = _phys_key(r.vehicle_key, r.od_id, float(r.soc_frac), r.installed_canon)
        # Stored from panel: match vehicle/od/soc and (installed_canon or infra_tag)
        cand = panel[
            (panel["vehicle_key"] == r.vehicle_key)
            & (panel["od_id"] == r.od_id)
            & (panel["soc_frac"] == float(r.soc_frac))
        ]
        stored_served = None
        stored_status = None
        stored_missing = True
        identity_ok = True
        # Fail closed: require exact infra_tag and/or installed_canon; never fall back
        # to broader vehicle/od/soc-only matches.
        if r.infra_tag_representative and "infra_tag" in cand.columns:
            cand2 = cand[cand["infra_tag"].astype(str) == str(r.infra_tag_representative)]
            if cand2.empty:
                identity_ok = False
            else:
                cand = cand2
        elif r.infra_tag_representative:
            identity_ok = False
        if identity_ok and r.installed_canon and "installed" in panel.columns:
            cand3 = cand[cand["installed"].map(_canon_installed) == r.installed_canon]
            if cand3.empty:
                identity_ok = False
            else:
                cand = cand3
        if identity_ok and not cand.empty and len(cand) == 1:
            stored_missing = False
            if "operationally_served" in cand.columns:
                stored_served = bool(cand["operationally_served"].fillna(False).astype(bool).iloc[0])
            elif "status" in cand.columns:
                stored_served = bool(cand.iloc[0]["status"] == "OPTIMAL")
            stored_status = str(cand.iloc[0].get("status", ""))
        elif identity_ok and len(cand) > 1:
            # Ambiguous identity → unresolved, not .any() across infra
            stored_missing = True
            stored_status = "ambiguous_identity"

        g = reopt[
            (reopt["vehicle_key"] == r.vehicle_key)
            & (reopt["od_id"] == r.od_id)
            & (reopt["soc_frac"] == float(r.soc_frac))
            & (reopt["installed_canon"] == r.installed_canon)
        ]
        m30 = g[g["terrain_profile_version"] == "glo30_ma30"]
        m90 = g[g["terrain_profile_version"] == "glo30_ma90"]
        s30 = bool(m30.iloc[0]["served"]) if len(m30) == 1 else None
        s90 = bool(m90.iloc[0]["served"]) if len(m90) == 1 else None

        terrains_present = []
        served_set = set()
        if not stored_missing and stored_served is not None:
            terrains_present.append("stored")
            if stored_served:
                served_set.add("stored")
        if s30 is not None:
            terrains_present.append("glo30_ma30")
            if s30:
                served_set.add("glo30_ma30")
        if s90 is not None:
            terrains_present.append("glo30_ma90")
            if s90:
                served_set.add("glo30_ma90")

        fully_matched = set(terrains_present) >= {"stored", "glo30_ma30", "glo30_ma90"}
        intersection_verified = fully_matched and served_set >= {
            "stored",
            "glo30_ma30",
            "glo30_ma90",
        }
        # Lower bound: verified served in all designated profiles that are present and required
        # Upper bound: no certified exclusion on missing profiles
        missing_profiles = [
            t
            for t in ("stored", "glo30_ma30", "glo30_ma90")
            if t not in terrains_present
        ]
        rows_b.append(
            {
                "physical_key": pk,
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "installed_canon": r.installed_canon,
                "infra_tag_representative": r.infra_tag_representative,
                "stored_served": stored_served,
                "stored_status": stored_status,
                "stored_missing": stored_missing,
                "ma30_served": s30,
                "ma90_served": s90,
                "terrains_present": ",".join(terrains_present),
                "served_terrains": ",".join(sorted(served_set)),
                "missing_profiles": ",".join(missing_profiles),
                "fully_matched_three_profile": fully_matched,
                "robust_intersection_verified_three_profile": intersection_verified,
                "ma30_ma90_both_served": bool(s30 and s90) if s30 is not None and s90 is not None else None,
                "outcome_tuple": (
                    f"stored={'S' if stored_served else ('U' if stored_missing else 'N')}"
                    f"|ma30={'S' if s30 else ('U' if s30 is None else 'N')}"
                    f"|ma90={'S' if s90 else ('U' if s90 is None else 'N')}"
                ),
            }
        )
    b_df = pd.DataFrame(rows_b)
    b_df.to_csv(OUT / "C4_STORED_MA30_MA90_MATCHED.csv", index=False, lineterminator="\n")

    n_full = int(b_df["fully_matched_three_profile"].sum())
    n_inter = int(b_df["robust_intersection_verified_three_profile"].sum())
    n_ma_both = int(a_df["outcome_cell"].eq("both_served").sum())
    n_union_ma = int(a_df["outcome_cell"].isin(["both_served", "ma30_only", "ma90_only"]).sum())

    # Fixed-itinerary robustness (same plan)
    replay = pd.read_csv(REPLAY) if REPLAY.exists() else pd.DataFrame()
    replay_summary = {}
    if not replay.empty:
        replay_summary = {
            "n": int(len(replay)),
            "n_ok": int(replay["replay_ok"].fillna(False).astype(bool).sum()),
            "n_fail": int((~replay["replay_ok"].fillna(False).astype(bool)).sum()),
            "semantics": "same_action_plan_must_pass_all_tested_profile_replays",
        }

    summary = {
        "protocol": "closeout_c4_matched_terrain_bounds",
        "matching_identity": (
            "vehicle_key|od_id|soc_frac|canonical_sorted_installed_ids; "
            "terrain excluded; literal I3 triples quarantined from M2 merge"
        ),
        "m2_dem_processed_policy": "quarantined_from_bounds_merge_literal_string_mismatch",
        "product_a_ma30_vs_ma90": {
            "denominator_physical_keys": int(len(a_df)),
            "inventory_cells": 40,
            "counts": counts_a,
            "per_od": per_od_a,
            "table": "C4_MA30_VS_MA90_MATCHED.csv",
            "semantics": "reoptimization_robustness_any_feasible_itinerary_per_profile",
        },
        "product_b_stored_ma30_ma90": {
            "universe_physical_keys": int(len(b_df)),
            "n_fully_matched_three_profile": n_full,
            "n_robust_intersection_verified_three_profile": n_inter,
            "n_stored_missing": int(b_df["stored_missing"].sum()),
            "table": "C4_STORED_MA30_MA90_MATCHED.csv",
            "lower_bound_intersection": n_inter,
            "upper_bound_note": (
                "Unresolved/missing stored profiles are not counted as infeasible; "
                "possible intersection excludes only certified exclusions."
            ),
        },
        "fixed_itinerary_replay": replay_summary,
        "claim_c08_correction": {
            "previous": "23 keys / 1 both-MA30-MA90 intersection (definition mismatched code requiring stored+MA30+MA90)",
            "corrected_ma30_ma90": {
                "denominator": int(len(a_df)),
                "both_served": counts_a.get("both_served", 0),
                "ma30_only": counts_a.get("ma30_only", 0),
                "ma90_only": counts_a.get("ma90_only", 0),
                "neither": counts_a.get("neither", 0),
                "unresolved_missing": counts_a.get("unresolved_missing", 0),
                "union_at_least_one": n_union_ma,
            },
            "corrected_three_profile": {
                "fully_matched_denominator": n_full,
                "intersection_verified": n_inter,
            },
        },
    }
    (OUT / "C4_MATCHED_BOUNDS_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # Update C08 in claim ledger (wording only)
    if LEDGER.exists():
        led = pd.read_csv(LEDGER)
        mask = led["claim_id"].astype(str) == "C08"
        if mask.any():
            both = counts_a.get("both_served", 0)
            union = n_union_ma
            new_text = (
                f"Terrain robustness (reopt, MA30 vs MA90) on the frozen 20 physical keys "
                f"from the 40-cell inventory: {both} served under both MA30 and MA90, "
                f"{counts_a.get('ma90_only', 0)} MA90-only, {counts_a.get('ma30_only', 0)} MA30-only, "
                f"{counts_a.get('neither', 0)} neither; union at least one = {union}. "
                f"Separate three-profile (stored+MA30+MA90) fully matched keys = {n_full} with "
                f"intersection verified = {n_inter}. Fixed-itinerary robustness is distinct "
                f"(same action plan). Not national coverage."
            )
            led.loc[mask, "finding"] = new_text
            led.loc[mask, "supporting_paths"] = (
                "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4/"
                "C4_MA30_VS_MA90_MATCHED.csv; C4_STORED_MA30_MA90_MATCHED.csv; "
                "C4_MATCHED_BOUNDS_SUMMARY.json"
            )
            led.loc[mask, "scenario_denominator"] = (
                "20 physical keys (40-cell MA30/MA90 inventory); separate three-profile stored alignment"
            )
            led.loc[mask, "limitations"] = (
                "Not national extrapolation; fixed-itinerary robustness distinct from reopt; "
                "C2 road-grade unresolved"
            )
            led.to_csv(LEDGER, index=False, lineterminator="\n")

    print(
        f"C4 A counts={counts_a} B full={n_full} inter={n_inter} "
        f"stored_missing={int(b_df['stored_missing'].sum())}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
