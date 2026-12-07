"""Build production RoutingInstance from frozen B2 plain-data fixtures."""
from __future__ import annotations

from typing import Any

from morocco_etruck.optimization.problem import ArcData, DriveTableEntry, RoutingInstance, StationData


def instance_from_spec(spec: dict[str, Any]) -> RoutingInstance:
    arcs: list[ArcData] = []
    for a in spec["arcs"]:
        table = None
        if a.get("drive_table"):
            table = {}
            for k, ent in a["drive_table"].items():
                e_tr_s, e_tl_s = str(k).split(",", 1)
                e_tr = int(e_tr_s)
                e_tl = None if e_tl_s in {"None", "none", ""} else int(e_tl_s)
                table[(e_tr, e_tl)] = DriveTableEntry(
                    feasible=bool(ent.get("feasible", False)),
                    dt_steps=int(ent.get("dt", 0)),
                    E_end_truck=int(ent.get("E_end_truck", 0)),
                    E_end_trailer=(
                        None
                        if ent.get("E_end_trailer") is None
                        else int(ent["E_end_trailer"])
                    ),
                    reason=ent.get("reason"),
                )
        arcs.append(
            ArcData(
                u=a["u"],
                v=a["v"],
                dt_steps=int(a.get("dt", 1)),
                dE_truck_kwh=int(a.get("dE_truck", 0)),
                dE_trailer_kwh=int(a.get("dE_trailer", 0)),
                road_cost=int(a["cost"]),
                power_ok=bool(a.get("power_ok", True)),
                arc_id=a.get("arc_id"),
                drive_table=table,
            )
        )
    stations = {
        sid: StationData(
            sid,
            power_kw=float(st["power_kw"]),
            eta=float(st["eta"]),
            price_cents_per_grid_kwh=int(st["price"]),
        )
        for sid, st in (spec.get("stations") or {}).items()
    }
    hos = spec.get("hos") or {}
    return RoutingInstance(
        name=str(spec["name"]),
        nodes=list(spec["nodes"]),
        arcs=arcs,
        origin=spec["origin"],
        destination=spec["destination"],
        deadline_steps=int(spec["deadline"]),
        E_truck_cap=int(spec["E_truck_cap"]),
        E_truck_min=int(spec["E_truck_min"]),
        E_truck_init=int(spec["E_truck_init"]),
        E_trailer_cap=spec.get("E_trailer_cap"),
        E_trailer_min=spec.get("E_trailer_min"),
        E_trailer_init=spec.get("E_trailer_init"),
        stations=stations,
        active_stations=set(spec.get("active_stations") or []),
        power_source=str(spec.get("power_source") or "A"),
        refrigeration_on=bool(spec.get("refrigeration_on", False)),
        aux_kwh_per_step=int(spec.get("aux_kwh_per_step") or 0),
        tru_kwh_per_step=int(spec.get("tru_kwh_per_step") or 0),
        wait_max_steps=int(spec.get("wait_max_steps") or 0),
        time_step_min=int(spec.get("time_step_min") or 5),
        energy_quantum_kwh=int(spec.get("energy_quantum_kwh") or 1),
        apply_charge_taper=bool(spec.get("apply_charge_taper", False)),
        hos_in_search=bool(hos.get("enabled", False)),
        hos_max_continuous_driving_steps=hos.get("max_cont_steps"),
        hos_min_break_steps=hos.get("min_break_steps"),
        hos_max_daily_driving_steps=hos.get("max_daily_steps"),
        hos_rest_nodes=set(hos["rest_nodes"]) if hos.get("rest_nodes") is not None else None,
    )
