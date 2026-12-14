"""Methodology figures — quantitative experimental design (no schematic diagrams)."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from .io_utils import bool_series
from .paths import FE, I_ORDER, PANEL, ROOT, STRESSED_ODS
from .style import COL_DOUBLE_IN, PAL, panel_label, save_figure, soc_scenario_title, veh_label


def _load_vehicle_packs() -> pd.DataFrame:
    packs = [
        ("eactros_600", ROOT / "configs/vehicles/eactros_600.yaml"),
        ("volvo_475", ROOT / "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml"),
    ]
    rows = []
    for key, path in packs:
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
        batt = cfg.get("battery", {})
        drive = cfg.get("drive", {})
        charge = cfg.get("charging", cfg.get("charge", {}))
        rows.append(
            {
                "vehicle_key": key,
                "label": "eActros 600" if "eactros" in key else "Volvo FH Electric",
                "installed_kwh": float(batt.get("installed_kwh", np.nan)),
                "usable_kwh": float(batt.get("usable_kwh", np.nan)),
                "peak_power_kw": float(drive.get("peak_power_kw", np.nan)),
                "continuous_power_kw": float(drive.get("continuous_power_kw", np.nan)),
                "ccs_kw": float(charge.get("ccs_max_charge_kw", charge.get("max_power_kw", np.nan))),
            }
        )
    return pd.DataFrame(rows)


def fig_m01(out: Path) -> dict:
    """Vehicle pack parameters used in Configuration A (data bars, not schema)."""
    df = _load_vehicle_packs()
    # Prefer panel discrete capacities when present
    panel = pd.read_csv(PANEL)
    if "E_truck_cap_kwh" in panel.columns:
        for _, r in panel.drop_duplicates("vehicle_key").iterrows():
            m = df["vehicle_key"] == r["vehicle_key"]
            if m.any():
                df.loc[m, "effective_kwh"] = float(r["E_truck_cap_kwh"])
    else:
        df["effective_kwh"] = df["usable_kwh"]

    fig, axes = plt.subplots(1, 3, figsize=(COL_DOUBLE_IN, 3.0))
    colors = [PAL["eactros"], PAL["volvo"]]
    labels = df["label"].tolist()

    metrics = [
        ("installed_kwh", "Installed energy (kWh)", axes[0]),
        ("usable_kwh", "Usable energy (kWh)", axes[1]),
        ("peak_power_kw", "Peak drive power (kW)", axes[2]),
    ]
    for col, title, ax in metrics:
        vals = df[col].to_numpy()
        bars = ax.bar(labels, vals, color=colors, width=0.55, edgecolor="white", linewidth=0.5)
        ax.set_ylabel(title.split("(")[0].strip())
        ax.set_title(title, fontsize=8, pad=4)
        ax.set_ylim(0, max(vals) * 1.18)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + max(vals) * 0.02, f"{v:.0f}", ha="center", fontsize=7)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="x", labelsize=7)

    # annotate effective discrete capacity under usable panel
    axes[1].text(
        0.5,
        -0.22,
        "Panel discrete E_truck_cap_kwh: "
        + ", ".join(f"{r.label}={r.effective_kwh:.0f}" for r in df.itertuples()),
        transform=axes[1].transAxes,
        ha="center",
        fontsize=6,
        color="#555555",
    )
    panel_label(axes[0], "(a)")
    panel_label(axes[1], "(b)")
    panel_label(axes[2], "(c)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_m02(out: Path) -> dict:
    """Experimental design as served-count matrix (14 OD × infra × vehicle)."""
    panel = pd.read_csv(PANEL)
    ods = sorted(panel["od_id"].astype(str).unique())
    # Prefer reciprocal order if available
    preferred = []
    for a, b in [
        ("casa_agadir", "agadir_casa"),
        ("casa_marrakech", "marrakech_casa"),
        ("casa_tangier", "tangier_casa"),
        ("marrakech_agadir", "agadir_marrakech"),
        ("rabat_tangier", "tangier_rabat"),
        ("casa_rabat", "rabat_casa"),
        ("fes_rabat", "rabat_fes"),
    ]:
        for od in (a, b):
            if od in ods and od not in preferred:
                preferred.append(od)
    for od in ods:
        if od not in preferred:
            preferred.append(od)

    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 5.2), sharey=True)
    vehs = sorted(panel["vehicle_key"].unique())
    for ax, veh, lab in zip(axes, vehs, ["(a)", "(b)"]):
        sub = panel[panel["vehicle_key"] == veh]
        # cells: fraction served across SOC scenarios present for OD×infra
        mat = np.zeros((len(preferred), len(I_ORDER)))
        for i, od in enumerate(preferred):
            for j, infra in enumerate(I_ORDER):
                hit = sub[(sub.od_id == od) & (sub.infra_tag == infra)]
                if len(hit):
                    mat[i, j] = bool_series(hit["operationally_served"]).mean()
                else:
                    mat[i, j] = np.nan
        im = ax.imshow(mat, aspect="auto", cmap="YlGn", vmin=0, vmax=1)
        ax.set_xticks(range(len(I_ORDER)))
        ax.set_xticklabels(I_ORDER, fontsize=8)
        ylabels = []
        for o in preferred:
            lab_o = o.replace("_", " → ")
            if o in STRESSED_ODS:
                lab_o = f"* {lab_o}"
            ylabels.append(lab_o)
        ax.set_yticks(range(len(preferred)))
        ax.set_yticklabels(ylabels, fontsize=6.5)
        for tick, o in zip(ax.get_yticklabels(), preferred):
            if o in STRESSED_ODS:
                tick.set_color(PAL["volvo"])
                tick.set_fontweight("bold")
        ax.set_title(f"{veh_label(veh)} · mean served across SOC policies", fontsize=8, pad=5)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                if np.isnan(mat[i, j]):
                    continue
                ax.text(
                    j,
                    i,
                    f"{mat[i, j]:.0%}",
                    ha="center",
                    va="center",
                    fontsize=6,
                    color="#111" if mat[i, j] < 0.65 else "white",
                    fontweight="medium",
                )
        panel_label(ax, lab)

    n_rows = len(panel)
    n_keys = panel.drop_duplicates(["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_tag"]).shape[0]
    fig.suptitle(
        f"Scenario matrix · {n_rows} policy rows · {n_keys} distinct physical keys · "
        f"stressed 50% SOC ODs in orange labels",
        fontsize=8,
        y=0.995,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    return save_figure(fig, out, width_mm=180)


def render_all(fig_dir: Path) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    return {
        "M01_vehicle_energy_architecture.png": fig_m01(fig_dir / "M01_vehicle_energy_architecture.png"),
        "M02_experimental_design.png": fig_m02(fig_dir / "M02_experimental_design.png"),
    }
