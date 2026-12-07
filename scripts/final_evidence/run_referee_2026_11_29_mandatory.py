#!/usr/bin/env python3
"""Mandatory completion (referee 2026-11-29): M1 weather, M2 DEM, M3 hot+resp
diagnosis rerun, M4 vehicle-physics sensitivity.

All treatments are typed pre-prepare inputs. Resumable: completed cells are
skipped based on the family CSVs. Traces persisted under traces/.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.refrigeration import respiration_heat_w  # noqa: E402
from morocco_etruck.energy.vehicle import load_vehicle  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
TRACES = OUT / "traces"
I3 = {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"}
RESP_W = respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=5.3)



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def _save_trace(row: dict, stem: str) -> str | None:
    TRACES.mkdir(parents=True, exist_ok=True)
    blob = {
        "solver_action_trace_json": row.get("solver_action_trace_json"),
        "action_trace_json": row.get("action_trace_json"),
        "status": row.get("status"),
        "solver_status": row.get("solver_status"),
        "certification_status": row.get("certification_status"),
        "physical_failure_reason": row.get("physical_failure_reason"),
        "audit_failure_reason": row.get("audit_failure_reason"),
        "preparation_fingerprint_sha256": row.get("preparation_fingerprint_sha256"),
        "min_soc": row.get("min_soc"),
        "weather_id": row.get("weather_id"),
        "weather_points_mode": row.get("weather_points_mode"),
        "terrain_profile_version": row.get("terrain_profile_version"),
    }
    raw = json.dumps(blob, allow_nan=False, sort_keys=True).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()[:16]
    path = TRACES / f"{stem}_{h}.json"
    path.write_bytes(raw + b"\n")
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _eval(pack, installed, *, stem: str, max_seconds: float = 300.0) -> dict:
    row = evaluate_prepared(
        pack, installed=set(installed), max_seconds=max_seconds,
        max_expansions=1_000_000, include_energy_only=False,
    )
    row["trace_path"] = _save_trace(row, stem)
    for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
        row.pop(k, None)
    return row


def _run_family(name: str, cells: list[dict], key_fields: list[str]) -> pd.DataFrame:
    path = OUT / f"{name}.csv"
    rows: list[dict] = []
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {tuple(str(r.get(k)) for k in key_fields) for r in rows}
    for cell in cells:
        key = tuple(str(cell["key"][k]) for k in key_fields)
        if key in done:
            print(f"[{name}] skip {key}", flush=True)
            continue
        print(f"[{name}] {key}", flush=True)
        pack = prepare_mission(**cell["prepare"])
        row = _eval(pack, cell["installed"], stem=cell["stem"])
        for k, v in cell["key"].items():
            row[k] = v
        row["family"] = name
        print(
            f"  -> solver={row.get('solver_status')} cert={row.get('certification_status')} "
            f"served={row.get('operationally_served')} min_soc={row.get('min_soc')} "
            f"reason={row.get('physical_failure_reason')}",
            flush=True,
        )
        rows.append(row)
        done.add(key)
        pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    return pd.DataFrame(rows)


def m3_cells() -> list[dict]:
    cells = []
    for vk, od, soc, tag, rw in [
        ("volvo_475", "casa_agadir", 0.8, "hot_tx_resp", RESP_W),
        ("volvo_475", "casa_agadir", 0.8, "hot_tx_on", 0.0),
        ("eactros_600", "casa_agadir", 0.5, "hot_tx_resp", RESP_W),
    ]:
        cells.append({
            "key": {"vehicle_key": vk, "od_id": od, "thermal_tag": tag},
            "prepare": dict(vehicle_key=vk, od_id=od, payload=5300.0, soc=soc,
                            weather_id="hot", refrigeration_on=True, respiration_w=rw),
            "installed": {"y_benguerir_ca"},
            "stem": f"m3_{vk}_{od}_{tag}",
        })
    return cells


def m1_cells() -> list[dict]:
    cells = []
    for od in ("casa_tangier", "tangier_casa", "fes_rabat", "casa_agadir"):
        for mode in ("pilot", "expanded"):
            cells.append({
                "key": {"vehicle_key": "eactros_600", "od_id": od, "weather_points_mode": mode},
                "prepare": dict(vehicle_key="eactros_600", od_id=od, payload=5300.0, soc=0.8,
                                weather_id="hot", refrigeration_on=True,
                                weather_points_mode=mode),
                "installed": I3,
                "stem": f"m1_eactros_600_{od}_{mode}",
            })
    return cells


def m2_cells() -> list[dict]:
    cells = []
    for od, soc in (("casa_marrakech", 0.5), ("casa_agadir", 0.5), ("agadir_casa", 0.8)):
        for ver in ("stored", "glo30_ma30", "glo30_ma90"):
            cells.append({
                "key": {"vehicle_key": "eactros_600", "od_id": od, "terrain_profile_version": ver},
                "prepare": dict(vehicle_key="eactros_600", od_id=od, payload=5300.0, soc=soc,
                                weather_id="cool", refrigeration_on=True,
                                terrain_profile_version=ver),
                "installed": I3,
                "stem": f"m2_eactros_600_{od}_{ver}",
            })
    return cells


def m4_cells() -> list[dict]:
    veh = load_vehicle(ROOT / "configs/vehicles/eactros_600.yaml")
    cells = [{
        "key": {"vehicle_key": "eactros_600", "od_id": "casa_marrakech", "vehicle_tag": "baseline"},
        "prepare": dict(vehicle_key="eactros_600", od_id="casa_marrakech", payload=5300.0,
                        soc=0.8, weather_id="cool", refrigeration_on=True),
        "installed": I3, "stem": "m4_eactros_600_casa_marrakech_baseline",
    }]
    for tag, kw in (
        ("cda_x1p10", {"cda_override": veh.CdA_m2 * 1.10}),
        ("crr_x1p20", {"crr_override": veh.Crr * 1.20}),
        ("eta_prop_x0p95", {"eta_prop_override": veh.eta_prop * 0.95}),
        ("paux_plus1000w", {"p_aux_w_override": veh.P_aux_w + 1000.0}),
    ):
        cells.append({
            "key": {"vehicle_key": "eactros_600", "od_id": "casa_marrakech", "vehicle_tag": tag},
            "prepare": dict(vehicle_key="eactros_600", od_id="casa_marrakech", payload=5300.0,
                            soc=0.8, weather_id="cool", refrigeration_on=True, **kw),
            "installed": I3, "stem": f"m4_eactros_600_casa_marrakech_{tag}",
        })
    return cells


def weather_assignment_stats() -> pd.DataFrame:
    """Nearest-point assignment shares + coverage distances on shortest paths."""
    import yaml

    from morocco_etruck.optimization.morocco_adapter import load_weather

    cfg = yaml.safe_load((ROOT / "configs/optimization/morocco_pilot.yaml").read_text())
    weathers = {"pilot": load_weather(cfg, weather_id="hot", root=ROOT)}
    cfgx = dict(cfg)
    cfgx["energy_pilot_config"] = "configs/energy/pilot_scenarios_expanded.yaml"
    weathers["expanded"] = load_weather(cfgx, weather_id="hot", root=ROOT)

    from morocco_etruck.optimization.multiroute_adapter import (
        load_multiroute_pilot_config,
    )

    pilot_cfg = load_multiroute_pilot_config(
        ROOT / "configs/optimization/multiroute_pilot.yaml", root=ROOT
    )
    path_rows = pd.read_csv(pilot_cfg.path_alternatives_csv)
    nodes = pd.read_csv(ROOT / "data/processed/multiroute/nodes.csv")
    coord = {int(r.node_id): (float(r.lat), float(r.lon)) for r in nodes.itertuples()}

    def hav(lat1, lon1, lat2, lon2):
        p = math.pi / 180.0
        a = (math.sin((lat2 - lat1) * p / 2) ** 2
             + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
        return 6371000.0 * 2 * math.asin(math.sqrt(a))

    rows = []
    for od in ("casa_tangier", "tangier_casa", "fes_rabat", "casa_agadir",
               "casa_marrakech", "casa_rabat"):
        sub = path_rows[(path_rows.od_id == od) & (path_rows.method == "shortest_distance")]
        if sub.empty:
            sub = path_rows[path_rows.od_id == od].head(1)
        if sub.empty:
            continue
        path = [int(x) for x in json.loads(sub.iloc[0]["node_path_json"])]
        pts = [coord[n] for n in path if n in coord]
        if len(pts) < 2:
            continue
        for mode, w in weathers.items():
            total_len = 0.0
            dist_km_weighted = 0.0
            share: dict[str, float] = {}
            for (la1, lo1), (la2, lo2) in zip(pts[:-1], pts[1:]):
                seg = hav(la1, lo1, la2, lo2)
                mlat, mlon = (la1 + la2) / 2, (lo1 + lo2) / 2
                wp = w.nearest(mlat, mlon)
                share[wp.point_id] = share.get(wp.point_id, 0.0) + seg
                dist_km_weighted += seg * hav(mlat, mlon, wp.lat, wp.lon) / 1000.0
                total_len += seg
            rows.append({
                "od_id": od, "weather_points_mode": mode,
                "route_km": total_len / 1000.0,
                "assigned_points": ",".join(sorted(share)),
                "dominant_point": max(share, key=share.get),
                "dominant_share": max(share.values()) / total_len,
                "mean_distance_to_assigned_point_km": dist_km_weighted / total_len,
                **{f"share_{k}": v / total_len for k, v in sorted(share.items())},
            })
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "m1_weather_assignment_stats.csv", index=False, lineterminator="\n")
    return df


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "m3"):
        _run_family("m3_hot_resp_rerun", m3_cells(), ["vehicle_key", "od_id", "thermal_tag"])
    if which in ("all", "m1"):
        _run_family("m1_weather_expanded", m1_cells(), ["vehicle_key", "od_id", "weather_points_mode"])
        weather_assignment_stats()
    if which in ("all", "m2"):
        _run_family("m2_dem_processed", m2_cells(), ["vehicle_key", "od_id", "terrain_profile_version"])
    if which in ("all", "m4"):
        _run_family("m4_vehicle_sensitivity", m4_cells(), ["vehicle_key", "od_id", "vehicle_tag"])
    print("MANDATORY RUNNER DONE", which, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
