#!/usr/bin/env python3
"""Shared scientific preparation helper (closure 2026-11-28).

Always applies realistic speed-policy patch, records effective protocol fields,
and includes them in Stage-C prep cache keys.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

import morocco_etruck.optimization.multiroute_placement_evaluation as mpe  # noqa: E402
import run_stage_c_hos_national as stage_c  # noqa: E402
from morocco_etruck.optimization.resource_transitions import (  # noqa: E402
    hos_step_limits_from_minutes,
)

# Closure default for *new* experiments after P0.1.
DEFAULT_TIME_STEP_MIN = 2
DEFAULT_Q = 2


def protocol_fingerprint(
    *,
    vehicle_key: str,
    od_id: str,
    payload: float,
    soc: float,
    q: int,
    time_step_min: int,
    speed_patch: bool,
    apply_taper: bool,
    refrigeration_on: bool,
    weather_id: str = "cool",
    soc_min: float | None = None,
    charge_power_derate: float | None = None,
    respiration_w: float | None = None,
    cda_override: float | None = None,
    crr_override: float | None = None,
    eta_prop_override: float | None = None,
    eta_regen_override: float | None = None,
    p_aux_w_override: float | None = None,
    cruise_mps_override: float | None = None,
    weather_points_mode: str = "pilot",
    terrain_profile_version: str = "stored",
    full_sha: bool = False,
) -> str:
    blob = json.dumps(
        {
            "vehicle_key": vehicle_key,
            "od_id": od_id,
            "payload": float(payload),
            "soc": float(soc),
            "q": int(q),
            "time_step_min": int(time_step_min),
            "speed_patch": bool(speed_patch),
            "apply_taper": bool(apply_taper),
            "refrigeration_on": bool(refrigeration_on),
            "weather_id": str(weather_id),
            "soc_min": None if soc_min is None else float(soc_min),
            "charge_power_derate": None
            if charge_power_derate is None
            else float(charge_power_derate),
            "respiration_w": None if respiration_w is None else float(respiration_w),
            "cda_override": None if cda_override is None else float(cda_override),
            "crr_override": None if crr_override is None else float(crr_override),
            "eta_prop_override": None
            if eta_prop_override is None
            else float(eta_prop_override),
            "eta_regen_override": None
            if eta_regen_override is None
            else float(eta_regen_override),
            "p_aux_w_override": None
            if p_aux_w_override is None
            else float(p_aux_w_override),
            "cruise_mps_override": None
            if cruise_mps_override is None
            else float(cruise_mps_override),
            "weather_points_mode": str(weather_points_mode),
            "terrain_profile_version": str(terrain_profile_version),
            "hos_rounding": "floor_drive_ceil_break",
        },
        sort_keys=True,
        allow_nan=False,
    )
    digest = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    return digest if full_sha else digest[:16]


def prepare_mission(
    *,
    vehicle_key: str,
    od_id: str,
    payload: float,
    soc: float,
    q: int = DEFAULT_Q,
    time_step_min: int = DEFAULT_TIME_STEP_MIN,
    apply_taper: bool = True,
    speed_patch: bool = True,
    refrigeration_on: bool = True,
    weather_id: str = "cool",
    soc_min: float | None = None,
    charge_power_derate: float | None = None,
    respiration_w: float | None = None,
    cda_override: float | None = None,
    crr_override: float | None = None,
    eta_prop_override: float | None = None,
    eta_regen_override: float | None = None,
    p_aux_w_override: float | None = None,
    cruise_mps_override: float | None = None,
    weather_points_mode: str = "pilot",
    terrain_profile_version: str = "stored",
) -> dict[str, Any]:
    """Prepare one OD mission under the authoritative closure protocol.

    All physical treatments (refrigeration, weather, reserve, charge derate,
    respiration) are applied BEFORE physics construction. Never mutate after tables exist.
    """
    if weather_id in {"warm"}:
        raise ValueError(
            "INPUT_FAILED: weather_id='warm' is not configured; use 'hot' or 'cool'"
        )
    true_loader = mpe.load_multiroute_pilot_config
    speed_orig = None
    if speed_patch:
        speed_orig = stage_c._patch_realistic_speed_policy()

    try:
        current = mpe.load_multiroute_pilot_config
        # Deadline wall-clock held at 20 h (240 steps @ 5 min).
        deadline = int(round(240 * 5 / float(time_step_min)))

        def wrapped(path, *, root=None):
            pilot = current(path, root=root if root is not None else ROOT)
            return dataclasses.replace(
                pilot,
                time_step_min=int(time_step_min),
                deadline_steps=int(deadline),
            )

        mpe.load_multiroute_pilot_config = wrapped

        # Cache key includes scientific factors (not only payload/SOC/q).
        max_d, min_b, max_day = hos_step_limits_from_minutes(int(time_step_min))
        stage_c._PREP_CACHE.clear()

        cfg, vehicle, context, masks = stage_c._prepare_one(
            vehicle_key=vehicle_key,
            od_id=od_id,
            payload=payload,
            soc=soc,
            q=q,
            refrigeration_on=bool(refrigeration_on),
            weather_id=str(weather_id),
            soc_min=None if soc_min is None else float(soc_min),
            charge_power_derate=None
            if charge_power_derate is None
            else float(charge_power_derate),
            respiration_w=None if respiration_w is None else float(respiration_w),
            cda_override=None if cda_override is None else float(cda_override),
            crr_override=None if crr_override is None else float(crr_override),
            eta_prop_override=None
            if eta_prop_override is None
            else float(eta_prop_override),
            eta_regen_override=None
            if eta_regen_override is None
            else float(eta_regen_override),
            p_aux_w_override=None
            if p_aux_w_override is None
            else float(p_aux_w_override),
            cruise_mps_override=None
            if cruise_mps_override is None
            else float(cruise_mps_override),
            weather_points_mode=str(weather_points_mode),
            terrain_profile_version=str(terrain_profile_version),
        )
        mid = context["missions"][0].id
        tmpl = context["prepared"][mid].template
        ctx = context["prepared"][mid].ctx
        tmpl.apply_charge_taper = bool(apply_taper)
        # Ensure wait budget matches ceil break.
        if int(getattr(tmpl, "wait_max_steps", 0) or 0) < min_b:
            tmpl.wait_max_steps = int(min_b)

        assert bool(tmpl.refrigeration_on) == bool(refrigeration_on), (
            tmpl.refrigeration_on,
            refrigeration_on,
        )
        if bool(getattr(ctx, "weather_assumed", False)):
            raise ValueError(
                f"INPUT_FAILED: weather_assumed for weather_id={weather_id!r}; "
                "certified historical runs require real fixtures"
            )
        effective_soc_min = float(vehicle.soc_min)
        if soc_min is not None:
            assert abs(effective_soc_min - float(soc_min)) < 1e-12, (
                effective_soc_min,
                soc_min,
            )
            expected_emin = int(math.ceil(float(soc_min) * float(vehicle.usable_kwh) / q) * q)
            assert int(tmpl.E_truck_min) == expected_emin, (
                tmpl.E_truck_min,
                expected_emin,
            )

        # Typed vehicle overrides must be effective in the prepared physics
        # BEFORE any table is read (ctx.vehicle is the table-building object).
        _eff_vehicle = getattr(ctx, "vehicle", None)
        if _eff_vehicle is not None:
            for _attr, _req in (
                ("CdA_m2", cda_override),
                ("Crr", crr_override),
                ("eta_prop", eta_prop_override),
                ("eta_regen", eta_regen_override),
                ("P_aux_w", p_aux_w_override),
                ("cruise_mps", cruise_mps_override),
            ):
                if _req is not None:
                    assert abs(float(getattr(_eff_vehicle, _attr)) - float(_req)) < 1e-12, (
                        _attr,
                        getattr(_eff_vehicle, _attr),
                        _req,
                    )
        if str(weather_points_mode) == "expanded":
            _pts = set(getattr(ctx.weather, "points", {}).keys())
            assert len(_pts) >= 8, f"expanded weather points not effective: {_pts}"

        prep_fp_full = protocol_fingerprint(
            vehicle_key=vehicle_key,
            od_id=od_id,
            payload=payload,
            soc=soc,
            q=q,
            time_step_min=time_step_min,
            speed_patch=speed_patch,
            apply_taper=apply_taper,
            refrigeration_on=bool(refrigeration_on),
            weather_id=str(weather_id),
            soc_min=None if soc_min is None else float(soc_min),
            charge_power_derate=None
            if charge_power_derate is None
            else float(charge_power_derate),
            respiration_w=None if respiration_w is None else float(respiration_w),
            cda_override=None if cda_override is None else float(cda_override),
            crr_override=None if crr_override is None else float(crr_override),
            eta_prop_override=None
            if eta_prop_override is None
            else float(eta_prop_override),
            eta_regen_override=None
            if eta_regen_override is None
            else float(eta_regen_override),
            p_aux_w_override=None
            if p_aux_w_override is None
            else float(p_aux_w_override),
            cruise_mps_override=None
            if cruise_mps_override is None
            else float(cruise_mps_override),
            weather_points_mode=str(weather_points_mode),
            terrain_profile_version=str(terrain_profile_version),
            full_sha=True,
        )
        meta = {
            "vehicle_key": vehicle_key,
            "od_id": od_id,
            "payload_kg": float(payload),
            "soc_frac": float(soc),
            "q": int(q),
            "time_step_min": int(time_step_min),
            "deadline_steps": int(deadline),
            "deadline_wall_h": float(deadline * time_step_min) / 60.0,
            "speed_patch": bool(speed_patch),
            "apply_taper": bool(apply_taper),
            "refrigeration_on": bool(refrigeration_on),
            "weather_id": str(weather_id),
            "soc_min": effective_soc_min,
            "charge_power_derate": None
            if charge_power_derate is None
            else float(charge_power_derate),
            "respiration_w": float(respiration_w or 0.0),
            "cda_override": None if cda_override is None else float(cda_override),
            "crr_override": None if crr_override is None else float(crr_override),
            "eta_prop_override": None
            if eta_prop_override is None
            else float(eta_prop_override),
            "eta_regen_override": None
            if eta_regen_override is None
            else float(eta_regen_override),
            "p_aux_w_override": None
            if p_aux_w_override is None
            else float(p_aux_w_override),
            "cruise_mps_override": None
            if cruise_mps_override is None
            else float(cruise_mps_override),
            "weather_points_mode": str(weather_points_mode),
            "terrain_profile_version": str(terrain_profile_version),
            "weather_points_effective": sorted(
                str(k) for k in getattr(ctx.weather, "points", {}).keys()
            )
            if getattr(ctx, "weather", None) is not None
            else [],
            "weather_assumed": bool(getattr(ctx, "weather_assumed", False)),
            "hos_max_continuous_steps": max_d,
            "hos_min_break_steps": min_b,
            "hos_max_daily_steps": max_day,
            "hos_rounding": "floor_drive_ceil_break",
            "protocol_fp": prep_fp_full[:16],
            "preparation_fingerprint_sha256": prep_fp_full,
            "E_truck_init_kwh": int(tmpl.E_truck_init),
            "E_truck_min_kwh": int(tmpl.E_truck_min),
            "E_truck_cap_kwh": int(tmpl.E_truck_cap),
            "usable_kwh": float(vehicle.usable_kwh),
            "mission_id": mid,
        }
        # Assert effective settings after prepare.
        assert int(tmpl.time_step_min) == int(time_step_min), meta
        assert bool(tmpl.apply_charge_taper) == bool(apply_taper), meta
        return {
            "cfg": cfg,
            "vehicle": vehicle,
            "context": context,
            "masks": masks,
            "meta": meta,
            "fridge_path": stage_c.FRIDGE,
        }
    finally:
        if speed_orig is not None:
            mpe.load_multiroute_pilot_config = speed_orig
        else:
            mpe.load_multiroute_pilot_config = true_loader
        stage_c._PREP_CACHE.clear()


# Closure campaign default: ops-only under a bounded wall-clock.
# Dual energy-only solve doubles cost and is not required for coverage panels.
CLOSURE_MAX_SECONDS = 120.0
CLOSURE_MAX_EXPANSIONS = 500_000


def evaluate_prepared(
    prep_pack: dict[str, Any],
    *,
    installed: set[str],
    max_seconds: float | None = None,
    max_expansions: int | None = None,
    include_energy_only: bool = False,
) -> dict[str, Any]:
    from run_final_operational_correction import evaluate_mission_operational

    context = prep_pack["context"]
    masks = prep_pack["masks"]
    cfg = prep_pack["cfg"]
    vehicle = prep_pack["vehicle"]
    meta = prep_pack["meta"]
    mid = meta["mission_id"]
    taper = bool(meta["apply_taper"])

    def _mutate(inst):
        inst.apply_charge_taper = taper
        _, min_b, _ = hos_step_limits_from_minutes(int(meta["time_step_min"]))
        if int(getattr(inst, "wait_max_steps", 0) or 0) < min_b:
            inst.wait_max_steps = int(min_b)

    mr = evaluate_mission_operational(
        prep=context["prepared"][mid],
        cfg=cfg,
        installed=set(installed),
        mask=frozenset(masks[mid]["all"]),
        vehicle=vehicle,
        fridge_path=prep_pack["fridge_path"],
        max_seconds=float(
            max_seconds if max_seconds is not None else CLOSURE_MAX_SECONDS
        ),
        max_expansions=int(
            max_expansions if max_expansions is not None else CLOSURE_MAX_EXPANSIONS
        ),
        include_energy_only=bool(include_energy_only),
        mutate_ops_instance=_mutate,
    )
    row = dict(mr)
    row.update(meta)
    row["installed"] = ",".join(sorted(installed))
    row["include_energy_only"] = bool(include_energy_only)
    row["eval_max_seconds"] = float(
        max_seconds if max_seconds is not None else CLOSURE_MAX_SECONDS
    )
    return row
