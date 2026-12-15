"""Deterministic energy accounting from certified action traces (no new solves)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

from .paths import B3, ROOT, UNLOCKS

CITY = {
    "casa": "Casablanca",
    "agadir": "Agadir",
    "marrakech": "Marrakech",
    "rabat": "Rabat",
    "fes": "Fès",
    "tangier": "Tangier",
    "oujda": "Oujda",
}


class EnergyAccountError(ValueError):
    """Raised when a required certified energy record cannot be admitted."""


def od_label(od_id: str) -> str:
    parts = str(od_id).split("_")
    if len(parts) != 2:
        return str(od_id).replace("_", " → ")
    a, b = parts
    return f"{CITY.get(a, a.title())} → {CITY.get(b, b.title())}"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _req_float(a: dict[str, Any], key: str, *, action_i: int, typ: str) -> float:
    if key not in a or a[key] is None or (isinstance(a[key], float) and pd.isna(a[key])):
        raise EnergyAccountError(f"action[{action_i}] {typ}: missing required field {key}")
    return float(a[key])


def load_actions(trace_rel: str) -> tuple[list[dict[str, Any]], Path, str]:
    p = ROOT / trace_rel if not Path(trace_rel).is_absolute() else Path(trace_rel)
    if not p.is_file():
        raise EnergyAccountError(f"missing certified trace: {trace_rel}")
    raw = json.loads(p.read_text(encoding="utf-8"))
    acts = raw.get("action_trace_json") or raw.get("actions") or []
    if isinstance(acts, str):
        acts = json.loads(acts)
    if not acts:
        raise EnergyAccountError(f"empty action trace: {trace_rel}")
    return acts, p, _sha256(p)


def driving_arc_sequence(acts: list[dict[str, Any]]) -> tuple[str, ...]:
    seq: list[str] = []
    for i, a in enumerate(acts):
        typ = str(a.get("action_type") or "").upper()
        if typ != "DRIVE":
            continue
        arc = a.get("arc_id")
        if arc is None or str(arc) == "":
            raise EnergyAccountError(f"action[{i}] DRIVE: missing arc_id")
        seq.append(str(arc))
    if not seq:
        raise EnergyAccountError("no DRIVE actions in trace")
    return tuple(seq)


def account_trace(
    acts: list[dict[str, Any]],
    *,
    usable_kwh: float,
    declared_soc_frac: float | None = None,
    balance_tol_kwh: float = 1e-3,
) -> dict[str, float | Any]:
    """Signed mission energy components from action-level fields.

    Net accounted = traction − regen + aux + refrigeration.
    Battery balance uses recorded initial SOC and arrival SOC × usable.
    """
    if not acts:
        raise EnergyAccountError("empty actions")
    if usable_kwh <= 0:
        raise EnergyAccountError("usable_kwh must be positive")

    tract = regen = aux = refrig = charge = 0.0
    drive_aux = stat_aux = drive_ref = stat_ref = 0.0
    drive_t = charge_t = wait_t = 0.0
    dist = 0.0
    for i, a in enumerate(acts):
        typ = str(a.get("action_type") or "").upper()
        if typ not in {"DRIVE", "CHARGE", "WAIT", "REST", "BREAK", "IDLE", ""}:
            # Unknown types still require energy fields if present; treat as stationary.
            typ = typ or "WAIT"
        if typ == "DRIVE":
            tract += _req_float(a, "E_traction_kwh", action_i=i, typ=typ)
            regen += _req_float(a, "E_regen_credit_kwh", action_i=i, typ=typ)
            aux_v = _req_float(a, "E_aux_kwh", action_i=i, typ=typ)
            ref_v = _req_float(a, "E_refrig_kwh", action_i=i, typ=typ)
            drive_aux += aux_v
            drive_ref += ref_v
            aux += aux_v
            refrig += ref_v
            dt_min = _req_float(a, "dt_s", action_i=i, typ=typ) / 60.0
            drive_t += dt_min
            dist = max(dist, _req_float(a, "cum_distance_m", action_i=i, typ=typ) / 1000.0)
        elif typ == "CHARGE":
            # Prefer charge_kwh; fall back only if explicitly present under alternate key.
            if "charge_kwh" in a and a["charge_kwh"] is not None:
                charge += float(a["charge_kwh"])
            elif "E_charged_kwh" in a and a["E_charged_kwh"] is not None:
                charge += float(a["E_charged_kwh"])
            else:
                raise EnergyAccountError(f"action[{i}] CHARGE: missing charge_kwh")
            aux_v = _req_float(a, "E_aux_kwh", action_i=i, typ=typ)
            ref_v = _req_float(a, "E_refrig_kwh", action_i=i, typ=typ)
            aux += aux_v
            refrig += ref_v
            stat_aux += aux_v
            stat_ref += ref_v
            charge_t += _req_float(a, "dt_s", action_i=i, typ=typ) / 60.0
            # Charging actions must not invent traction/regen zeros silently if present as null
            for k in ("E_traction_kwh", "E_regen_credit_kwh"):
                if k in a and a[k] is not None and abs(float(a[k])) > 1e-12:
                    raise EnergyAccountError(f"action[{i}] CHARGE: unexpected nonzero {k}")
        else:
            aux_v = _req_float(a, "E_aux_kwh", action_i=i, typ=typ or "WAIT")
            ref_v = _req_float(a, "E_refrig_kwh", action_i=i, typ=typ or "WAIT")
            aux += aux_v
            refrig += ref_v
            stat_aux += aux_v
            stat_ref += ref_v
            wait_t += _req_float(a, "dt_s", action_i=i, typ=typ or "WAIT") / 60.0

    if dist <= 0:
        raise EnergyAccountError("executed distance is zero")

    soc0 = _req_float(acts[0], "soc_before", action_i=0, typ=str(acts[0].get("action_type")))
    soc_arr = _req_float(acts[-1], "soc_after", action_i=len(acts) - 1, typ=str(acts[-1].get("action_type")))
    if declared_soc_frac is not None and abs(soc0 - float(declared_soc_frac)) > 1e-4:
        raise EnergyAccountError(
            f"recorded initial SOC {soc0} disagrees with declared {declared_soc_frac}"
        )

    net = tract - regen + aux + refrig
    e0 = usable_kwh * soc0
    e_arr = usable_kwh * soc_arr
    residual = (e0 + charge - net) - e_arr
    if abs(residual) > balance_tol_kwh:
        raise EnergyAccountError(f"energy balance residual {residual:.6f} kWh exceeds tolerance")

    arcs = driving_arc_sequence(acts)
    return {
        "traction_kwh": tract,
        "regen_credit_kwh": regen,
        "aux_total_kwh": aux,
        "refrig_total_kwh": refrig,
        "aux_drive_kwh": drive_aux,
        "aux_stationary_kwh": stat_aux,
        "refrig_drive_kwh": drive_ref,
        "refrig_stationary_kwh": stat_ref,
        "net_accounted_kwh": net,
        "charged_kwh": charge,
        "distance_km": dist,
        "intensity_kwh_per_km": net / dist,
        "drive_min": drive_t,
        "charge_min": charge_t,
        "wait_min": wait_t,
        "soc_initial": soc0,
        "soc_arrival": soc_arr,
        "E0_kwh": e0,
        "E_arrival_kwh": e_arr,
        "balance_residual_kwh": residual,
        "drive_arc_sequence": arcs,
        "n_drive_arcs": len(arcs),
    }


def unlock_row(pair_id: str) -> pd.Series:
    u = pd.read_csv(UNLOCKS)
    hit = u[u["pair_id"].astype(str) == str(pair_id)]
    if len(hit) != 1:
        raise EnergyAccountError(f"Expected 1 unlock row for {pair_id}, got {len(hit)}")
    return hit.iloc[0]


def _require_witness_flags(row: pd.Series, *, context: str) -> None:
    for col in (
        "verified_feasible_witness",
        "continuous_replay_ok",
        "discrete_replay_ok_current",
        "trace_exists",
    ):
        if col in row.index:
            val = row[col]
            ok = val is True or str(val).strip().lower() in {"true", "1"}
            if not ok:
                raise EnergyAccountError(f"{context}: required flag {col} is not true")


def account_unlock(pair_id: str, usable_kwh: float) -> dict[str, Any]:
    row = unlock_row(pair_id)
    # Prefer B3 certification identity for hash + witness flags when available.
    b3 = pd.read_csv(B3)
    key = (
        (b3["vehicle_key"].astype(str) == str(row["vehicle_key"]))
        & (b3["od_id"].astype(str) == str(row["od_id"]))
        & (b3["soc_frac"].astype(float).round(4) == round(float(row["soc_frac"]), 4))
        & (b3["infra_tag"].astype(str) == str(row["succ_infra"]))
    )
    bhit = b3[key]
    if len(bhit) != 1:
        raise EnergyAccountError(f"{pair_id}: expected 1 B3 row, got {len(bhit)}")
    brow = bhit.iloc[0]
    _require_witness_flags(brow, context=pair_id)
    acts, path, digest = load_actions(str(brow["trace_path"]))
    expected = str(brow["trace_sha256"])
    if digest != expected:
        raise EnergyAccountError(f"{pair_id}: trace sha256 mismatch")
    out = account_trace(acts, usable_kwh=usable_kwh, declared_soc_frac=float(row["soc_frac"]))
    out.update(
        {
            "pair_id": pair_id,
            "vehicle_key": str(row["vehicle_key"]),
            "od_id": str(row["od_id"]),
            "soc_frac": float(row["soc_frac"]),
            "infra_tag": str(row["succ_infra"]),
            "payload_kg": float(row["payload_kg"]),
            "trace_path": str(path.relative_to(ROOT)).replace("\\", "/"),
            "trace_sha256": digest,
            "usable_kwh": usable_kwh,
        }
    )
    return out


def b3_intensity_table(
    *,
    soc_frac: float = 0.8,
    infra_tag: str = "I3",
    payload_kg: float = 5300.0,
    balance_tol_kwh: float = 1e-3,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (admitted rows, exclusion log) for jointly filterable B3 cells."""
    b3 = pd.read_csv(B3)
    sub = b3[
        (b3["soc_frac"].astype(float).round(2) == round(soc_frac, 2))
        & (b3["infra_tag"].astype(str) == infra_tag)
        & (b3["payload_kg"].astype(float).round(1) == round(payload_kg, 1))
    ].copy()
    rows: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []
    for _, r in sub.iterrows():
        usable = 600.0 if "eactros" in str(r.vehicle_key) else 475.0
        ctx = f"{r.vehicle_key}|{r.od_id}|{r.infra_tag}|{r.soc_frac}"
        try:
            _require_witness_flags(r, context=ctx)
            if not (r.get("trace_exists") is True or str(r.get("trace_exists")).lower() == "true"):
                raise EnergyAccountError("trace_exists is false")
            acts, path, digest = load_actions(str(r.trace_path))
            if digest != str(r.trace_sha256):
                raise EnergyAccountError("trace sha256 mismatch vs B3")
            acc = account_trace(
                acts,
                usable_kwh=usable,
                declared_soc_frac=float(r.soc_frac),
                balance_tol_kwh=balance_tol_kwh,
            )
        except EnergyAccountError as exc:
            exclusions.append(
                {
                    "vehicle_key": r.vehicle_key,
                    "od_id": r.od_id,
                    "infra_tag": r.infra_tag,
                    "soc_frac": float(r.soc_frac),
                    "reason": str(exc),
                }
            )
            continue
        rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "infra_tag": r.infra_tag,
                "soc_frac": float(r.soc_frac),
                "payload_kg": float(r.payload_kg),
                "usable_kwh": usable,
                "trace_path": str(path.relative_to(ROOT)).replace("\\", "/"),
                "trace_sha256": digest,
                "od_label": od_label(str(r.od_id)),
                **{k: v for k, v in acc.items() if k != "drive_arc_sequence"},
                "drive_arc_sequence": "|".join(acc["drive_arc_sequence"]),
            }
        )
    return pd.DataFrame(rows), pd.DataFrame(exclusions)


def geometry_matched_ods(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Split jointly present ODs into identical vs different ordered drive-arc sequences."""
    matched: list[str] = []
    different: list[str] = []
    for od, g in df.groupby("od_id"):
        if g["vehicle_key"].nunique() < 2:
            continue
        seqs = set(g["drive_arc_sequence"].astype(str))
        if len(seqs) == 1:
            matched.append(str(od))
        else:
            different.append(str(od))
    return matched, different
