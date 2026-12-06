#!/usr/bin/env python3
"""Redraw R-Figure 5 operational profiles from saved results artifacts only.

Why this exists: ``plot_r_figure5_multipanel.py`` needs the raw DEM/graph
inputs under ``data/processed/multiroute`` (not present in the workspace).
This script rebuilds the same four panels from:
  - results/final_evidence/experiments/primary_i0_i3_panel/primary_i0_i3_missions.csv
    (executed action trace; same row selection as the original script)
  - results/final_evidence/experiments/executed_route_geometry/executed_arc_geometry_audit.csv
    (arc polylines for panel a)
  - results/final_evidence/figures/results/source_data/R-Fig5_<od>_elevation.csv
    (executed-route elevation written by the original script for panel b)
  - results/final_evidence/tables/dataset/D-T04_candidate_inventory.csv
    (charge-site coordinates for panel a)
Only the figure layout differs from the original script (title wrapping).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
FIG = FE / "figures/results"
SRC = FIG / "source_data"
C = {"blue": "#0072B2", "orange": "#E69F00", "vermillion": "#D55E00", "green": "#009E73", "grey": "#999999"}

PICK = [
    ("casa_marrakech", "I1_benguerir_ca"),
    ("casa_agadir", "I1_benguerir_ca"),
]


def _actions(tr):
    if tr is None or (isinstance(tr, float) and pd.isna(tr)):
        return []
    return json.loads(tr) if isinstance(tr, str) else tr


def _station_xy(site: str, cand: pd.DataFrame):
    n = str(site).replace("y_", "")
    for col in ("retained_headline_key_guess", "site_key", "official_name"):
        if col in cand.columns:
            hit = cand[cand[col].astype(str).str.contains(n, case=False, na=False)]
            if len(hit):
                return float(hit.iloc[0].lon), float(hit.iloc[0].lat)
    return None


def _arc_geometry(audit: pd.DataFrame) -> dict[str, list]:
    cache: dict[str, list] = {}
    for _, r in audit.iterrows():
        aid = str(r.arc_id)
        try:
            coords = json.loads(r.lon_lat_json) if isinstance(r.lon_lat_json, str) else []
        except Exception:
            coords = []
        if len(coords) >= 2 and (aid not in cache or len(coords) > len(cache[aid])):
            cache[aid] = coords
    return cache


def main() -> None:
    m = pd.read_csv(FE / "experiments/primary_i0_i3_panel/primary_i0_i3_missions.csv")
    audit = pd.read_csv(FE / "experiments/executed_route_geometry/executed_arc_geometry_audit.csv", usecols=["arc_id", "lon_lat_json"])
    geom = _arc_geometry(audit)
    cand = pd.read_csv(FE / "tables/dataset/D-T04_candidate_inventory.csv")
    cand = cand[pd.to_numeric(cand.lon, errors="coerce").notna()]

    for od, infra in PICK:
        row = m[
            (m.vehicle_key == "eactros_600")
            & (m.soc_scenario == "stressed_mixed")
            & (m.infra_config_id == infra)
            & (m.od_id == od)
            & (m.operationally_served == True)  # noqa: E712
        ]
        if not len(row):
            print("skip (not served):", od, infra)
            continue
        r = row.iloc[0]
        acts = _actions(r.action_trace_json)

        fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), constrained_layout=True)
        fig.patch.set_facecolor("white")

        # (a) map: arc polylines from audit; charge sites from candidate inventory
        ax = axes[0, 0]
        xs, ys, charge_xy, missing = [], [], [], []
        for a in acts:
            typ = a.get("action_type") or a.get("type")
            if typ == "DRIVE" and a.get("arc_id"):
                coords = geom.get(str(a["arc_id"])) or []
                if coords:
                    xs.extend([float(c[0]) for c in coords])
                    ys.extend([float(c[1]) for c in coords])
                else:
                    missing.append(str(a["arc_id"]))
            if typ == "CHARGE":
                site = str(a.get("site") or a.get("node") or "")
                xy = _station_xy(site, cand)
                dur = float(a.get("dt_s") or 0) / 60.0
                if xy:
                    charge_xy.append((xy[0], xy[1], dur, site))
                elif xs:
                    charge_xy.append((xs[-1], ys[-1], dur, site))
        if xs:
            ax.plot(xs, ys, color=C["blue"], lw=1.5)
            for x, y, dur, site in charge_xy:
                ax.scatter([x], [y], c=C["orange"], s=40, zorder=5)
                ax.text(x, y, f" {site or 'charge'} {dur:.0f} min", fontsize=7, color=C["orange"])
        if missing:
            ax.text(0.02, 0.02, f"arcs without geometry: {len(missing)}", transform=ax.transAxes,
                    fontsize=7, color=C["vermillion"])
        ax.set_title("(a) Executed route + directional charge sites", fontsize=9)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, ls=":", lw=0.3)

        # (b) executed-route elevation, from the cached frame written by the original script
        ax = axes[0, 1]
        ef = pd.read_csv(SRC / f"R-Fig5_{od}_elevation.csv")
        z = ef["elevation_m"].to_numpy(dtype=float)
        gain = loss = 0.0
        for _, g in ef.groupby("arc_id", sort=False):  # within-arc steps, as in the original script
            dz = np.diff(g["elevation_m"].to_numpy(dtype=float))
            dz = dz[~np.isnan(dz)]
            gain += float(dz[dz > 0].sum())
            loss += float((-dz[dz < 0]).sum())
        trace_km = float(sum(float(a.get("length_m") or 0) for a in acts if (a.get("action_type") or a.get("type")) == "DRIVE")) / 1000.0
        ax.plot(ef["distance_km"], z, color=C["green"], lw=1.2)
        ax.set_xlabel("Distance along executed route (km)")
        ax.set_ylabel("Elevation (m)")
        miss_n = int(np.isnan(z).sum())
        ax.set_title(
            f"(b) Executed-route elevation (+{gain:.0f}/\u2212{loss:.0f} m)\n"
            f"trace_len={trace_km:.1f} km; NaN DEM samples={miss_n}",
            fontsize=9,
        )
        ax.grid(True, ls=":", lw=0.4)

        # (c) SOC at macro-action endpoints
        ax = axes[1, 0]
        dist, soc_end, soc_min = [0.0], [float(r.soc_frac)], [float(r.soc_frac)]
        charge_x, d = [], 0.0
        for a in acts:
            typ = a.get("action_type") or a.get("type")
            if typ == "DRIVE":
                d += float(a.get("length_m") or 0) / 1000.0
                dist.append(d)
                soc_end.append(float(a.get("soc_after", soc_end[-1])))
                sm = a.get("soc_min_along")
                soc_min.append(float(sm) if sm is not None and pd.notna(sm) else soc_end[-1])
            if typ == "CHARGE":
                charge_x.append(d)
                dist.append(d)
                soc_end.append(float(a.get("soc_after", soc_end[-1])))
                soc_min.append(soc_end[-1])
        ax.plot(dist, soc_end, color=C["blue"], lw=1.4, marker="o", markersize=3, label="SOC after action")
        ax.plot(dist, soc_min, color=C["vermillion"], lw=1.0, ls="--", label="soc_min_along (when present)")
        ax.axhline(0.1, color=C["grey"], ls=":", lw=1, label="reserve 0.10")
        for x in charge_x:
            ax.axvline(x, color=C["orange"], ls=":", lw=1)
        ax.set_ylim(0, 1)
        ax.set_xlabel("Distance (km)")
        ax.set_ylabel("SOC")
        ax.set_title("(c) Battery SOC (macro action endpoints)", fontsize=9)
        ax.legend(fontsize=6)
        ax.grid(True, ls=":", lw=0.4)

        # (d) cumulative journey time
        ax = axes[1, 1]
        t_h, t, colors = [0.0], 0.0, []
        for a in acts:
            typ = a.get("action_type") or a.get("type")
            t += float(a.get("dt_s") or 0) / 3600.0
            t_h.append(t)
            colors.append(C["blue"] if typ == "DRIVE" else C["orange"] if typ == "CHARGE" else C["grey"])
        for i in range(len(colors)):
            ax.plot([i, i + 1], [t_h[i], t_h[i + 1]], color=colors[i], lw=2)
        ax.set_xlabel("Action index")
        ax.set_ylabel("Cumulative time (h)")
        ax.set_title(
            "(d) Journey time (drive/charge/other)\n"
            f"charge={r.charge_min_phys} min, wait={r.wait_min_phys} min",
            fontsize=9,
        )
        ax.grid(True, ls=":", lw=0.4)

        fig.suptitle(
            f"R-Figure 5 \u2014 {od} | {infra} | eActros stressed | min_soc={r.min_soc:.3f}",
            fontsize=11,
        )
        base = FIG / f"R-Figure5_{od}_operational_profile"
        fig.savefig(base.with_suffix(".pdf"))
        fig.savefig(base.with_suffix(".png"), dpi=400)
        fig.savefig(base.with_suffix(".svg"))
        plt.close(fig)
        print("Wrote", base, "| elev gain/loss", round(gain), round(loss), "| trace km", round(trace_km, 1))


if __name__ == "__main__":
    main()
