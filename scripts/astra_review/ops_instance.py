"""Single operational-instance factory for solver and certificate."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from typing import Any

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.optimization.multiroute_placement_evaluation import (
    active_keys_for_installed,
)
from morocco_etruck.optimization.resource_transitions import hos_step_limits_from_minutes
from astra_review.clone_instance import clone_with_hos


def operational_instance(
    pack: dict[str, Any],
    *,
    installed: set[str],
    name: str,
    hos_in_search: bool = True,
    allowed_arc_ids=None,
):
    meta = pack["meta"]
    mid = meta["mission_id"]
    tmpl = pack["context"]["prepared"][mid].template
    permitted = set(active_keys_for_installed(list(pack["cfg"].sites), set(installed), tmpl))
    if allowed_arc_ids is None:
        mask = ((pack.get("masks") or {}).get(mid) or {}).get("all")
        allowed_arc_ids = None if mask is None else frozenset(mask)
    inst = clone_with_hos(
        tmpl,
        active_stations=permitted,
        name=name,
        allowed_arc_ids=allowed_arc_ids,
    )
    inst.apply_charge_taper = bool(meta.get("apply_taper", True))
    inst.hos_in_search = bool(hos_in_search)
    ts = max(1, int(getattr(inst, "time_step_min", 2) or 2))
    max_d, min_b, max_day = hos_step_limits_from_minutes(ts)
    inst.hos_max_continuous_driving_steps = int(max_d)
    inst.hos_min_break_steps = int(min_b)
    inst.hos_max_daily_driving_steps = int(max_day)
    if int(getattr(inst, "wait_max_steps", 0) or 0) < int(min_b):
        inst.wait_max_steps = int(min_b)
    inst.hos_rest_nodes = frozenset(inst.stations.keys()) | frozenset(inst.active_stations)
    return inst, permitted
