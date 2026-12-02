#!/usr/bin/env python3
"""P4 packaging for 2026-11-29 campaign: weather comparison, figures, registry, reports."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
OUT = FE / "experiments/referee_2026_11_29"
TAB_R = FE / "tables/results"
TAB_D = FE / "tables/dataset"
FIG = FE / "figures/results"


def served(s: pd.Series) -> pd.Series:
    return s.astype(str).str.lower().isin(["true", "1"])


def save(fig, stem: str):
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FIG / f"{stem}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def weather_compare() -> pd.DataFrame:
    exp = pd.read_csv(OUT / "weather_expanded_era5_sample.csv")
    pilot_map = {"casablanca": "casablanca_end", "marrakech": "marrakech_mid", "agadir": "agadir_end"}
    rows = []
    for _, r in exp.iterrows():
        pid = str(r["id"])
        pilot_id = pilot_map.get(pid)
        pilot_T = None
        if pilot_id:
            j = json.loads((ROOT / f"tests/fixtures/weather/{pilot_id}_{r['date']}.json").read_text())
            pilot_T = float(j["T_mean_c"])
        rows.append({
            "point_id": pid, "date": r["date"], "expanded_T_mean_c": float(r["T_mean_c"]),
            "pilot_T_mean_c": pilot_T,
            "delta_expanded_minus_pilot_c": (float(r["T_mean_c"]) - pilot_T) if pilot_T is not None else None,
            "assignment": "overlap_pilot_point" if pilot_id else "new_expanded_point",
            "returned_lat": r.get("returned_lat"), "returned_lon": r.get("returned_lon"),
        })
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "weather_old_vs_expanded_compare.csv", index=False, lineterminator="\n")
    df.to_csv(TAB_D / "D-T_weather_old_vs_expanded_compare.csv", index=False, lineterminator="\n")
    return df


def fig_reserve():
    df = pd.read_csv(OUT / "p11_reserve_sensitivity.csv")
    df["served"] = served(df["operationally_served"])
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = [f"{r.vehicle_key}\n{r.od_id}" for r in df.itertuples() if r.reserve_tag == "reserve_10"]
    pairs = []
    for lab, (_, g) in zip(labels, df.groupby(["vehicle_key", "od_id"], sort=False)):
        r10 = g[g.reserve_tag == "reserve_10"]
        r15 = g[g.reserve_tag == "reserve_15"]
        pairs.append((lab, bool(r10.iloc[0].served) if len(r10) else False, bool(r15.iloc[0].served) if len(r15) else False))
    x = np.arange(len(pairs))
    ax.bar(x - 0.2, [1 if p[1] else 0 for p in pairs], width=0.4, label="Reserve 10%")
    ax.bar(x + 0.2, [1 if p[2] else 0 for p in pairs], width=0.4, label="Reserve 15%")
    ax.set_xticks(x); ax.set_xticklabels([p[0] for p in pairs], fontsize=7)
    ax.set_yticks([0, 1]); ax.set_yticklabels(["not served", "verified served"])
    ax.set_title("P1.1 Reserve sensitivity (typed pre-prepare soc_min) — coverage loss is a valid finding")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); save(fig, "R-Figure15_reserve_sensitivity")


def fig_hot():
    df = pd.read_csv(OUT / "p12_hot_thermal_family.csv")
    df["served"] = served(df["operationally_served"])
    fig, ax = plt.subplots(figsize=(8, 4.2))
    order = ["hot_off", "hot_tx_on", "hot_tx_resp"]
    missions = df.groupby(["vehicle_key", "od_id"], sort=False)
    xlab = []
    vals = {o: [] for o in order}
    for (vk, od), g in missions:
        xlab.append(f"{vk}\n{od}")
        for o in order:
            sub = g[g.thermal_tag == o]
            vals[o].append(1 if len(sub) and bool(sub.iloc[0].served) else 0)
    x = np.arange(len(xlab)); w = 0.25
    for i, o in enumerate(order):
        ax.bar(x + (i - 1) * w, vals[o], width=w, label=o)
    ax.set_xticks(x); ax.set_xticklabels(xlab, fontsize=7)
    ax.set_yticks([0, 1]); ax.set_yticklabels(["not verified", "verified served"])
    ax.set_title("P1.2 Hot weather (2025-07-15): off / transmission / +respiration (234.8 W @5.3t)")
    ax.legend(fontsize=7); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); save(fig, "R-Figure16_hot_respiration")


def fig_charge():
    df = pd.read_csv(OUT / "p13_charge_envelope_derate.csv")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels, nom, adv = [], [], []
    for (vk, od, soc), g in df.groupby(["vehicle_key", "od_id", "soc_frac"], sort=False):
        labels.append(f"{vk}\n{od} s{int(soc*100)}")
        nom.append(float(g[g.envelope_tag == "nominal"].iloc[0].charge_min_phys))
        adv.append(float(g[g.envelope_tag == "conservative_085"].iloc[0].charge_min_phys))
    x = np.arange(len(labels))
    ax.bar(x - 0.2, nom, width=0.4, label="Nominal envelope")
    ax.bar(x + 0.2, adv, width=0.4, label="Nominal x0.85 derate")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("Physical charge minutes")
    ax.set_title("P1.3 Charging envelope derate: lower effective power -> longer charge (all still served)")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); save(fig, "R-Figure17_charge_derate")


def fig_combined():
    p = OUT / "p14_combined_adverse.csv"
    if not p.exists():
        return
    df = pd.read_csv(p)
    df["served"] = served(df["operationally_served"])
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = [f"{r.vehicle_key}\n{r.od_id}" for r in df.itertuples() if r.stress_tag == "nominal_cool_tx"]
    mins_nom, mins_adv = [], []
    for (_, g) in df.groupby(["vehicle_key", "od_id"], sort=False):
        n = g[g.stress_tag == "nominal_cool_tx"]
        a = g[g.stress_tag == "adverse_hot_tx_resp_derate085"]
        mins_nom.append(float(n.iloc[0].min_soc) if len(n) and pd.notna(n.iloc[0].min_soc) else np.nan)
        mins_adv.append(float(a.iloc[0].min_soc) if len(a) and pd.notna(a.iloc[0].min_soc) else np.nan)
    x = np.arange(len(labels))
    ax.bar(x - 0.2, np.array(mins_nom) * 100, width=0.4, label="Nominal cool")
    ax.bar(x + 0.2, np.array(mins_adv) * 100, width=0.4, label="Adverse hot+resp+derate")
    ax.axhline(10, color="k", ls="--", lw=1, label="Reserve floor 10%")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("Minimum physical SOC (%)")
    ax.set_title("P1.4 Combined adverse: margins shrink, no failure forced in these 4 keys")
    ax.legend(fontsize=7); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); save(fig, "R-Figure18_combined_adverse")


def fig_224():
    bpath = OUT / "P3_corrected_224_bounds.json"
    if not bpath.exists():
        return
    df = pd.read_csv(TAB_R / "R-T37_matched_corrected_224_panel.csv")
    df["served"] = served(df["operationally_served"])
    cov = df.groupby(["vehicle_key", "soc_scenario", "infra_tag"])["served"].sum().unstack(fill_value=0)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, vk in zip(axes, ("eactros_600", "volvo_475")):
        sub = cov.loc[vk] if vk in cov.index.get_level_values(0) else None
        if sub is None:
            continue
        for scen in sub.index.get_level_values(0).unique():
            vals = [sub.loc[(scen, t)] if (scen, t) in sub.index else 0 for t in ("I0", "I1", "I2", "I3")]
            ax.plot(["I0", "I1", "I2", "I3"], vals, marker="o", label=scen)
        ax.set_title(vk); ax.set_ylim(-0.5, 14.5); ax.grid(alpha=0.3); ax.legend(fontsize=7)
    axes[0].set_ylabel("Verified served missions (of 14 ODs)")
    fig.suptitle("P3 Corrected 224 scenario rows: infrastructure ladder by vehicle / SOC scenario")
    fig.tight_layout(); save(fig, "R-Figure19_corrected_224_coverage")


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    TAB_D.mkdir(parents=True, exist_ok=True)
    wc = weather_compare()
    fig_reserve(); fig_hot(); fig_charge(); fig_combined(); fig_224()
    print("weather compare overlap deltas:")
    print(wc[wc.assignment == "overlap_pilot_point"][["point_id", "date", "delta_expanded_minus_pilot_c"]].to_string(index=False))
    print("figures done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
