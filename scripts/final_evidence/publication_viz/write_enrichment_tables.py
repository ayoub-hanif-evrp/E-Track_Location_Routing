"""Write SCIENTIFIC_ENRICHMENT_TABLES.md from certified evidence."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .energy_account import account_unlock, b3_intensity_table
from .io_utils import bool_series
from .paths import DEFAULT_OUT, FE, CLOSE
from .style import veh_label

STEP7 = FE / "experiments/referee_2026_12_03_stepwise/step7/STEP7_CHARGING_DERATE_PRESERVED.csv"
R34C = FE / "experiments/referee_2026_12_03_stepwise/step4/R-T34_reserve_sensitivity_corrected.csv"
STEP6 = FE / "experiments/referee_2026_12_03_stepwise/step6/STEP6_RESERVE_FIRST_FAILURE.csv"
D3 = CLOSE / "phase_d/d3/D3_PAIRED_DELTAS.csv"
D3_SCOPE = CLOSE / "phase_d/d3/D3_COST_CLAIM_SCOPE.json"


def write(out_dir: Path | None = None) -> Path:
    out_dir = out_dir or DEFAULT_OUT
    u2 = account_unlock("U2", usable_kwh=600.0)
    u4 = account_unlock("U4", usable_kwh=475.0)
    intens = b3_intensity_table()
    joint = intens.groupby("od_id").filter(lambda g: g["vehicle_key"].nunique() >= 2)
    s7 = pd.read_csv(STEP7)
    r34 = pd.read_csv(R34C)
    s6 = pd.read_csv(STEP6)
    lines = [
        "# Scientific enrichment tables",
        "",
        "Authoritative reconstructions from certified traces and corrected experimental tables.",
        "No new optimization solves.",
        "",
        "## Matched U2 / U4 energy and operations",
        "",
        "Casablanca → Agadir · departure SOC 80% · I1 · payload 5.3 t · identical driving-arc sequence · 445.616 km.",
        "",
        "| Quantity | eActros U2 | Volvo U4 |",
        "| --- | ---: | ---: |",
    ]
    rows = [
        ("Traction (kWh)", "traction_kwh"),
        ("Regeneration credit (kWh)", "regen_credit_kwh"),
        ("Auxiliaries total (kWh)", "aux_total_kwh"),
        ("  · driving", "aux_drive_kwh"),
        ("  · stationary", "aux_stationary_kwh"),
        ("Refrigeration total (kWh)", "refrig_total_kwh"),
        ("  · driving", "refrig_drive_kwh"),
        ("  · stationary", "refrig_stationary_kwh"),
        ("Net accounted (kWh)", "net_accounted_kwh"),
        ("Charged energy (kWh)", "charged_kwh"),
        ("Intensity (kWh/km)", "intensity_kwh_per_km"),
        ("Driving (min)", "drive_min"),
        ("Charging (min)", "charge_min"),
        ("Waiting (min)", "wait_min"),
        ("Balance residual (kWh)", "balance_residual_kwh"),
    ]
    for lab, key in rows:
        lines.append(f"| {lab} | {u2[key]:.3f} | {u4[key]:.3f} |")
    lines += [
        "",
        f"- Trace SHA256 (U2): `{u2['trace_sha256']}`",
        f"- Trace SHA256 (U4): `{u4['trace_sha256']}`",
        "",
        "## Corridor energy intensity (I3 · 80% · 5.3 t)",
        "",
        f"Jointly served directional ODs: **{joint['od_id'].nunique()}**; certified rows: **{len(joint)}**.",
        "",
        "| OD | eActros (kWh/km) | Volvo (kWh/km) |",
        "| --- | ---: | ---: |",
    ]
    for od in sorted(joint["od_id"].unique()):
        g = joint[joint.od_id == od]
        e = g[g.vehicle_key.str.contains("eactros")]
        v = g[g.vehicle_key.str.contains("volvo")]
        ev = f"{float(e.iloc[0]['intensity_kwh_per_km']):.3f}" if len(e) else "—"
        vv = f"{float(v.iloc[0]['intensity_kwh_per_km']):.3f}" if len(v) else "—"
        lines.append(f"| {od.replace('_', ' → ')} | {ev} | {vv} |")
    lines += ["", "## Charging-power derate (STEP7 / R-T36)", "", "| Mission | Nominal charge (min) | 85% charge (min) | Wait nom/der (min) | Served |", "| --- | ---: | ---: | ---: | --- |"]
    for keys, g in s7.groupby(["vehicle_key", "soc_frac"]):
        nom = g[g.envelope_tag.astype(str) == "nominal"].iloc[0]
        der = g[g.envelope_tag.astype(str).str.contains("085")].iloc[0]
        lines.append(
            f"| {veh_label(keys[0])} · {int(float(keys[1])*100)}% | {nom.charge_min_phys:.0f} | {der.charge_min_phys:.0f} | "
            f"{nom.wait_min_phys:.0f}/{der.wait_min_phys:.0f} | "
            f"{'yes' if bool(nom.operationally_served) and bool(der.operationally_served) else 'no'} |"
        )
    lines += ["", "## Reserve sensitivity (R-T34 corrected)", ""]
    for t, lab in [("reserve_10", "10%"), ("reserve_15", "15%")]:
        g = r34[r34.reserve_tag.astype(str) == t]
        n = int(bool_series(g["operationally_served"]).sum())
        lines.append(f"- {lab} reserve: **{n}/{len(g)}** selected boundary missions served")
    mode_col = s6["mode"] if "mode" in s6.columns else s6.get("experiment_mode", pd.Series(dtype=str))
    reopt = s6[mode_col.astype(str).str.contains("reopt", case=False, na=False)]
    fixed = s6[mode_col.astype(str).str.contains("fixed", case=False, na=False)]
    lines += [
        "",
        "## Step-6 15% reserve: reopt vs fixed itinerary",
        "",
        f"- Reoptimization served: **{int(bool_series(reopt['operationally_served']).sum())}/{len(reopt)}**",
        f"- Fixed-itinerary replay pass: **{int(bool_series(fixed['replay_ok']).sum())}/{len(fixed)}**",
        "",
        "## Settat vs Benguerir (Phase D3 conservative floor — categorical only)",
        "",
    ]
    if D3.exists():
        d3 = pd.read_csv(D3)
        lines += [
            "Volvo · 50% SOC · effective initial energy 236 kWh · `conservative_floor_q`.",
            "",
            "| Directional mission | Benguerir | Settat | Jointly served |",
            "| --- | --- | --- | --- |",
        ]
        for _, r in d3.iterrows():
            od = str(r["od_id"]).replace("_", " → ")
            b = "Served" if bool(r["benguerir_served"]) else "Not served"
            s = "Served" if bool(r["settat_served"]) else "Not served"
            j = "yes" if bool(r["jointly_served"]) else "no"
            lines.append(f"| {od} | {b} | {s} | {j} |")
        n_joint = int(bool_series(d3["jointly_served"]).sum()) if "jointly_served" in d3.columns else 0
        lines += [
            "",
            f"Jointly served pairs: **{n_joint}**. No paired journey-time, energy or cost deltas are reported.",
            "",
            "Do not revive withdrawn placement-superiority claims. See `D3_COST_CLAIM_SCOPE.json`.",
        ]
    else:
        lines.append("D3 paired deltas file not found.")
    lines += [
        "",
        "## Claim restrictions",
        "",
        "- Direction-blind ablation: qualified historical diagnostic only (not strict current-protocol claim).",
        "- Battery 600 kWh: hypothetical counterfactual pack, not a commercial Volvo model.",
        "- Intensities and energy totals are modeled engineering quantities, not manufacturer validation.",
        "",
    ]
    path = out_dir / "SCIENTIFIC_ENRICHMENT_TABLES.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


if __name__ == "__main__":
    print(write())
