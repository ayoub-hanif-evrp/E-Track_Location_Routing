"""Regression verification (G1-style counts, no hard-coded plot data)."""
from __future__ import annotations

from typing import Any

import pandas as pd

from .io_utils import bool_series
from .paths import I_ORDER, PHYS_KEY_COLS

REGRESSION: dict[str, Any] = {
    "n_ods": 14,
    "n_rows": 224,
    "n_distinct_keys": 136,
    "policy_rows_per_I": [36, 40, 44, 46],
    "distinct_keys_served_per_I": [20, 24, 26, 27],
    "aggregate_served_rows": 166,
    "aggregate_served_keys": 97,
    "row_gain_pp": 17.9,
    "key_gain_pp": 20.6,
    "vehicle_soc_coverage": {
        "eactros_600|common_soc_80": [11, 12, 13, 14],
        "eactros_600|stressed_mixed": [9, 11, 12, 13],
        "volvo_475|common_soc_80": [9, 10, 11, 11],
        "volvo_475|stressed_mixed": [7, 7, 8, 8],
    },
    "n_strict_unlocks": 7,
    "unlock_sites": {"y_benguerir_ca": 4, "y_larache_rt": 2, "y_benguerir_ac": 1},
    "margin_bins": {"lt2": 10, "2_5": 11, "ge5": 76},
    "terrain_outcome": {"both_served": 3, "ma90_only": 2, "neither": 15},
    "fixed_replay_pass": 8,
    "fixed_replay_fail": 10,
    "energy_flat_kwh_km": {"eactros_600": 1.167617, "volvo_475": 1.173973},
}

MARGIN_KEY = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]


def margin_bins_unique(margins: pd.DataFrame) -> dict[str, int]:
    ms = margins[bool_series(margins["operationally_served"])].copy()
    uniq = ms.drop_duplicates(MARGIN_KEY)
    pp = uniq["reserve_margin_pp"].astype(float)
    return {
        "n_unique_served": len(uniq),
        "lt2": int((pp < 2).sum()),
        "2_5": int(((pp >= 2) & (pp < 5)).sum()),
        "ge5": int((pp >= 5).sum()),
    }


def verify_all(
    panel: pd.DataFrame,
    cov: pd.DataFrame,
    vsc: pd.DataFrame,
    unlocks: pd.DataFrame,
    margins: pd.DataFrame,
    terrain: pd.DataFrame,
    fixed: pd.DataFrame,
    energy: pd.DataFrame,
) -> list[str]:
    issues: list[str] = []
    served = panel[bool_series(panel["operationally_served"])]
    checks = [
        ("n_ods", panel["od_id"].nunique(), REGRESSION["n_ods"]),
        ("n_rows", len(panel), REGRESSION["n_rows"]),
        ("n_keys", panel.drop_duplicates(PHYS_KEY_COLS).shape[0], REGRESSION["n_distinct_keys"]),
        ("served_rows", len(served), REGRESSION["aggregate_served_rows"]),
        ("served_keys", served.drop_duplicates(PHYS_KEY_COLS).shape[0], REGRESSION["aggregate_served_keys"]),
        ("strict_unlocks", len(unlocks), REGRESSION["n_strict_unlocks"]),
    ]
    for name, got, exp in checks:
        if int(got) != int(exp):
            issues.append(f"{name}: derived {got} != expected {exp}")

    for i, tag in enumerate(I_ORDER):
        row = cov[cov.infra_tag == tag]
        if len(row):
            pr = int(row["n_policy_rows_served"].iloc[0])
            dk = int(row["n_distinct_keys_served"].iloc[0])
            if pr != REGRESSION["policy_rows_per_I"][i]:
                issues.append(f"{tag} policy rows served {pr} != {REGRESSION['policy_rows_per_I'][i]}")
            if dk != REGRESSION["distinct_keys_served_per_I"][i]:
                issues.append(f"{tag} distinct keys {dk} != {REGRESSION['distinct_keys_served_per_I'][i]}")

    i0 = cov[cov.infra_tag == "I0"]["n_policy_rows_served"].iloc[0] / 56 * 100
    i3 = cov[cov.infra_tag == "I3"]["n_policy_rows_served"].iloc[0] / 56 * 100
    if abs(round(i3 - i0, 1) - REGRESSION["row_gain_pp"]) > 0.15:
        issues.append(f"row_gain_pp mismatch")
    k0 = cov[cov.infra_tag == "I0"]["n_distinct_keys_served"].iloc[0] / 34 * 100
    k3 = cov[cov.infra_tag == "I3"]["n_distinct_keys_served"].iloc[0] / 34 * 100
    if abs(round(k3 - k0, 1) - REGRESSION["key_gain_pp"]) > 0.15:
        issues.append(f"key_gain_pp mismatch")

    for key, series in REGRESSION["vehicle_soc_coverage"].items():
        veh, scen = key.split("|")
        for j, infra in enumerate(I_ORDER):
            hit = vsc[(vsc.vehicle_key == veh) & (vsc.soc_scenario == scen) & (vsc.infra_tag == infra)]
            got = int(hit["n_ods_served"].iloc[0]) if len(hit) else -1
            if got != series[j]:
                issues.append(f"coverage {key} {infra}: {got} != {series[j]}")

    site_norm = unlocks["delta_site"].str.replace("y_", "")
    for site, exp_n in REGRESSION["unlock_sites"].items():
        got = int((site_norm == site.replace("y_", "")).sum())
        if got != exp_n:
            issues.append(f"unlock site {site}: {got} != {exp_n}")

    mb = margin_bins_unique(margins)
    for k, exp in REGRESSION["margin_bins"].items():
        if mb[k] != exp:
            issues.append(f"margin bin {k}: {mb[k]} != {exp}")

    # Unlock margins from unrounded succ_replay_min_soc
    reserve = 0.10
    expected_margins = []
    for _, u in unlocks.iterrows():
        m = (float(u["succ_replay_min_soc"]) - reserve) * 100.0
        expected_margins.append(m)
    # spot-check approx values from spec
    if len(expected_margins) == 7 and any(m >= 5.0 for m in expected_margins):
        issues.append("unlock margin >= 5 pp found (expected all <5)")

    tc = terrain["outcome_cell"].value_counts()
    for k, exp in REGRESSION["terrain_outcome"].items():
        if int(tc.get(k, 0)) != exp:
            issues.append(f"terrain {k}: {int(tc.get(k, 0))} != {exp}")

    fr = fixed["replay_ok"].value_counts()
    if int(fr.get(True, 0)) != REGRESSION["fixed_replay_pass"]:
        issues.append("fixed replay pass count mismatch")
    if int(fr.get(False, 0)) != REGRESSION["fixed_replay_fail"]:
        issues.append("fixed replay fail count mismatch")

    for veh, flat in REGRESSION["energy_flat_kwh_km"].items():
        row = energy[(energy.vehicle_key == veh) & (energy.case == "flat_no_wind_1km")]
        if len(row):
            got = round(float(row["kwh_per_km"].iloc[0]), 6)
            if abs(got - flat) > 1e-4:
                issues.append(f"energy flat {veh}: {got} != {flat}")
    return issues


def unlock_margins_pp(unlocks: pd.DataFrame, reserve: float = 0.10) -> pd.Series:
    return (unlocks["succ_replay_min_soc"].astype(float) - reserve) * 100.0