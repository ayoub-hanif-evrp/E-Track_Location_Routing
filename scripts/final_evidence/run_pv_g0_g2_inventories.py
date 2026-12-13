#!/usr/bin/env python3
"""Publication-validation G0/G2 inventories from frozen baseline evidence.

Derives scenario-key mapping, coverage recounts, paired infrastructure unlocks,
matched directional SOC tables, dispatch SOC pairs, and negative-key inventory
from the authoritative R-T37 panel — no new solver invocations.

Outputs under results/final_evidence/experiments/publication_validation_2026_12_13/.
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
PV = FE / "experiments/publication_validation_2026_12_13"
PANEL = FE / "tables/results/R-T37_matched_corrected_224_panel.csv"
MARGINS = FE / "tables/results/R-T44_operating_margins.csv"
BASE = FE / "experiments/referee_2026_12_03_stepwise/step1/BASELINE_RECOUNT.json"

I_ORDER = ["I0", "I1", "I2", "I3"]
I_MAP = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}
STRESSED_ODS = {"casa_agadir", "casa_marrakech", "marrakech_agadir"}
RECIPROCAL = [
    ("casa_agadir", "agadir_casa"),
    ("casa_marrakech", "marrakech_casa"),
    ("casa_tangier", "tangier_casa"),
    ("marrakech_agadir", "agadir_marrakech"),
    ("rabat_tangier", "tangier_rabat"),
    ("casa_fes", "fes_casa"),
    ("casa_oujda", "oujda_casa"),
]


def _git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _bool(s: pd.Series) -> pd.Series:
    return s.astype(str).str.lower().isin({"true", "1", "yes"})


def _phys_key(df: pd.DataFrame) -> pd.Series:
    return (
        df["vehicle_key"].astype(str)
        + "|"
        + df["od_id"].astype(str)
        + "|"
        + df["soc_frac"].astype(str)
        + "|"
        + df["payload_kg"].astype(str)
        + "|"
        + df["infra_tag"].astype(str)
    )


def _scenario_key(df: pd.DataFrame) -> pd.Series:
    # Scenario identity includes the historical soc_scenario label when present.
    if "soc_scenario" in df.columns:
        return (
            df["vehicle_key"].astype(str)
            + "|"
            + df["od_id"].astype(str)
            + "|"
            + df["soc_scenario"].astype(str)
            + "|"
            + df["infra_tag"].astype(str)
        )
    return _phys_key(df)


def _write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")


def _write_json(obj: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")


def build_scenario_to_key(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in panel.itertuples(index=False):
        d = r._asdict() if hasattr(r, "_asdict") else dict(zip(panel.columns, r))
        phys = (
            f"{d['vehicle_key']}|{d['od_id']}|{d['soc_frac']}|"
            f"{d['payload_kg']}|{d['infra_tag']}"
        )
        scen = (
            f"{d['vehicle_key']}|{d['od_id']}|"
            f"{d.get('soc_scenario', d['soc_frac'])}|{d['infra_tag']}"
        )
        served = str(d.get("operationally_served", "")).lower() in {"true", "1", "yes"}
        rows.append(
            {
                "scenario_key": scen,
                "physical_key": phys,
                "mission_id": d.get("mission_id"),
                "vehicle_key": d["vehicle_key"],
                "od_id": d["od_id"],
                "soc_frac": float(d["soc_frac"]),
                "soc_scenario": d.get("soc_scenario"),
                "payload_kg": float(d["payload_kg"]),
                "infra_tag": d["infra_tag"],
                "operationally_served": served,
                "status": d.get("status"),
                "certification_status": d.get("certification_status"),
                "is_stressed_od": d["od_id"] in STRESSED_ODS,
                "effective_soc_equals_policy_80": float(d["soc_frac"]) == 0.8,
            }
        )
    return pd.DataFrame(rows)


def build_coverage_recount(panel: pd.DataFrame) -> pd.DataFrame:
    served = _bool(panel["operationally_served"])
    rows = []
    for infra in I_ORDER:
        sub = panel[panel["infra_tag"] == infra]
        s_sub = served[panel["infra_tag"] == infra]
        # 56 policy rows per I (14 OD × 2 veh × 2 SOC policies)
        # 34 distinct physical keys per I under historical definition
        keys = _phys_key(sub)
        key_served = (
            sub.assign(_k=keys, _s=s_sub.values)
            .groupby("_k", as_index=False)["_s"]
            .any()
        )
        rows.append(
            {
                "infra_tag": infra,
                "n_policy_rows": int(len(sub)),
                "n_policy_rows_served": int(s_sub.sum()),
                "denom_policy_rows": 56,
                "n_distinct_keys": int(keys.nunique()),
                "n_distinct_keys_served": int(key_served["_s"].sum()),
                "denom_distinct_keys": 34,
                "installed_ids": ",".join(sorted(I_MAP[infra])),
            }
        )
    out = pd.DataFrame(rows)
    out["policy_served_frac"] = out["n_policy_rows_served"] / out["denom_policy_rows"]
    out["key_served_frac"] = out["n_distinct_keys_served"] / out["denom_distinct_keys"]
    return out


def build_infra_unlocks(panel: pd.DataFrame) -> pd.DataFrame:
    """Paired predecessor/successor transitions at physical-key level (dedup)."""
    # Collapse to one served flag per physical key (any scenario row served).
    p = panel.copy()
    p["_k"] = _phys_key(p)
    p["_s"] = _bool(p["operationally_served"])
    g = (
        p.groupby(
            ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_tag"],
            as_index=False,
        )
        .agg(served=("_s", "any"), n_rows=("_s", "size"))
    )
    # Index by non-infra identity
    base_cols = ["vehicle_key", "od_id", "soc_frac", "payload_kg"]
    piv = g.pivot_table(
        index=base_cols, columns="infra_tag", values="served", aggfunc="max"
    )
    for infra in I_ORDER:
        if infra not in piv.columns:
            piv[infra] = False
    piv = piv.reindex(columns=I_ORDER).fillna(False)

    transitions = [("I0", "I1"), ("I1", "I2"), ("I2", "I3")]
    rows = []
    for pred, succ in transitions:
        for idx, r in piv.iterrows():
            vehicle_key, od_id, soc_frac, payload_kg = idx
            pred_ok = bool(r[pred])
            succ_ok = bool(r[succ])
            unlock = (not pred_ok) and succ_ok
            if not unlock and not ((not pred_ok) and (not succ_ok)):
                # retain only unlocks and still-unserved pairs for inventory; also keep regressions
                if pred_ok and not succ_ok:
                    pass  # regression
                else:
                    continue
            rows.append(
                {
                    "vehicle_key": vehicle_key,
                    "od_id": od_id,
                    "soc_frac": float(soc_frac),
                    "payload_kg": float(payload_kg),
                    "pred_infra": pred,
                    "succ_infra": succ,
                    "pred_served": pred_ok,
                    "succ_served": succ_ok,
                    "is_unlock": unlock,
                    "is_regression": bool(pred_ok and not succ_ok),
                    "pred_installed": ",".join(sorted(I_MAP[pred])),
                    "succ_installed": ",".join(sorted(I_MAP[succ])),
                    "delta_sites": ",".join(sorted(I_MAP[succ] - I_MAP[pred])),
                    "historical_status": (
                        "historical_unlock"
                        if unlock
                        else ("historical_regression" if pred_ok and not succ_ok else "other")
                    ),
                    "claim_level": "historical_model_conditional",
                    "requires_current_paired_cert": True,
                }
            )
    return pd.DataFrame(rows)


def build_direction_matched(panel: pd.DataFrame) -> pd.DataFrame:
    """14×4 coverage at exactly 80% SOC + reciprocal pair table."""
    p80 = panel[panel["soc_frac"].astype(float) == 0.8].copy()
    p80["_s"] = _bool(p80["operationally_served"])
    # One row per vehicle|od|infra at 80%
    g = (
        p80.groupby(["vehicle_key", "od_id", "infra_tag"], as_index=False)
        .agg(
            served=("_s", "any"),
            n_rows=("_s", "size"),
            status=("status", "first"),
            min_soc=("min_soc", "first") if "min_soc" in p80.columns else ("status", "first"),
        )
    )
    rows = []
    for (fwd, rev) in RECIPROCAL:
        for vehicle in sorted(g["vehicle_key"].unique()):
            for infra in I_ORDER:
                f = g[
                    (g.vehicle_key == vehicle)
                    & (g.od_id == fwd)
                    & (g.infra_tag == infra)
                ]
                r = g[
                    (g.vehicle_key == vehicle)
                    & (g.od_id == rev)
                    & (g.infra_tag == infra)
                ]
                f_ok = bool(f["served"].iloc[0]) if len(f) else None
                r_ok = bool(r["served"].iloc[0]) if len(r) else None
                rows.append(
                    {
                        "vehicle_key": vehicle,
                        "forward_od": fwd,
                        "reverse_od": rev,
                        "infra_tag": infra,
                        "forward_served_80": f_ok,
                        "reverse_served_80": r_ok,
                        "binary_symmetric": (
                            None if f_ok is None or r_ok is None else (f_ok == r_ok)
                        ),
                        "asymmetry": (
                            None
                            if f_ok is None or r_ok is None
                            else (f_ok != r_ok)
                        ),
                        "note": "Comparable effective infrastructure treatments; routes/access may differ by direction",
                    }
                )
    return pd.DataFrame(rows)


def build_dispatch_soc_paired(panel: pd.DataFrame) -> pd.DataFrame:
    """Within-OD 50%→80% paired effect on the three stressed ODs."""
    p = panel[panel["od_id"].isin(STRESSED_ODS)].copy()
    p["_s"] = _bool(p["operationally_served"])
    g = (
        p.groupby(
            ["vehicle_key", "od_id", "infra_tag", "soc_frac", "payload_kg"],
            as_index=False,
        )
        .agg(served=("_s", "any"), n_rows=("_s", "size"))
    )
    rows = []
    for (veh, od, infra, payload), sub in g.groupby(
        ["vehicle_key", "od_id", "infra_tag", "payload_kg"]
    ):
        s50 = sub[sub.soc_frac.astype(float) == 0.5]
        s80 = sub[sub.soc_frac.astype(float) == 0.8]
        if s50.empty or s80.empty:
            continue
        ok50 = bool(s50["served"].iloc[0])
        ok80 = bool(s80["served"].iloc[0])
        rows.append(
            {
                "vehicle_key": veh,
                "od_id": od,
                "infra_tag": infra,
                "payload_kg": float(payload),
                "served_50": ok50,
                "served_80": ok80,
                "unlock_by_raising_soc": (not ok50) and ok80,
                "both_served": ok50 and ok80,
                "neither_served": (not ok50) and (not ok80),
                "regression_raise_soc": ok50 and (not ok80),
                "estimand": "within_OD_paired_50_to_80",
                "note": "Do not attribute pooled cross-OD differences to departure SOC alone",
            }
        )
    return pd.DataFrame(rows)


def build_negative_inventory(panel: pd.DataFrame, unlocks: pd.DataFrame) -> pd.DataFrame:
    """Deduped negative universe: historical infeasible keys + unlock predecessors + I3 unserved."""
    p = panel.copy()
    p["_k"] = _phys_key(p)
    p["_s"] = _bool(p["operationally_served"])
    # Historical infeasible keys
    infeas = (
        p[~p["_s"]]
        .groupby(["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_tag"], as_index=False)
        .agg(
            n_rows=("_s", "size"),
            status=("status", "first"),
            certification_status=("certification_status", "first"),
        )
    )
    infeas["source"] = "historical_restricted_infeasible"
    infeas["priority"] = 2

    # Unlock predecessors (material negatives)
    pred_rows = []
    for r in unlocks.itertuples(index=False):
        if not r.is_unlock:
            continue
        pred_rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": r.soc_frac,
                "payload_kg": r.payload_kg,
                "infra_tag": r.pred_infra,
                "n_rows": 1,
                "status": "INFEASIBLE",
                "certification_status": "historical_infeasible_qualified",
                "source": f"unlock_predecessor_{r.pred_infra}_to_{r.succ_infra}",
                "priority": 1,
            }
        )
    pred_df = pd.DataFrame(pred_rows)

    # I3 unserved physical cases
    i3 = infeas[infeas["infra_tag"] == "I3"].copy()
    i3["source"] = "i3_final_unserved"
    i3["priority"] = 1

    all_neg = pd.concat([infeas, pred_df, i3], ignore_index=True)
    # Dedup by physical identity; keep highest priority (min) and merge sources
    all_neg["physical_key"] = (
        all_neg["vehicle_key"].astype(str)
        + "|"
        + all_neg["od_id"].astype(str)
        + "|"
        + all_neg["soc_frac"].astype(str)
        + "|"
        + all_neg["payload_kg"].astype(str)
        + "|"
        + all_neg["infra_tag"].astype(str)
    )
    agg = (
        all_neg.groupby("physical_key", as_index=False)
        .agg(
            vehicle_key=("vehicle_key", "first"),
            od_id=("od_id", "first"),
            soc_frac=("soc_frac", "first"),
            payload_kg=("payload_kg", "first"),
            infra_tag=("infra_tag", "first"),
            priority=("priority", "min"),
            sources=("source", lambda s: "|".join(sorted(set(s)))),
            historical_status=("status", "first"),
            historical_certification=("certification_status", "first"),
        )
    )
    agg["installed_ids"] = agg["infra_tag"].map(lambda t: ",".join(sorted(I_MAP.get(t, set()))))
    agg["baseline_r4_disposition"] = "preserve_qualified_incomplete_identity"
    agg["planned_action"] = agg["priority"].map(
        {1: "recertify_first_material", 2: "recertify_within_cap"}
    )
    agg["campaign_cap_slot"] = "negative_key_recertification_max_39"
    return agg.sort_values(["priority", "vehicle_key", "od_id", "soc_frac", "infra_tag"]).reset_index(
        drop=True
    )


def build_baseline_snapshot(panel: pd.DataFrame) -> dict[str, Any]:
    served = _bool(panel["operationally_served"])
    keys = _phys_key(panel)
    key_served = (
        panel.assign(_k=keys, _s=served.values)
        .groupby("_k", as_index=False)["_s"]
        .any()
    )
    snap = {
        "reviewed_baseline_sha": "33dd879e8a8479bd96ac89aa5bef1912387b4730",
        "campaign_branch_head": _git_sha(),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "panel_path": str(PANEL.relative_to(ROOT).as_posix()),
        "panel_sha256": _sha_file(PANEL),
        "n_rows": int(len(panel)),
        "n_physical_keys": int(keys.nunique()),
        "n_ods": int(panel["od_id"].nunique()),
        "n_served_rows": int(served.sum()),
        "n_served_keys": int(key_served["_s"].sum()),
        "n_infeasible_rows": int((~served).sum()),
        "n_infeasible_keys": int((~key_served["_s"]).sum()),
        "refrigeration_on_all": bool(panel["refrigeration_on"].astype(str).str.lower().eq("true").all())
        if "refrigeration_on" in panel.columns
        else None,
        "respiration_w_unique": sorted(panel["respiration_w"].dropna().unique().tolist())
        if "respiration_w" in panel.columns
        else None,
        "energy_status_unique": sorted(panel["energy_status"].astype(str).unique().tolist())
        if "energy_status" in panel.columns
        else None,
        "payload_kg_unique": sorted(panel["payload_kg"].dropna().unique().tolist()),
        "weather_id_unique": sorted(panel["weather_id"].astype(str).unique().tolist())
        if "weather_id" in panel.columns
        else None,
        "time_step_min_unique": sorted(panel["time_step_min"].dropna().unique().tolist())
        if "time_step_min" in panel.columns
        else None,
        "q_unique": sorted(panel["q"].dropna().unique().tolist()) if "q" in panel.columns else None,
        "preservation_constraint": "no production methodology change without researcher authorization",
    }
    if BASE.is_file():
        snap["step1_baseline_recount"] = json.loads(BASE.read_text(encoding="utf-8"))
    return snap


def main() -> int:
    panel = pd.read_csv(PANEL)
    g0 = PV / "g0_baseline"
    g1 = PV / "g1_identity_negative"
    g2 = PV / "g2_design_mechanism"
    tables = PV / "tables"

    snap = build_baseline_snapshot(panel)
    _write_json(snap, g0 / "BASELINE_SNAPSHOT.json")

    scen = build_scenario_to_key(panel)
    _write_csv(scen, g2 / "SCENARIO_TO_KEY.csv")
    _write_csv(scen, tables / "SCENARIO_TO_KEY.csv")

    cov = build_coverage_recount(panel)
    _write_csv(cov, g2 / "COVERAGE_RECOUNT.csv")
    _write_csv(cov, tables / "COVERAGE_RECOUNT.csv")

    unlocks = build_infra_unlocks(panel)
    _write_csv(unlocks, g2 / "INFRA_UNLOCKS_PAIRED.csv")
    _write_csv(unlocks, tables / "INFRA_UNLOCKS_PAIRED.csv")

    direction = build_direction_matched(panel)
    _write_csv(direction, g2 / "DIRECTION_MATCHED_SOC.csv")
    _write_csv(direction, tables / "DIRECTION_MATCHED_SOC.csv")

    dispatch = build_dispatch_soc_paired(panel)
    _write_csv(dispatch, g2 / "DISPATCH_SOC_PAIRED.csv")
    _write_csv(dispatch, tables / "DISPATCH_SOC_PAIRED.csv")

    neg = build_negative_inventory(panel, unlocks)
    _write_csv(neg, g1 / "NEGATIVE_KEY_INVENTORY.csv")
    _write_csv(neg, tables / "NEGATIVE_KEY_INVENTORY.csv")

    # Coverage bounds placeholder from historical categories (before fresh cert)
    bounds = {
        "n_physical_keys": int(snap["n_physical_keys"]),
        "F_verified_feasible_historical_witness": int(snap["n_served_keys"]),
        "N_current_restricted_infeasible": 0,
        "U_unresolved_or_historical_qualified": int(snap["n_infeasible_keys"]),
        "note": "Before G1 fresh negative recertification; F uses B3 witnesses; N=0; U=39 historical qualified",
        "identified_feasibility_bounds_within_declared_model": [
            int(snap["n_served_keys"]) / int(snap["n_physical_keys"]),
            (int(snap["n_served_keys"]) + int(snap["n_infeasible_keys"]))
            / int(snap["n_physical_keys"]),
        ],
    }
    _write_json(bounds, g1 / "COVERAGE_BOUNDS.json")
    _write_csv(pd.DataFrame([bounds]), g1 / "COVERAGE_BOUNDS.csv")

    summary = {
        "gate": "G0_G2_inventories",
        "git_sha": _git_sha(),
        "n_scenario_rows": int(len(scen)),
        "n_physical_keys_from_scenario": int(scen["physical_key"].nunique()),
        "coverage_recount": cov.to_dict(orient="records"),
        "n_unlock_rows": int(len(unlocks)),
        "n_unlocks": int(unlocks["is_unlock"].sum()) if len(unlocks) else 0,
        "n_regressions": int(unlocks["is_regression"].sum()) if len(unlocks) else 0,
        "n_direction_pair_rows": int(len(direction)),
        "n_asymmetric_80_pairs": int(direction["asymmetry"].fillna(False).sum())
        if len(direction)
        else 0,
        "n_dispatch_pairs": int(len(dispatch)),
        "n_negative_inventory_keys": int(len(neg)),
        "n_priority1_negatives": int((neg["priority"] == 1).sum()),
        "new_solver_invocations": 0,
    }
    _write_json(summary, PV / "G0_G2_INVENTORY_SUMMARY.json")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
