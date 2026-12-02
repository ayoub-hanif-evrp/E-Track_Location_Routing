#!/usr/bin/env python3
"""Smoke: expanded weather + processed DEM + vehicle overrides reach physics."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]
from protocol_prepare import prepare_mission  # noqa: E402

pack = prepare_mission(
    vehicle_key="volvo_475", od_id="casa_tangier", payload=5300, soc=0.8,
    weather_id="hot", weather_points_mode="expanded",
)
print("expanded points:", pack["meta"]["weather_points_effective"])
ctx = pack["context"]["prepared"][pack["meta"]["mission_id"]].ctx
print("n weather points in ctx:", len(ctx.weather.points))

pack2 = prepare_mission(
    vehicle_key="eactros_600", od_id="casa_marrakech", payload=5300, soc=0.8,
    weather_id="cool", terrain_profile_version="glo30_ma30", cda_override=7.5,
)
ctx2 = pack2["context"]["prepared"][pack2["meta"]["mission_id"]].ctx
srcs = sorted({m.terrain.source for m in ctx2.macros_by_arc_id.values()})
print("terrain sources:", srcs[:3], "CdA:", ctx2.vehicle.CdA_m2)
print("fp differs:", pack["meta"]["preparation_fingerprint_sha256"] != pack2["meta"]["preparation_fingerprint_sha256"])
print("SMOKE OK")
