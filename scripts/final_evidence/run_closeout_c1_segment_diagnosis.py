#!/usr/bin/env python3
"""Phase C1 — chainage-aligned first-failure segment diagnosis (closeout).

Verifies Step-5 first-failure arcs, reconstructs parent-slice / per-arc DEM
segments for stored/MA30/MA90, joins continuous-replay micro power where
available, and writes the mandated segment table plus grade summaries.
Does not treat diagnostic anchor 64f3faedd8750af7 as the first failing arc.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c1"
DIAG = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step5"
    / "AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json"
)
STEP6_REPLAY = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step6"
    / "STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv"
)
M2 = ROOT / "results/final_evidence/experiments/referee_2026_11_29/m2_dem_processed.csv"

DEM_DIRS = {
    "stored": ROOT / "data/processed/multiroute/elevation",
    "glo30_ma30": ROOT / "data/processed/multiroute/elevation_glo30_ma30",
    "glo30_ma90": ROOT / "data/processed/multiroute/elevation_glo30_ma90",
}

# Prompt-locked first failures (do not substitute 64f3…)
SB_CHILD = "4cdd8ccfa29a6839"
SB_PARENT = "f3860037def5a311"
NB_ARC = "de460fd517a844be"
ANCHOR_NOT_FIRST = "64f3faedd8750af7"

GRADE_THRESHOLDS_PCT = (3.0, 5.0, 8.0, 12.0)


def _sha256_file(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_profile(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve_profile(
    arc_id: str, parent_arc_id: str | None, terrain: str
) -> tuple[Path | None, str, float]:
    """Return (path, note, macro_s0_m). Child missing → parent slice at 0.0 (documented)."""
    dem = DEM_DIRS[terrain]
    child = dem / f"arc_{arc_id}.json"
    if child.exists():
        return child, "dem_per_arc", 0.0
    if parent_arc_id:
        parent = dem / f"arc_{parent_arc_id}.json"
        if parent.exists():
            return parent, "dem_parent_slice", 0.0
    return None, "dem_unavailable", 0.0


def _segment_rows_from_profile(
    *,
    arc_id: str,
    parent_arc_id: str,
    travel_direction: str,
    profile_id: str,
    profile_path: Path,
    profile_note: str,
    macro_s0_m: float,
    length_m_expected: float | None,
    peak_motor_kw: float,
    continuous_motor_kw: float,
    eta_prop: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw = _load_profile(profile_path)
    assert raw is not None
    dist = np.asarray(raw["distances_m"], dtype=float)
    elev = np.asarray(raw["elevations_m"], dtype=float)
    coords = raw.get("coords_lonlat") or []
    source_hash = _sha256_file(profile_path)
    # Window child onto parent if parent slice and expected length known
    s0 = float(macro_s0_m)
    s1 = s0 + float(length_m_expected) if length_m_expected else float(dist[-1])
    if profile_note == "dem_parent_slice" and length_m_expected:
        mask = (dist >= s0 - 1e-6) & (dist <= s1 + 1e-6)
        if mask.sum() < 2:
            # Fall back to full parent with note
            mask = np.ones(len(dist), dtype=bool)
            slice_note = "parent_full_fallback"
        else:
            slice_note = "parent_windowed"
        dist_w = dist[mask]
        elev_w = elev[mask]
        # Rebase chainage to child start
        chain0 = float(dist_w[0])
        dist_local = dist_w - chain0
        coords_w = [coords[i] for i in np.where(mask)[0]] if coords else []
    else:
        slice_note = profile_note
        dist_local = dist - float(dist[0])
        elev_w = elev
        coords_w = coords
        chain0 = float(dist[0])

    rows: list[dict[str, Any]] = []
    segs_len = np.diff(dist_local)
    dz = np.diff(elev_w)
    for i in range(len(segs_len)):
        dlen = float(segs_len[i])
        if dlen <= 0:
            continue
        grade_frac = float(dz[i]) / dlen
        c0 = coords_w[i] if i < len(coords_w) else [None, None]
        c1 = coords_w[i + 1] if (i + 1) < len(coords_w) else [None, None]
        lon0, lat0 = (c0[0], c0[1]) if isinstance(c0, (list, tuple)) and len(c0) >= 2 else (None, None)
        lon1, lat1 = (c1[0], c1[1]) if isinstance(c1, (list, tuple)) and len(c1) >= 2 else (None, None)
        rows.append(
            {
                "arc_id": arc_id,
                "parent_arc_id": parent_arc_id or "",
                "travel_direction": travel_direction,
                "segment_index": i,
                "chainage_start_m": float(dist_local[i]),
                "chainage_end_m": float(dist_local[i + 1]),
                "lat_start": lat0,
                "lon_start": lon0,
                "lat_end": lat1,
                "lon_end": lon1,
                "elevation_start_m": float(elev_w[i]),
                "elevation_end_m": float(elev_w[i + 1]),
                "distance_m": dlen,
                "grade_fraction": grade_frac,
                "grade_percent": 100.0 * grade_frac,
                "profile_id": profile_id,
                "profile_source_hash": source_hash,
                "profile_note": slice_note,
                "parent_chainage_offset_m": chain0,
                "speed_mps": None,
                "required_wheel_power_kw": None,
                "required_motor_power_kw": None,
                "available_power_kw": peak_motor_kw,
                "available_continuous_power_kw": continuous_motor_kw,
                "traction_kwh": None,
                "regen_kwh": None,
                "aux_kwh": None,
                "refrig_kwh": None,
                "violation_type": None,
                "eta_prop": eta_prop,
                "crs": "EPSG:4326",
            }
        )

    # Seam / spacing diagnostics
    near_zero = int(np.sum(segs_len < 0.05))
    dup_coords = 0
    if coords_w:
        for j in range(1, len(coords_w)):
            if coords_w[j] == coords_w[j - 1]:
                dup_coords += 1
    summary = {
        "arc_id": arc_id,
        "profile_id": profile_id,
        "profile_path": str(profile_path).replace("\\", "/"),
        "profile_source_hash": source_hash,
        "profile_note": slice_note,
        "n_points": int(len(dist_local)),
        "n_segments": len(rows),
        "length_m_profile": float(dist_local[-1]) if len(dist_local) else 0.0,
        "length_m_expected": length_m_expected,
        "step_m_mean": float(np.mean(segs_len)) if len(segs_len) else None,
        "step_m_median": float(np.median(segs_len)) if len(segs_len) else None,
        "ascent_m": float(np.sum(np.maximum(dz, 0.0))) if len(dz) else 0.0,
        "descent_m": float(np.sum(np.maximum(-dz, 0.0))) if len(dz) else 0.0,
        "net_change_m": float(elev_w[-1] - elev_w[0]) if len(elev_w) else 0.0,
        "max_abs_grade_pct": float(np.max(np.abs(100.0 * dz / np.maximum(segs_len, 1e-9)))) if len(dz) else None,
        "peak_grade_duration_m": None,
        "n_near_zero_distance": near_zero,
        "n_duplicated_coords": dup_coords,
        "max_elev_jump_m": float(np.max(np.abs(dz))) if len(dz) else None,
    }
    if rows:
        # Length of contiguous run at peak |grade|
        gabs = np.array([abs(r["grade_percent"]) for r in rows])
        peak = float(np.max(gabs))
        summary["peak_grade_duration_m"] = float(
            sum(r["distance_m"] for r in rows if abs(r["grade_percent"]) >= peak - 1e-9)
        )
        for thr in GRADE_THRESHOLDS_PCT:
            summary[f"length_above_{thr:g}pct_m"] = float(
                sum(r["distance_m"] for r in rows if abs(r["grade_percent"]) >= thr)
            )
    return rows, summary


def _parse_installed(cell: Any) -> list[str]:
    if cell is None or (isinstance(cell, float) and math.isnan(cell)):
        return []
    s = str(cell).strip()
    if not s:
        return []
    if "," in s:
        return [x.strip() for x in s.split(",") if x.strip()]
    return [s]


def _load_actions(trace_path: Path) -> list[dict[str, Any]]:
    d = json.loads(trace_path.read_text(encoding="utf-8"))
    actions = d.get("solver_action_trace_json") or d.get("actions") or []
    if isinstance(actions, str):
        actions = json.loads(actions)
    return list(actions) if isinstance(actions, list) else []


def _attach_micro_power(
    seg_rows: list[dict[str, Any]],
    micros: list[dict[str, Any]],
    *,
    arc_id: str,
    peak_kw: float,
    eta_prop: float,
) -> None:
    """Map micro power onto nearest chainage segments (best-effort)."""
    arc_micros = [m for m in micros if str(m.get("arc_id")) == arc_id]
    if not arc_micros or not seg_rows:
        return
    # Build cumulative chainage for micros within the arc
    cum = 0.0
    for m in arc_micros:
        mid = cum + 0.5 * float(m.get("length_m") or 0.0)
        cum += float(m.get("length_m") or 0.0)
        p_w = m.get("P_wheel_kw")
        # Find segment containing mid chainage
        for r in seg_rows:
            if r["chainage_start_m"] - 1e-6 <= mid <= r["chainage_end_m"] + 1e-6:
                if p_w is not None:
                    pw = float(p_w)
                    r["required_wheel_power_kw"] = pw
                    # Motor/shaft check uses wheel-side rating in this model
                    r["required_motor_power_kw"] = pw
                    r["speed_mps"] = m.get("speed_mps")
                    r["traction_kwh"] = m.get("E_traction_kwh")
                    r["regen_kwh"] = m.get("E_regen_credit_kwh")
                    r["aux_kwh"] = m.get("E_aux_kwh")
                    r["refrig_kwh"] = m.get("E_refrig_kwh")
                    if m.get("violation"):
                        r["violation_type"] = m.get("violation")
                    elif pw > peak_kw + 1e-6:
                        r["violation_type"] = "peak_motor_power_exceeded_segment"
                break


def _verify_first_failures(diag: dict[str, Any]) -> dict[str, Any]:
    found = {}
    for row in diag.get("rows") or []:
        fv = row.get("first_violation") or {}
        aid = str(fv.get("arc_id") or "")
        found.setdefault(row.get("od_id"), []).append(
            {
                "terrain": row.get("terrain_profile_version"),
                "arc_id": aid,
                "u": fv.get("u"),
                "v": fv.get("v"),
                "length_m": fv.get("length_m"),
                "violation": fv.get("violation"),
                "replay_ok": row.get("replay_ok"),
            }
        )
    ok_sb = all(
        any(x["arc_id"] == SB_CHILD for x in found.get("casa_agadir", []))
        for _ in [0]
    )
    ok_nb = all(
        any(x["arc_id"] == NB_ARC for x in found.get("agadir_casa", []))
        for _ in [0]
    )
    return {
        "southbound_first_failure_arc": SB_CHILD,
        "southbound_parent_arc": SB_PARENT,
        "northbound_first_failure_arc": NB_ARC,
        "anchor_not_first_failure": ANCHOR_NOT_FIRST,
        "verified_against_diagnosis": bool(ok_sb and ok_nb),
        "by_od": found,
        "note": (
            "64f3faedd8750af7 is a diagnostic grade-spike anchor earlier on the route; "
            "it is not the first failing arc under MA30/MA90 fixed-itinerary replay."
        ),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    diag = json.loads(DIAG.read_text(encoding="utf-8"))
    verify = _verify_first_failures(diag)
    (OUT / "C1_ARC_ID_VERIFICATION.json").write_text(
        json.dumps(verify, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # Vehicle ratings from eActros pack (diagnosis uses eActros)
    peak_kw = 600.0
    cont_kw = 400.0
    eta_prop = 0.92

    targets = [
        {
            "arc_id": SB_CHILD,
            "parent_arc_id": SB_PARENT,
            "travel_direction": "southbound",
            "od_id": "casa_agadir",
            "role": "first_failure",
            "length_m": 175568.55980666113,
        },
        {
            "arc_id": NB_ARC,
            "parent_arc_id": "",
            "travel_direction": "northbound",
            "od_id": "agadir_casa",
            "role": "first_failure",
            "length_m": 220791.24423545774,
        },
        {
            "arc_id": ANCHOR_NOT_FIRST,
            "parent_arc_id": "",
            "travel_direction": "southbound_anchor",
            "od_id": "casa_agadir",
            "role": "diagnostic_anchor_not_first_failure",
            "length_m": 48608.286431418994,
        },
    ]

    all_seg: list[dict[str, Any]] = []
    grade_summaries: list[dict[str, Any]] = []
    recon_notes: list[dict[str, Any]] = []

    for t in targets:
        for terrain, dem_dir in DEM_DIRS.items():
            path, note, s0 = _resolve_profile(t["arc_id"], t["parent_arc_id"] or None, terrain)
            recon_notes.append(
                {
                    "arc_id": t["arc_id"],
                    "parent_arc_id": t["parent_arc_id"],
                    "terrain": terrain,
                    "resolved_path": str(path).replace("\\", "/") if path else None,
                    "note": note,
                    "macro_s0_m": s0,
                    "child_profile_exists": (dem_dir / f"arc_{t['arc_id']}.json").exists(),
                    "parent_profile_exists": (
                        (dem_dir / f"arc_{t['parent_arc_id']}.json").exists()
                        if t["parent_arc_id"]
                        else None
                    ),
                }
            )
            if path is None:
                continue
            rows, summary = _segment_rows_from_profile(
                arc_id=t["arc_id"],
                parent_arc_id=t["parent_arc_id"],
                travel_direction=t["travel_direction"],
                profile_id=f"{t['arc_id']}|{terrain}|{note}",
                profile_path=path,
                profile_note=note,
                macro_s0_m=s0,
                length_m_expected=float(t["length_m"]),
                peak_motor_kw=peak_kw,
                continuous_motor_kw=cont_kw,
                eta_prop=eta_prop,
            )
            for r in rows:
                r["od_id"] = t["od_id"]
                r["role"] = t["role"]
                r["terrain_profile_version"] = terrain
            all_seg.extend(rows)
            summary.update(
                {
                    "od_id": t["od_id"],
                    "role": t["role"],
                    "travel_direction": t["travel_direction"],
                    "terrain_profile_version": terrain,
                }
            )
            grade_summaries.append(summary)

    # Continuous replay micros for first-failure arcs under MA30/MA90
    from protocol_prepare import prepare_mission  # noqa: E402
    from morocco_etruck.optimization.multiroute_adapter import (  # noqa: E402
        clone_physics_instance_for_subset,
    )
    from morocco_etruck.optimization.multiroute_replay import (  # noqa: E402
        continuous_replay_multiroute,
    )
    from witness_certify_declared_infra import effective_permitted_stations  # noqa: E402

    def _prep_from_row(base: pd.Series, terrain: str) -> dict[str, Any]:
        return prepare_mission(
            vehicle_key=str(base["vehicle_key"]),
            od_id=str(base["od_id"]),
            payload=float(base["payload_kg"]),
            soc=float(base["soc_frac"]),
            q=int(base["q"]),
            time_step_min=int(base["time_step_min"]),
            apply_taper=bool(base["apply_taper"]),
            speed_patch=bool(base["speed_patch"]),
            refrigeration_on=bool(base["refrigeration_on"]),
            weather_id=str(base["weather_id"]),
            soc_min=float(base["soc_min"]) if not pd.isna(base["soc_min"]) else None,
            terrain_profile_version=str(terrain),
            weather_points_mode=str(base["weather_points_mode"]),
        )

    m2 = pd.read_csv(M2)
    m2["soc_frac"] = m2["soc_frac"].astype(float)
    replay_records: list[dict[str, Any]] = []

    for od_id, soc, fail_arc in (
        ("casa_agadir", 0.5, SB_CHILD),
        ("agadir_casa", 0.8, NB_ARC),
    ):
        stored = m2[
            (m2["vehicle_key"] == "eactros_600")
            & (m2["od_id"] == od_id)
            & (m2["soc_frac"] == soc)
            & (m2["terrain_profile_version"] == "stored")
            & (m2["status"] == "OPTIMAL")
        ]
        if stored.empty:
            continue
        base = stored.iloc[0]
        actions = _load_actions(Path(str(base["trace_path"])))
        installed = set(_parse_installed(base.get("installed")))
        for terrain in ("glo30_ma30", "glo30_ma90", "stored"):
            pack = _prep_from_row(base, terrain)
            mid = pack["meta"]["mission_id"]
            ctx = pack["context"]["prepared"][mid].ctx
            tmpl = pack["context"]["prepared"][mid].template
            permitted = effective_permitted_stations(pack, installed)
            inst = clone_physics_instance_for_subset(
                tmpl, active_stations=set(permitted), name=f"c1_{od_id}_{terrain}"
            )
            crep, extras = continuous_replay_multiroute(
                ctx, inst, actions, emit_trace=True
            )
            micros = list(extras.micro_trace or [])
            first = None
            for i, a in enumerate(extras.action_trace or []):
                if a.get("violation") is not None:
                    first = {"i": i, **a}
                    break
            rec = {
                "od_id": od_id,
                "soc_frac": soc,
                "terrain_profile_version": terrain,
                "replay_ok": bool(crep.ok),
                "replay_reason": crep.reason,
                "first_violation_arc": (first or {}).get("arc_id"),
                "first_violation": first.get("violation") if first else None,
                "n_micro": len(micros),
                "declared_installed": sorted(installed),
                "effective_permitted_stations": sorted(permitted),
            }
            replay_records.append(rec)
            seg_subset = [
                r
                for r in all_seg
                if r["arc_id"] == fail_arc and r["terrain_profile_version"] == terrain
            ]
            _attach_micro_power(
                seg_subset, micros, arc_id=fail_arc, peak_kw=peak_kw, eta_prop=eta_prop
            )

    control_rows: list[dict[str, Any]] = []
    cm = m2[
        (m2["vehicle_key"] == "eactros_600")
        & (m2["od_id"] == "casa_marrakech")
        & (m2["soc_frac"] == 0.5)
        & (m2["terrain_profile_version"] == "stored")
        & (m2["status"] == "OPTIMAL")
    ]
    if not cm.empty:
        base = cm.iloc[0]
        actions = _load_actions(Path(str(base["trace_path"])))
        installed = set(_parse_installed(base.get("installed")))
        for terrain in ("glo30_ma30", "glo30_ma90"):
            pack = _prep_from_row(base, terrain)
            mid = pack["meta"]["mission_id"]
            ctx = pack["context"]["prepared"][mid].ctx
            tmpl = pack["context"]["prepared"][mid].template
            permitted = effective_permitted_stations(pack, installed)
            inst = clone_physics_instance_for_subset(
                tmpl, active_stations=set(permitted), name=f"c1_ctrl_{terrain}"
            )
            crep, extras = continuous_replay_multiroute(
                ctx, inst, actions, emit_trace=True
            )
            micros = list(extras.micro_trace or [])
            if micros:
                first_arc = str(micros[0].get("arc_id"))
                taken = 0.0
                for m in micros:
                    if str(m.get("arc_id")) != first_arc:
                        break
                    pw = float(m.get("P_wheel_kw") or 0.0)
                    control_rows.append(
                        {
                            "role": "control_success",
                            "od_id": "casa_marrakech",
                            "arc_id": first_arc,
                            "parent_arc_id": "",
                            "travel_direction": "control",
                            "terrain_profile_version": terrain,
                            "segment_index": len(control_rows),
                            "chainage_start_m": taken,
                            "chainage_end_m": taken + float(m.get("length_m") or 0.0),
                            "distance_m": float(m.get("length_m") or 0.0),
                            "speed_mps": m.get("speed_mps"),
                            "required_wheel_power_kw": pw,
                            "required_motor_power_kw": pw,
                            "available_power_kw": peak_kw,
                            "violation_type": m.get("violation"),
                            "replay_ok_full_od": bool(crep.ok),
                            "traction_kwh": m.get("E_traction_kwh"),
                            "regen_kwh": m.get("E_regen_credit_kwh"),
                            "aux_kwh": m.get("E_aux_kwh"),
                            "refrig_kwh": m.get("E_refrig_kwh"),
                        }
                    )
                    taken += float(m.get("length_m") or 0.0)
                    if taken >= 5000.0:
                        break

    seg_df = pd.DataFrame(all_seg)
    seg_path = OUT / "C1_FIRST_FAILURE_SEGMENTS.csv"
    seg_df.to_csv(seg_path, index=False, lineterminator="\n")

    if control_rows:
        pd.DataFrame(control_rows).to_csv(
            OUT / "C1_CONTROL_SUCCESS_SEGMENTS.csv", index=False, lineterminator="\n"
        )

    summary = {
        "protocol": "closeout_c1_chainage_segment_diagnosis",
        "arc_verification": verify,
        "n_segment_rows": int(len(seg_df)),
        "grade_summaries": grade_summaries,
        "reconstruction_notes": recon_notes,
        "fixed_itinerary_replays": replay_records,
        "control": {
            "od_id": "casa_marrakech",
            "n_control_micro_segments": len(control_rows),
            "path": "C1_CONTROL_SUCCESS_SEGMENTS.csv" if control_rows else None,
        },
        "power_semantics": {
            "wheel_vs_motor": (
                "Manufacturer peak/continuous ratings are treated as motor/wheel-side "
                "capability; battery discharge = P_wheel/eta_prop and is not the "
                "feasibility check quantity."
            ),
            "peak_motor_kw_eactros": peak_kw,
            "continuous_motor_kw_eactros": cont_kw,
            "eta_prop": eta_prop,
        },
        "assumptions": [
            "Child arc 4cdd8ccfa29a6839 has no per-child DEM JSON; segments come from parent f386… windowed by expected length when possible.",
            "Independent segment grades from frozen DEM profiles; micro power attached from continuous_replay when chainage aligns.",
            "Null power fields remain null when replay terminates before the segment or no micro match exists.",
        ],
    }
    (OUT / "C1_GRADE_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"C1 wrote {seg_path} n={len(seg_df)} "
        f"verified={verify['verified_against_diagnosis']} control_micros={len(control_rows)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
