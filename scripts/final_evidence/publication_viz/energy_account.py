"""Deterministic energy accounting from certified action traces (no new solves)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

from .paths import B3, ROOT, UNLOCKS


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_actions(trace_rel: str) -> tuple[list[dict[str, Any]], Path, str]:
    p = ROOT / trace_rel if not Path(trace_rel).is_absolute() else Path(trace_rel)
    if not p.exists():
        raise FileNotFoundError(trace_rel)
    raw = json.loads(p.read_text(encoding="utf-8"))
    acts = raw.get("action_trace_json") or raw.get("actions") or []
    if isinstance(acts, str):
        acts = json.loads(acts)
    return acts, p, _sha256(p)


def account_trace(
    acts: list[dict[str, Any]],
    *,
    usable_kwh: float,
    soc_frac: float,
) -> dict[str, float]:
    """Signed mission energy components from action-level fields.

    Net accounted = traction − regen + aux + refrigeration.
    Battery balance uses E0 + charged − net ≈ E_arrival (SOC × usable).
    """
    tract = regen = aux = refrig = charge = 0.0
    drive_aux = stat_aux = drive_ref = stat_ref = 0.0
    drive_t = charge_t = wait_t = 0.0
    dist = 0.0
    for a in acts:
        typ = str(a.get("action_type") or "").upper()
        tract += float(a.get("E_traction_kwh") or 0.0)
        regen += float(a.get("E_regen_credit_kwh") or 0.0)
        aux_v = float(a.get("E_aux_kwh") or 0.0)
        ref_v = float(a.get("E_refrig_kwh") or 0.0)
        aux += aux_v
        refrig += ref_v
        dt_min = float(a.get("dt_s") or 0.0) / 60.0
        if typ == "DRIVE":
            drive_aux += aux_v
            drive_ref += ref_v
            drive_t += dt_min
            dist = max(dist, float(a.get("cum_distance_m") or 0.0) / 1000.0)
        elif typ == "CHARGE":
            charge += float(a.get("charge_kwh") or 0.0)
            charge_t += dt_min
            stat_aux += aux_v
            stat_ref += ref_v
        else:
            wait_t += dt_min
            stat_aux += aux_v
            stat_ref += ref_v
    net = tract - regen + aux + refrig
    soc_arr = float(acts[-1]["soc_after"]) if acts else float("nan")
    e0 = usable_kwh * float(soc_frac)
    e_arr = usable_kwh * soc_arr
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
        "intensity_kwh_per_km": (net / dist) if dist > 0 else float("nan"),
        "drive_min": drive_t,
        "charge_min": charge_t,
        "wait_min": wait_t,
        "soc_arrival": soc_arr,
        "E0_kwh": e0,
        "E_arrival_kwh": e_arr,
        "balance_residual_kwh": (e0 + charge - net) - e_arr,
    }


def unlock_row(pair_id: str) -> pd.Series:
    u = pd.read_csv(UNLOCKS)
    hit = u[u["pair_id"].astype(str) == str(pair_id)]
    if len(hit) != 1:
        raise RuntimeError(f"Expected 1 unlock row for {pair_id}, got {len(hit)}")
    return hit.iloc[0]


def account_unlock(pair_id: str, usable_kwh: float) -> dict[str, Any]:
    row = unlock_row(pair_id)
    acts, path, digest = load_actions(str(row["b3_trace_path"]))
    out = account_trace(acts, usable_kwh=usable_kwh, soc_frac=float(row["soc_frac"]))
    out.update(
        {
            "pair_id": pair_id,
            "vehicle_key": str(row["vehicle_key"]),
            "od_id": str(row["od_id"]),
            "soc_frac": float(row["soc_frac"]),
            "infra_tag": str(row["succ_infra"]),
            "payload_kg": float(row["payload_kg"]),
            "trace_path": str(path).replace("\\", "/"),
            "trace_sha256": digest,
        }
    )
    return out


def b3_intensity_table(
    *,
    soc_frac: float = 0.8,
    infra_tag: str = "I3",
    payload_kg: float = 5300.0,
) -> pd.DataFrame:
    """Paired intensity for jointly served OD×vehicle cells with complete traces."""
    b3 = pd.read_csv(B3)
    sub = b3[
        (b3["soc_frac"].astype(float).round(2) == round(soc_frac, 2))
        & (b3["infra_tag"].astype(str) == infra_tag)
        & (b3["payload_kg"].astype(float).round(1) == round(payload_kg, 1))
        & (b3["trace_exists"] == True)  # noqa: E712
    ].copy()
    rows = []
    for _, r in sub.iterrows():
        # SOC denominator = production usable pack energy (installed for these configs).
        usable = 600.0 if "eactros" in str(r.vehicle_key) else 475.0
        try:
            acts, path, digest = load_actions(str(r.trace_path))
        except FileNotFoundError:
            continue
        acc = account_trace(acts, usable_kwh=usable, soc_frac=float(r.soc_frac))
        if not (acc["distance_km"] > 0 and pd.notna(acc["intensity_kwh_per_km"])):
            continue
        rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "infra_tag": r.infra_tag,
                "soc_frac": float(r.soc_frac),
                "payload_kg": float(r.payload_kg),
                "usable_kwh": usable,
                "trace_sha256": digest,
                **acc,
            }
        )
    return pd.DataFrame(rows)
