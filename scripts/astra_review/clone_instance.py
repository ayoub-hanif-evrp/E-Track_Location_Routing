"""Clone a routing instance and carry HOS fields the frozen adapter omits."""
from __future__ import annotations

from morocco_etruck.optimization.multiroute_adapter import clone_physics_instance_for_subset


def clone_with_hos(template, *, active_stations, name: str, allowed_arc_ids=None):
    inst = clone_physics_instance_for_subset(
        template,
        active_stations=set(active_stations),
        name=name,
        allowed_arc_ids=allowed_arc_ids,
    )
    inst.hos_in_search = bool(getattr(template, "hos_in_search", False))
    inst.hos_max_continuous_driving_steps = getattr(
        template, "hos_max_continuous_driving_steps", None
    )
    inst.hos_min_break_steps = getattr(template, "hos_min_break_steps", None)
    inst.hos_max_daily_driving_steps = getattr(template, "hos_max_daily_driving_steps", None)
    inst.hos_rest_nodes = getattr(template, "hos_rest_nodes", None)
    return inst
