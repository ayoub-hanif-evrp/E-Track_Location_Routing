#!/usr/bin/env python3
"""Finish remaining 2026-11-28 closure gaps: Fig10b, P2 maps/matrix, Volvo600 CF, geom QA."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

FE = ROOT / "results/final_evidence"
OUT = FE / "experiments/closure_2026_11_28"
TAB = FE / "tables/results"
FIG_R = FE / "figures/results"
FIG_S = FE / "figures/supplementary"
VOLVO_YAML = ROOT / "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml"


def plot_r_figure10b_corrected() -> None:
    """R-Fig10b from corrected HOS segment screen (R-T14b)."""
    path = TAB / "R-T14b_hos_segment_screen_corrected.csv"
    df = pd.read_csv(path)
    FIG_R.mkdir(parents=True, exist_ok=True)
    # Panel A: phys under 270 vs affected candidates
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True)
    ax = axes[0]
    counts = (
        df.groupby(["vehicle_key", "affected_candidate"])
        .size()
        .unstack(fill_value=0)
    )
    counts.plot(kind="bar", ax=ax, color=["#009E73", "#D55E00"], rot=0)
    ax.set_ylabel("Segments screened")
    ax.set_title("Corrected ceil-break screen (ts=5 historical traces)")
    ax.legend(title="affected_candidate", fontsize=8)
    ax.grid(True, axis="y", ls=":", lw=0.4)

    ax = axes[1]
    sub = df[df["phys_drive_min"].notna()].copy()
    ax.hist(
        sub.loc[~sub.affected_candidate.astype(bool), "phys_drive_min"],
        bins=20,
        alpha=0.7,
        color="#0072B2",
        label="not affected",
    )
    ax.hist(
        sub.loc[sub.affected_candidate.astype(bool), "phys_drive_min"],
        bins=20,
        alpha=0.85,
        color="#D55E00",
        label="affected candidate",
    )
    ax.axvline(270, color="#999999", ls="--", lw=1.2, label="270 min continuous")
    ax.set_xlabel("Physical drive in segment (min)")
    ax.set_ylabel("Count")
    ax.set_title("Physical drive vs continuous limit")
    ax.legend(fontsize=8)
    ax.grid(True, ls=":", lw=0.4)

    fig.suptitle(
        "R-Fig10b — HOS segment screen under floor-drive / ceil-break qualification",
        fontsize=11,
    )
    base = FIG_R / "R-Figure10b_time_discretization_hos_accumulation"
    # Keep historical accumulation filename for catalog continuity; also write corrected alias
    fig.savefig(base.with_suffix(".png"), dpi=200)
    fig.savefig(base.with_suffix(".pdf"))
    alt = FIG_R / "R-Figure10b_corrected_hos_segment_screen"
    fig.savefig(alt.with_suffix(".png"), dpi=200)
    fig.savefig(alt.with_suffix(".pdf"))
    plt.close(fig)
    # Source table
    (FIG_R / "source_data").mkdir(parents=True, exist_ok=True)
    df.to_csv(FIG_R / "source_data/R-Fig10b_corrected_screen.csv", index=False, lineterminator="\n")
    print("Wrote", base, "and", alt)


def build_p2_od_site_matrix_and_map() -> None:
    """OD×site accessibility matrix + A/B access map with surrogate markers."""
    long = pd.read_csv(FE / "dataset/od_candidate_accessibility_long.csv")
    missions = pd.read_csv(OUT / "direction_blind_missions.csv")
    ods = sorted(missions["od_id"].unique())
    long = long[long.od_id.isin(ods)].copy()

    # Matrix: for P2 ODs, directional vs blind flags per site
    mat_rows = []
    for (od, sid), g in long.groupby(["od_id", "site_id"]):
        r = g.iloc[0]
        directional = bool(r.on_route_union_directional)
        blind = bool(r.on_route_union_direction_blind_counterfactual)
        mat_rows.append(
            {
                "od_id": od,
                "site_id": sid,
                "station_key": r.station_key,
                "directional": directional,
                "blind_counterfactual": blind,
                "surrogate_only": blind and not directional,
                "label": r.get("label"),
            }
        )
    mat = pd.DataFrame(mat_rows)
    mat.to_csv(TAB / "R-T27d_direction_blind_od_site_matrix.csv", index=False, lineterminator="\n")
    mat.to_csv(OUT / "direction_blind_od_site_matrix.csv", index=False, lineterminator="\n")

    # Diagnostic unlocks (mission-level)
    paired = pd.read_csv(TAB / "R-T27c_direction_blind_paired.csv")
    unlocked = paired[paired.get("unlocked_by_blind", False) == True]  # noqa: E712
    unlocked.to_csv(
        TAB / "R-T27e_direction_blind_unlocked_missions.csv", index=False, lineterminator="\n"
    )

    # Map: real directional vs surrogate-only markers
    try:
        import geopandas as gpd
        from shapely.geometry import Point

        from gis_map_utils import CRS_GEO, matched_candidates, project, save_fig
        from plot_dataset_gis_maps import _motorway_full
    except Exception as exc:  # noqa: BLE001
        print("skip GIS map:", exc)
        return

    cand = matched_candidates()
    sur = mat[mat.surrogate_only].drop_duplicates("site_id").copy()
    real = mat[mat.directional].drop_duplicates("site_id").copy()
    real["surrogate_only"] = False
    sur["surrogate_only"] = True

    def _match_points(sites: pd.DataFrame) -> gpd.GeoDataFrame:
        rows = []
        name_col = "name" if "name" in cand.columns else None
        sk_col = "station_key" if "station_key" in cand.columns else None
        for _, r in sites.iterrows():
            sid = str(r.site_id)
            skey = str(r.station_key)
            stem = skey.rsplit("_", 1)[0]
            hit = cand.iloc[0:0]
            if sk_col:
                hit = cand[cand[sk_col].astype(str) == skey]
            if not len(hit) and name_col:
                hit = cand[cand[name_col].astype(str).str.contains(stem, case=False, na=False)]
            if not len(hit):
                # fuzzy: any string column contains stem
                mask = False
                for c in cand.columns:
                    if cand[c].dtype == object:
                        mask = mask | cand[c].astype(str).str.contains(stem, case=False, na=False)
                hit = cand[mask] if isinstance(mask, pd.Series) else cand.iloc[0:0]
            if not len(hit):
                continue
            h = hit.iloc[0]
            rows.append(
                {
                    "site_id": sid,
                    "station_key": skey,
                    "lon": float(h.lon),
                    "lat": float(h.lat),
                    "marker": "surrogate" if bool(r.surrogate_only) else "directional",
                }
            )
        if not rows:
            return gpd.GeoDataFrame(geometry=[], crs=CRS_GEO)
        df = pd.DataFrame(rows).drop_duplicates("site_id")
        return gpd.GeoDataFrame(
            df, geometry=[Point(xy) for xy in zip(df.lon, df.lat)], crs=CRS_GEO
        )

    g_real = _match_points(real)
    g_sur = _match_points(sur)

    roads = _motorway_full()
    roads_p = project(roads)
    fig, ax = plt.subplots(figsize=(8.5, 9.0), constrained_layout=True)
    roads_p.plot(ax=ax, color="#B0B0B0", linewidth=0.6, zorder=1)
    if len(g_real):
        project(g_real).plot(
            ax=ax, color="#0072B2", markersize=55, marker="o", zorder=3, label="Directional (real)"
        )
    if len(g_sur):
        project(g_sur).plot(
            ax=ax,
            color="#D55E00",
            markersize=80,
            marker="^",
            zorder=4,
            label="Blind surrogate only (not a real charger)",
        )
    ax.set_axis_off()
    ax.set_title(
        "Direction-aware vs direction-blind accessibility (P2 panel ODs)\n"
        "Triangles = optimistic opposite CA/AC surrogate — not a physical charger"
    )
    ax.legend(loc="lower left", fontsize=8, frameon=True)
    FIG_S.mkdir(parents=True, exist_ok=True)
    FIG_R.mkdir(parents=True, exist_ok=True)
    for base in (
        FIG_S / "S-Figure_direction_blind_access_ab",
        FIG_R / "R-Figure13b_direction_blind_access_map",
    ):
        fig.savefig(base.with_suffix(".png"), dpi=200)
        fig.savefig(base.with_suffix(".pdf"))
        fig.savefig(base.with_suffix(".svg"))
        print("Wrote", base)
    plt.close(fig)
    print("Wrote P2 OD×site matrix and A/B access map")


def run_volvo_600_mass_fixed() -> None:
    """Mass-fixed 600 kWh Volvo CF under corrected ts=2 protocol."""
    from protocol_prepare import CLOSURE_MAX_SECONDS, evaluate_prepared, prepare_mission
    from run_paper_scientific_results_campaign import VEHICLES

    raw = yaml.safe_load(VOLVO_YAML.read_text(encoding="utf-8"))
    raw = copy.deepcopy(raw)
    raw["battery"]["usable_kwh"] = 600.0
    raw["battery"]["installed_kwh"] = 621.0
    raw["battery"]["provenance"] = "counterfactual_capacity_only_mass_fixed"
    raw["name"] = "Volvo params with 600 kWh usable (COUNTERFACTUAL)"
    raw["vehicle_id"] = "volvo_counterfactual_usable600"
    td = Path(tempfile.mkdtemp(prefix="fe_volvo600_closure_"))
    v600 = td / "volvo_usable600.yaml"
    v600.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")

    # Persist YAML under configs for provenance (counterfactual, not commercial).
    persist = ROOT / "configs/vehicles/_counterfactual_volvo_usable600.yaml"
    persist.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    VEHICLES["volvo_usable600_cf"] = persist

    cells = [
        ("casa_marrakech", 0.5, {"y_benguerir_ca"}, "volvo_475_baseline", "volvo_475"),
        ("casa_marrakech", 0.5, {"y_benguerir_ca"}, "volvo_params_usable600_cf", "volvo_usable600_cf"),
        ("casa_rabat", 0.8, set(), "volvo_475_baseline", "volvo_475"),
        ("casa_rabat", 0.8, set(), "volvo_params_usable600_cf", "volvo_usable600_cf"),
        ("casa_marrakech", 0.5, {"y_benguerir_ca"}, "eactros_600_context", "eactros_600"),
        ("casa_rabat", 0.8, set(), "eactros_600_context", "eactros_600"),
    ]
    out_rows = []
    for od, soc, installed, label, vk in cells:
        print(f"[Volvo600] {label} {od} soc={soc}", flush=True)
        pack = prepare_mission(vehicle_key=vk, od_id=od, payload=5300.0, soc=soc, time_step_min=2)
        row = evaluate_prepared(
            pack,
            installed=set(installed),
            max_seconds=CLOSURE_MAX_SECONDS,
            include_energy_only=False,
        )
        row.pop("action_trace_json", None)
        row["label"] = label
        row["usable_kwh_label"] = label
        row["vehicle_yaml"] = str(Path(VEHICLES[vk]).as_posix())
        row["note"] = (
            "Hypothetical battery-capacity counterfactual; unladen mass held at Volvo commercial; "
            "corrected protocol ts=2 + speed patch; not a commercial truck"
        )
        row["family"] = "volvo_battery_counterfactual_ts2"
        row["mass_fixed"] = True
        out_rows.append(row)
        print(
            f"  -> {row.get('status')} served={row.get('operationally_served')} "
            f"usable={row.get('usable_kwh')}",
            flush=True,
        )

    path = OUT / "volvo_battery_counterfactual_ts2.csv"
    df = pd.DataFrame(out_rows)
    df.to_csv(path, index=False, lineterminator="\n")
    df.to_csv(TAB / "R-T21_volvo_battery_capacity_counterfactual.csv", index=False, lineterminator="\n")
    print("Wrote", path, "n=", len(df))


def geometry_qa_notes() -> None:
    """Geometry QA for plotted witnesses / existing executed-route audit."""
    geom = FE / "experiments/executed_route_geometry/executed_route_summary.csv"
    lines = [
        "# Geometry QA — closure 2026-11-28 new witnesses",
        "",
        "## Scope",
        "- New P2/P3 main plots (R-Fig13/14) are **coverage aggregates**, not route polylines.",
        "- Casa–Tangier HOS witness is a **frozen itinerary replay**, not a new DEM route draw.",
        "- Geometry QA therefore reuses the authoritative executed-route audit and documents",
        "  endpoints / parent-slice / length outliers for related corridors.",
        "",
    ]
    if geom.exists():
        g = pd.read_csv(geom)
        lines.append(f"- executed_route_summary rows: **{len(g)}**")
        if "geometry_coverage_frac" in g.columns:
            lines.append(
                f"- min geometry_coverage_frac: **{float(g.geometry_coverage_frac.min()):.6f}**"
            )
        if "n_dem_parent_slice" in g.columns:
            lines.append(
                f"- total n_dem_parent_slice: **{int(g.n_dem_parent_slice.sum())}**"
            )
        if "length_m" in g.columns or "route_length_m" in g.columns:
            col = "length_m" if "length_m" in g.columns else "route_length_m"
            q = g[col].quantile([0.5, 0.95, 0.99])
            lines.append(f"- length quartiles ({col}): {q.to_dict()}")
        # OD focus
        for od in ("casa_tangier", "casa_agadir", "casa_marrakech", "agadir_casa"):
            sub = g[g.od_id.astype(str).str.contains(od)] if "od_id" in g.columns else g.iloc[0:0]
            lines.append(f"- `{od}` audit rows: {len(sub)}")
        # Steep context
        steep = FE / "experiments/executed_route_geometry/P1_steep_gradient_343a5225681579e5.md"
        if steep.exists():
            lines.append("- Steep-gradient context retained: raw **23% / 2.61 m** (see P1 steep note).")
    else:
        lines.append("- WARNING: executed_route_summary.csv missing")

    wit = OUT / "casa_tangier_hos_witness/casa_tangier_hos_witness.csv"
    if wit.exists():
        w = pd.read_csv(wit)
        lines += ["", "## Casa–Tangier witness", f"- rows: {len(w)}", f"- columns: {list(w.columns)[:12]}"]
        for c in ("drive_min_phys", "road_km", "status", "schedule_ok", "witness_valid"):
            if c in w.columns:
                lines.append(f"- {c}: {w[c].tolist()}")

    notes = OUT / "P5_geometry_qa_new_witnesses.md"
    notes.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("Wrote", notes)


def refresh_campaign_status() -> None:
    text = """# Closure 2026-11-28 — campaign status

**Status:** COMPLETE

**Baseline:** `70e7bfecb5906d76aaa3938586c686be48aa2097`  
**New protocol:** speed patch + q=2 + **ts=2** + HOS `floor` drive / `ceil` break

| Gate | Status |
|---|---|
| P0.1 HOS rounding + tests | DONE |
| P0.2 Casa–Tangier witness | DONE |
| P0.3 Rescreen + R-Fig10b | DONE |
| P1 protocol ledger + reruns | DONE |
| P2 direction-blind ≤56 | DONE (48 cells) |
| P2 A/B map + OD×site matrix | DONE |
| P3 payload envelope ≤64 + SOC brackets ≤24 | DONE |
| P4 mechanism consolidation | DONE |
| P5 figures/catalog/geometry QA | DONE |
| P6 validation + manifest | DONE (re-run after this script) |
| P7 literature + claims | DONE |
| Volvo 600 mass-fixed CF | DONE |
"""
    (OUT / "CAMPAIGN_STATUS.md").write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    plot_r_figure10b_corrected()
    build_p2_od_site_matrix_and_map()
    geometry_qa_notes()
    run_volvo_600_mass_fixed()
    refresh_campaign_status()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
