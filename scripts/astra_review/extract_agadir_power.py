#!/usr/bin/env python3
"""Requested wheel power on the documented Agadir profile for three DEM treatments."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import prepare_protocol, write_csv
from astra_review.paths import PRIMARY_GEOMETRY, RUN
from astra_review.session import prepared_parts
from morocco_etruck.energy.terrain import edge_dz_from_profile
import morocco_etruck.energy.traction as traction
import morocco_etruck.energy.transitions as transitions
from morocco_etruck.energy.transitions import EnergyState
from morocco_etruck.energy.vehicle import mass_from_gcm
from morocco_etruck.energy.weather import heading_deg, wind_along_travel_mps

ARC = "de460fd517a844be"
PROFILES = (
    ("stored", True, "peak"),
    ("glo30_ma30", True, "peak"),
    ("glo30_ma90", True, "peak"),
)


def main() -> int:
    out = RUN / "phase3" / "terrain"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = {
        "arc_id": ARC,
        "mission": "eactros_600 agadir_casa 80%",
        "note": "Documented profile is present on Agadir-origin missions. Decision arc 4cdd8ccfa29a6839 on casa_agadir has no profile file.",
        "profiles": {},
    }
    for terrain, speed_patch, speed_label in PROFILES:
        pack = prepare_protocol(
            vehicle_key="eactros_600",
            od_id="agadir_casa",
            soc=0.8,
            speed_patch=speed_patch,
            terrain_profile_version=terrain,
            geometry_version=PRIMARY_GEOMETRY,
        )
        ctx, tmpl, cfg, meta = prepared_parts(pack)
        macro = ctx.macros_by_arc_id.get(ARC)
        if macro is None:
            summary["profiles"][terrain] = {"error": "macro_missing", "available": sorted(ctx.macros_by_arc_id)[:12]}
            print(terrain, "macro missing", flush=True)
            continue
        # Continue after the first peak violation so the figure can keep the original chainage.
        trace: list[dict] = []
        state = EnergyState(soc=0.8, trailer_soc=None)
        s_cursor = 0.0
        first_reason = None
        mass = mass_from_gcm(ctx.gcm_kg)
        for mi, edge in enumerate(macro.micro_edges):
            r = transitions.apply_drive(
                state,
                edge,
                vehicle=ctx.vehicle,
                weather=ctx.weather,
                fridge_cfg=ctx.fridge,
                gcm_kg=ctx.gcm_kg,
                refrigeration_on=True,
                power_source=ctx.power_source,
                terrain=macro.terrain,
                s_cursor_m=s_cursor,
                speed_mps=edge.speed_mps,
                adapt_speed_to_peak_power=bool(ctx.adapt_speed_to_peak_power),
                adapt_speed_to_continuous_power=bool(ctx.adapt_speed_to_continuous_power),
                min_adapt_speed_mps=float(ctx.min_adapt_speed_mps),
            )
            v_used = float(r.speed_mps_used if r.speed_mps_used is not None else (edge.speed_mps or 0.0))
            dz = float(edge_dz_from_profile(macro.terrain, s_cursor, edge.length_m))
            coords = list(edge.geometry.coords)
            mid_lat = 0.5 * (coords[0][1] + coords[-1][1])
            mid_lon = 0.5 * (coords[0][0] + coords[-1][0])
            wp = ctx.weather.nearest(mid_lat, mid_lon)
            rho = wp.air_density_kg_m3(ctx.vehicle.air_density_default_kg_m3)
            head = heading_deg(coords[0][0], coords[0][1], coords[-1][0], coords[-1][1])
            wind_along = wind_along_travel_mps(wp.wind_speed_mean_mps, wp.wind_dir_mean_deg, head)
            p_w = traction.wheel_power_at_speed_w(
                length_m=edge.length_m,
                dz_m=dz,
                mass_kg=mass,
                v_mps=max(v_used, 1e-9),
                wind_along_travel_mps=wind_along,
                rho_kg_m3=rho,
                vehicle=ctx.vehicle,
            )
            if r.violation_reason and first_reason is None:
                first_reason = r.violation_reason
            trace.append(
                {
                    "micro_index": mi,
                    "length_m": float(edge.length_m),
                    "dz_m": dz,
                    "speed_kmh": v_used * 3.6,
                    "speed_adapted": bool(r.speed_adapted),
                    "P_wheel_kw": p_w / 1000.0,
                    "soc_before": state.soc,
                    "soc_after": r.next_state.soc,
                    "violation": r.violation_reason,
                }
            )
            s_cursor += float(edge.length_m)
            state = r.next_state
        ok = first_reason is None
        reason = first_reason
        soc_end = state.soc
        dt_s = None
        chain = 0.0
        first_fail = None
        peak_kw = None
        peak_cap = float(ctx.vehicle.peak_power_w) / 1000.0
        n_slowed = 0
        for m in trace:
            chain += float(m.get("length_m") or 0.0)
            p = m.get("P_wheel_kw")
            if m.get("speed_adapted"):
                n_slowed += 1
            rec = {
                "terrain": terrain,
                "speed": speed_label,
                "arc_id": ARC,
                "source": "standalone_macro_soc80_continue_after_violation",
                "micro_index": m.get("micro_index"),
                "chainage_m": chain,
                "length_m": m.get("length_m"),
                "dz_m": m.get("dz_m"),
                "speed_kmh": m.get("speed_kmh"),
                "speed_adapted": m.get("speed_adapted"),
                "P_wheel_kw": p,
                "soc_before": m.get("soc_before"),
                "soc_after": m.get("soc_after"),
                "violation": m.get("violation"),
                "peak_cap_kw": peak_cap,
            }
            rows.append(rec)
            if p is not None:
                peak_kw = float(p) if peak_kw is None else max(peak_kw, float(p))
            if first_fail is None and m.get("violation"):
                first_fail = {"chainage_m": chain, "violation": m.get("violation"), "P_wheel_kw": p}
            elif first_fail is None and p is not None and float(p) > peak_cap + 1e-3:
                first_fail = {"chainage_m": chain, "violation": "requested_wheel_power_above_cap", "P_wheel_kw": p}
        summary["profiles"][terrain] = {
            "n_micro": len(trace),
            "simulate_ok": bool(ok),
            "reason": reason,
            "soc_end": soc_end,
            "dt_s": dt_s,
            "max_P_wheel_kw": peak_kw,
            "peak_cap_kw": peak_cap,
            "first_fail": first_fail,
            "n_slowed": n_slowed,
            "length_km": chain / 1000.0,
            "adapt_peak": bool(ctx.adapt_speed_to_peak_power),
            "min_adapt_kmh": float(ctx.min_adapt_speed_mps) * 3.6,
        }
        print(terrain, summary["profiles"][terrain], flush=True)
    write_csv(out / "agadir_wheel_power.csv", rows)
    (out / "agadir_wheel_power_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
