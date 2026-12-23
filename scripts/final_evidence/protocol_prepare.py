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


def _file_sha256(path: Path | None) -> str | None:
    if path is None:
        return None
    p = Path(path)
    if not p.is_file():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _module_code_identity() -> dict[str, str]:
    """Content hashes of physics/prep/solver modules (no commit self-reference)."""
    from morocco_etruck.optimization.drive_table_cache import file_sha256

    roots = [
        ROOT / "scripts" / "final_evidence" / "protocol_prepare.py",
        ROOT / "src" / "morocco_etruck" / "optimization" / "resource_transitions.py",
        ROOT / "src" / "morocco_etruck" / "optimization" / "dominance.py",
        ROOT / "src" / "morocco_etruck" / "optimization" / "label_setting.py",
        ROOT / "src" / "morocco_etruck" / "optimization" / "drive_table_cache.py",
        ROOT / "src" / "morocco_etruck" / "energy" / "battery_bounds.py",
    ]
    out: dict[str, str] = {}
    for p in roots:
        if p.is_file():
            out[str(p.relative_to(ROOT)).replace("\\", "/")] = file_sha256(p)
    return out


def build_preparation_content_identity(
    *,
    vehicle_yaml: Path | None,
    fridge_yaml: Path | None,
    weather_fixture_paths: list[Path] | None,
    E_truck_init_kwh: int,
    E_truck_min_kwh: int,
    E_truck_cap_kwh: int,
    usable_kwh: float,
    station_powers_kw: dict[str, float],
    hos_rest_nodes: list[str],
    hos_max_continuous_steps: int,
    hos_min_break_steps: int,
    hos_max_daily_steps: int,
    deadline_steps: int,
    terrain_profile_version: str,
    terrain_hash: str | None,
    route_mask_hash: str | None,
    weather_points_effective: list[str],
    weather_assumed: bool,
    effective_vehicle_digest: str | None,
    effective_fridge_digest: str | None,
    speed_policy_digest: str | None,
) -> dict[str, Any]:
    """Canonical content-addressed preparation identity (full SHA inputs)."""
    wx_paths = sorted(str(Path(p).as_posix()) for p in (weather_fixture_paths or []))
    wx_bytes = {
        str(Path(p).as_posix()): _file_sha256(Path(p))
        for p in (weather_fixture_paths or [])
        if Path(p).is_file()
    }
    return {
        "vehicle_yaml_sha256": _file_sha256(vehicle_yaml),
        "fridge_yaml_sha256": _file_sha256(fridge_yaml),
        "weather_fixture_paths": wx_paths,
        "weather_fixture_sha256": wx_bytes,
        "weather_points_effective": list(weather_points_effective),
        "weather_assumed": bool(weather_assumed),
        "E_truck_init_kwh": int(E_truck_init_kwh),
        "E_truck_min_kwh": int(E_truck_min_kwh),
        "E_truck_cap_kwh": int(E_truck_cap_kwh),
        "usable_kwh": float(usable_kwh),
        "station_powers_kw": {str(k): float(v) for k, v in sorted(station_powers_kw.items())},
        "hos_rest_nodes": sorted(str(n) for n in hos_rest_nodes),
        "hos_max_continuous_steps": int(hos_max_continuous_steps),
        "hos_min_break_steps": int(hos_min_break_steps),
        "hos_max_daily_steps": int(hos_max_daily_steps),
        "deadline_steps": int(deadline_steps),
        "terrain_profile_version": str(terrain_profile_version),
        "terrain_hash": terrain_hash,
        "route_mask_hash": route_mask_hash,
        "effective_vehicle_digest": effective_vehicle_digest,
        "effective_fridge_digest": effective_fridge_digest,
        "speed_policy_digest": speed_policy_digest,
        "code_identity": _module_code_identity(),
        "hos_rounding": "floor_drive_ceil_break",
    }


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
    init_energy_policy: str = "legacy_round",
    content_identity: dict[str, Any] | None = None,
    full_sha: bool = False,
) -> str:
    """Preparation identity = treatment labels + content-addressed inputs.

    Scenario names alone are never sufficient: when ``content_identity`` is
    omitted the digest still includes the treatment vector (legacy callers),
    but ``prepare_mission`` always supplies the content block.
    """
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
            "init_energy_policy": str(init_energy_policy or "legacy_round"),
            "hos_rounding": "floor_drive_ceil_break",
            "content_identity": content_identity,
        },
        sort_keys=True,
        allow_nan=False,
        default=str,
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
    init_energy_policy: str = "legacy_round",
) -> dict[str, Any]:
    """Prepare one OD mission under the authoritative closure protocol.

    All physical treatments (refrigeration, weather, reserve, charge derate,
    respiration) are applied BEFORE physics construction. Never mutate after tables exist.
    """
    if weather_id in {"warm"}:
        raise ValueError(
            "INPUT_FAILED: weather_id='warm' is not configured; use 'hot' or 'cool'"
        )
    policy = str(init_energy_policy or "legacy_round")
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
            init_energy_policy=policy,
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

        from morocco_etruck.optimization.drive_table_cache import (  # noqa: WPS433
            effective_params_digest,
            speed_policy_digest,
        )
        from morocco_etruck.optimization.numerical_semantics import (  # noqa: WPS433
            diagnose_initial_energy,
        )
        from run_paper_scientific_results_campaign import VEHICLES  # noqa: WPS433

        vehicle_yaml = Path(VEHICLES[str(vehicle_key)])
        if not vehicle_yaml.is_absolute():
            vehicle_yaml = ROOT / vehicle_yaml
        fridge_yaml = Path(stage_c.FRIDGE)
        if not fridge_yaml.is_absolute():
            fridge_yaml = ROOT / fridge_yaml

        from resolved_input_provenance import (  # noqa: WPS433
            ProvenanceError,
            build_full_run_identity,
            build_infrastructure_identity,
            build_physical_preparation_identity,
            graph_member_provenance,
            synthetic_terrain_provenance,
            terrain_directory_provenance,
            weather_fixture_provenance,
        )

        wx = getattr(ctx, "weather", None)
        wx_date = getattr(wx, "date", None) if wx is not None else None
        wx_points = (
            sorted(str(k) for k in getattr(wx, "points", {}).keys())
            if wx is not None
            else []
        )
        # Prefer paths attached by the loader at resolution time (Phase A3).
        weather_fixture_paths: list[Path] = list(
            getattr(wx, "resolved_fixture_paths", None) or []
        )
        weather_assumed = bool(getattr(ctx, "weather_assumed", False))
        try:
            weather_prov = weather_fixture_provenance(
                weather_fixture_paths,
                weather_id=str(weather_id),
                weather_date=None if wx_date is None else str(wx_date),
                weather_points=wx_points,
                weather_assumed=weather_assumed,
                mode=str(weather_points_mode),
                root=ROOT,
                require_real=not weather_assumed,
            )
        except ProvenanceError as exc:
            raise ValueError(str(exc)) from exc

        station_powers = {
            sid: float(st.power_kw)
            for sid, st in (tmpl.stations or {}).items()
        }
        rest_nodes = sorted(
            str(n)
            for n in (
                getattr(tmpl, "hos_rest_nodes", None)
                or frozenset(tmpl.stations.keys())
            )
        )
        # Terrain digest must come from the prepared context / elevation directory.
        terrain_hash = getattr(ctx, "terrain_hash", None)
        elev_dir = getattr(ctx, "elevation_dir", None)
        tpv = str(terrain_profile_version)
        try:
            if tpv in {"glo30_ma30", "glo30_ma90"} or (
                str(getattr(ctx, "terrain_mode", "")) == "dem" and elev_dir
            ):
                elev_path = Path(elev_dir) if elev_dir else (
                    ROOT / "data/processed/multiroute" / (
                        "elevation_glo30_ma30" if "ma30" in tpv else "elevation_glo30_ma90"
                    )
                )
                terrain_prov = terrain_directory_provenance(
                    elev_path, profile_version=tpv, root=ROOT, require_profiles=True
                )
                terrain_hash = terrain_prov["content_digest_sha256"]
            elif tpv == "stored":
                elev_path = Path(elev_dir) if elev_dir else (
                    ROOT / "data/processed/multiroute/elevation"
                )
                if elev_path.is_dir() and any(elev_path.glob("arc_*.json")):
                    terrain_prov = terrain_directory_provenance(
                        elev_path, profile_version=tpv, root=ROOT, require_profiles=True
                    )
                    terrain_hash = terrain_prov["content_digest_sha256"]
                else:
                    raise ProvenanceError(
                        "INPUT_FAILED: stored terrain directory missing or empty; "
                        f"elevation_dir={elev_path}"
                    )
            else:
                terrain_prov = synthetic_terrain_provenance(
                    profile_version=tpv, reason=f"explicit_non_dem:{tpv}"
                )
                terrain_hash = terrain_prov["content_digest_sha256"]
        except ProvenanceError as exc:
            raise ValueError(str(exc)) from exc
        if not terrain_hash:
            raise ValueError(
                "INPUT_FAILED: terrain_hash is null after resolution "
                f"(terrain_profile_version={tpv!r})"
            )

        # Mask hash from prepared masks if present (all-arcs set).
        route_mask_hash = None
        try:
            mask_all = masks[mid]["all"]
            route_mask_hash = hashlib.sha256(
                json.dumps(sorted(str(a) for a in mask_all), allow_nan=False).encode(
                    "utf-8"
                )
            ).hexdigest()
        except Exception:  # noqa: BLE001
            route_mask_hash = None

        graph_prov = graph_member_provenance(root=ROOT, require_present=True)
        eff_vehicle_digest = effective_params_digest(getattr(ctx, "vehicle", None))
        eff_fridge_digest = effective_params_digest(getattr(ctx, "fridge", None))
        live_sp = getattr(ctx, "speed_policy", None)
        if not live_sp:
            raise ValueError("INPUT_FAILED: live ctx.speed_policy is missing")
        live_peak = bool(live_sp.get("adapt_speed_to_peak_power", False))
        live_cont = bool(live_sp.get("adapt_speed_to_continuous_power", False))
        if live_peak != bool(getattr(ctx, "adapt_speed_to_peak_power", False)):
            raise ValueError("INPUT_FAILED: contradictory peak speed-adaptation flags")
        if live_cont != bool(getattr(ctx, "adapt_speed_to_continuous_power", False)):
            raise ValueError(
                "INPUT_FAILED: contradictory continuous speed-adaptation flags"
            )
        # Hash the live policy actually stored on the mission context.
        # Historical closeout-a3-v1 digests that looked up ctx.cfg remain frozen
        # in results/final_evidence and must not be rewritten.
        spd_digest = speed_policy_digest(live_sp)
        physical_id = build_physical_preparation_identity(
            graph=graph_prov,
            terrain=terrain_prov,
            weather=weather_prov,
            vehicle_yaml_sha256=_file_sha256(vehicle_yaml),
            fridge_yaml_sha256=_file_sha256(fridge_yaml),
            effective_vehicle_digest=eff_vehicle_digest,
            effective_fridge_digest=eff_fridge_digest,
            speed_policy_digest=spd_digest,
            energy={
                "E_truck_init_kwh": int(tmpl.E_truck_init),
                "E_truck_min_kwh": int(tmpl.E_truck_min),
                "E_truck_cap_kwh": int(tmpl.E_truck_cap),
                "usable_kwh": float(vehicle.usable_kwh),
            },
            hos={
                "hos_rest_nodes": rest_nodes,
                "hos_max_continuous_steps": int(max_d),
                "hos_min_break_steps": int(min_b),
                "hos_max_daily_steps": int(max_day),
                "deadline_steps": int(deadline),
                "hos_rounding": "floor_drive_ceil_break",
            },
            grids={
                "q": int(q),
                "time_step_min": int(time_step_min),
                "apply_taper": bool(apply_taper),
            },
            route_mask_hash=route_mask_hash,
            od_id=str(od_id),
            treatment_labels={
                "vehicle_key": vehicle_key,
                "payload": float(payload),
                "soc": float(soc),
                "weather_id": str(weather_id),
                "refrigeration_on": bool(refrigeration_on),
                "speed_patch": bool(speed_patch),
                "terrain_profile_version": tpv,
                "weather_points_mode": str(weather_points_mode),
                "init_energy_policy": policy,
            },
            code_identity=_module_code_identity(),
        )
        infra_id = build_infrastructure_identity(
            declared_station_ids=list(station_powers.keys()),
            effective_station_powers_kw=station_powers,
            hos_rest_nodes=rest_nodes,
            installation_label=None,
        )
        full_run_id = build_full_run_identity(
            physical=physical_id, infrastructure=infra_id
        )
        # Keep legacy content_identity block for cache compatibility, with real digests.
        content_identity = build_preparation_content_identity(
            vehicle_yaml=vehicle_yaml,
            fridge_yaml=fridge_yaml,
            weather_fixture_paths=weather_fixture_paths,
            E_truck_init_kwh=int(tmpl.E_truck_init),
            E_truck_min_kwh=int(tmpl.E_truck_min),
            E_truck_cap_kwh=int(tmpl.E_truck_cap),
            usable_kwh=float(vehicle.usable_kwh),
            station_powers_kw=station_powers,
            hos_rest_nodes=rest_nodes,
            hos_max_continuous_steps=int(max_d),
            hos_min_break_steps=int(min_b),
            hos_max_daily_steps=int(max_day),
            deadline_steps=int(deadline),
            terrain_profile_version=str(terrain_profile_version),
            terrain_hash=str(terrain_hash),
            route_mask_hash=route_mask_hash,
            weather_points_effective=wx_points,
            weather_assumed=weather_assumed,
            effective_vehicle_digest=eff_vehicle_digest,
            effective_fridge_digest=eff_fridge_digest,
            speed_policy_digest=spd_digest,
        )
        content_identity["weather_fixture_sha256"] = weather_prov.get("fixture_sha256") or {}
        content_identity["resolved_physical_identity_sha256"] = physical_id["identity_sha256"]
        content_identity["resolved_run_identity_sha256"] = full_run_id["run_identity_sha256"]
        content_identity["identity_schema_version"] = physical_id["identity_schema_version"]
        ctx.resolved_provenance = {
            "physical_preparation": physical_id,
            "infrastructure_optimization": infra_id,
            "full_run_identity": full_run_id,
        }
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
            init_energy_policy=policy,
            content_identity=content_identity,
            full_sha=True,
        )
        init_diag = diagnose_initial_energy(
            soc_frac=float(soc),
            usable_kwh=float(vehicle.usable_kwh),
            quantum_kwh=int(q),
            effective_init_kwh=int(tmpl.E_truck_init),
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
            "init_energy_policy": policy,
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
            "weather_points_effective": wx_points,
            "weather_assumed": bool(getattr(ctx, "weather_assumed", False)),
            "hos_max_continuous_steps": max_d,
            "hos_min_break_steps": min_b,
            "hos_max_daily_steps": max_day,
            "hos_rounding": "floor_drive_ceil_break",
            "protocol_fp": prep_fp_full[:16],
            "preparation_fingerprint_sha256": prep_fp_full,
            "preparation_content_identity_json": json.dumps(
                content_identity, sort_keys=True, allow_nan=False, default=str
            ),
            "terrain_hash": str(terrain_hash),
            "weather_fixture_paths": [
                str(Path(p).as_posix()) for p in weather_fixture_paths
            ],
            "weather_fixture_sha256": weather_prov.get("fixture_sha256") or {},
            "resolved_physical_identity_sha256": physical_id["identity_sha256"],
            "resolved_run_identity_sha256": full_run_id["run_identity_sha256"],
            "identity_schema_version": physical_id["identity_schema_version"],
            "E_truck_init_kwh": int(tmpl.E_truck_init),
            "E_truck_min_kwh": int(tmpl.E_truck_min),
            "E_truck_cap_kwh": int(tmpl.E_truck_cap),
            "usable_kwh": float(vehicle.usable_kwh),
            "mission_id": mid,
            "nominal_init_kwh": init_diag["nominal_init_kwh"],
            "corrected_floor_q_init_kwh": init_diag["corrected_floor_q_init_kwh"],
            "undeclared_init_kwh_vs_floor_q": init_diag[
                "undeclared_init_kwh_vs_floor_q"
            ],
            "historical_rounding_policy": init_diag["historical_rounding_policy"],
            "corrected_rounding_policy": init_diag["corrected_rounding_policy"],
            "init_protocol_change_requires_step8": init_diag[
                "protocol_change_requires_step8"
            ],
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
