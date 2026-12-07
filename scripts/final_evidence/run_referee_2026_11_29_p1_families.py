#!/usr/bin/env python3
"""P1.1–P1.3 bounded families under corrected typed prepare (2026-11-29).

Persists traces to referee_2026_11_29/traces/. Never uses weather_id=warm.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.refrigeration import respiration_heat_w  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
TAB = ROOT / "results/final_evidence/tables/results"
TRACES = OUT / "traces"

# UC Davis midpoint ripening rate at ~10°C (illustrative sensitivity)
RESP_RATE = 7.5  # mL CO2/(kg·h)
PAYLOAD_T = 5.3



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
        "preparation_fingerprint_sha256": row.get("preparation_fingerprint_sha256"),
        "min_soc": row.get("min_soc"),
        "E_truck_min_kwh": row.get("E_truck_min_kwh"),
        "soc_min": row.get("soc_min"),
        "weather_id": row.get("weather_id"),
        "respiration_w": row.get("respiration_w"),
    }
    raw = json.dumps(blob, allow_nan=False, sort_keys=True).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()[:16]
    path = TRACES / f"{stem}_{h}.json"
    path.write_bytes(raw + b"\n")
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _eval(pack, installed, *, stem: str, max_seconds: float = 300.0) -> dict:
    row = evaluate_prepared(
        pack,
        installed=set(installed),
        max_seconds=max_seconds,
        max_expansions=1_000_000,
        include_energy_only=False,
    )
    # Persist traces before dropping bulky fields from CSV
    link = _save_trace(row, stem)
    row["trace_path"] = link
    for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
        row.pop(k, None)
    return row


def run_p11_reserve() -> pd.DataFrame:
    """8 cells: 4 keys × reserve 0.10/0.15."""
    cases = [
        ("eactros_600", "casa_agadir", 0.5, {"y_benguerir_ca"}),
        ("eactros_600", "casa_marrakech", 0.5, {"y_benguerir_ca"}),
        ("volvo_475", "casa_agadir", 0.8, {"y_benguerir_ca"}),
        ("volvo_475", "marrakech_agadir", 0.8, set()),
    ]
    rows = []
    path = OUT / "p11_reserve_sensitivity.csv"
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {(r["vehicle_key"], r["od_id"], float(r["soc_min"])) for _, r in old.iterrows()}
    for vk, od, soc, invest in cases:
        for rsv in (0.10, 0.15):
            key = (vk, od, rsv)
            if key in done:
                continue
            print(f"[P1.1] {vk} {od} soc={soc} reserve={rsv}", flush=True)
            pack = prepare_mission(
                vehicle_key=vk,
                od_id=od,
                payload=5300.0,
                soc=soc,
                weather_id="cool",
                refrigeration_on=True,
                soc_min=rsv,
            )
            row = _eval(pack, invest, stem=f"p11_{vk}_{od}_r{int(rsv*100)}")
            row["family"] = "p11_reserve_sensitivity"
            row["reserve_tag"] = f"reserve_{int(rsv*100)}"
            if row.get("min_soc") is not None:
                from morocco_etruck.optimization.numerical_semantics import (
                    reserve_margins,
                )

                row.update(
                    reserve_margins(
                        min_soc=float(row["min_soc"]),
                        reserve_frac=float(rsv),
                        usable_kwh=float(row["usable_kwh"]),
                    )
                )
            print(
                f"  -> {row.get('status')} cert={row.get('certification_status')} "
                f"served={row.get('operationally_served')} E_min={row.get('E_truck_min_kwh')} "
                f"min_soc={row.get('min_soc')}",
                flush=True,
            )
            rows.append(row)
            done.add(key)
            pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    df = pd.DataFrame(rows)
    _guarded_to_csv(df, TAB / "R-T34_reserve_sensitivity.csv", index=False, lineterminator="\n")
    return df


def run_p12_hot_thermal() -> pd.DataFrame:
    """9 cells: 3 missions × hot off / tx-on / tx+respiration."""
    resp_w = respiration_heat_w(rate_ml_co2_per_kg_h=RESP_RATE, payload_t=PAYLOAD_T)
    cases = [
        ("eactros_600", "casa_agadir", 0.5, {"y_benguerir_ca"}),
        ("eactros_600", "casa_marrakech", 0.5, {"y_benguerir_ca"}),
        ("volvo_475", "casa_agadir", 0.8, {"y_benguerir_ca"}),
    ]
    treatments = [
        ("hot_off", False, 0.0),
        ("hot_tx_on", True, 0.0),
        ("hot_tx_resp", True, resp_w),
    ]
    rows = []
    path = OUT / "p12_hot_thermal_family.csv"
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {(r["vehicle_key"], r["od_id"], r["thermal_tag"]) for _, r in old.iterrows()}
    for vk, od, soc, invest in cases:
        for tag, on, rw in treatments:
            key = (vk, od, tag)
            if key in done:
                continue
            print(f"[P1.2] {vk} {od} {tag} resp_w={rw:.1f}", flush=True)
            pack = prepare_mission(
                vehicle_key=vk,
                od_id=od,
                payload=5300.0,
                soc=soc,
                weather_id="hot",
                refrigeration_on=on,
                respiration_w=rw if on else 0.0,
            )
            # Record effective thermal accounting
            mid = pack["meta"]["mission_id"]
            ctx = pack["context"]["prepared"][mid].ctx
            t_amb = float(ctx.weather.T_corridor_mean_c)
            row = _eval(pack, invest, stem=f"p12_{vk}_{od}_{tag}")
            row["family"] = "p12_hot_thermal"
            row["thermal_tag"] = tag
            row["T_corridor_mean_c"] = t_amb
            row["Q_respiration_w"] = float(rw if on else 0.0)
            row["resp_rate_ml_kg_h"] = RESP_RATE if (on and rw > 0) else 0.0
            print(
                f"  -> {row.get('status')} cert={row.get('certification_status')} "
                f"served={row.get('operationally_served')} reason={row.get('physical_failure_reason')}",
                flush=True,
            )
            rows.append(row)
            done.add(key)
            pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    df = pd.DataFrame(rows)
    _guarded_to_csv(df, TAB / "R-T35_hot_thermal_family.csv", index=False, lineterminator="\n")
    # Withdrawal note for old warm rows already exists; update R-T17 pointer
    return df


def run_p13_charge_derate() -> pd.DataFrame:
    """≤6 cells: nominal vs 0.85 derate on 3 high-SOC charge profiles."""
    cases = [
        ("eactros_600", "casa_agadir", 0.5, {"y_benguerir_ca"}),
        ("eactros_600", "casa_agadir", 0.8, {"y_benguerir_ca"}),
        ("volvo_475", "casa_agadir", 0.8, {"y_benguerir_ca"}),
    ]
    rows = []
    path = OUT / "p13_charge_envelope_derate.csv"
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {
            (r["vehicle_key"], r["od_id"], float(r["soc_frac"]), float(r.get("charge_power_derate") or 1.0))
            for _, r in old.iterrows()
        }
    for vk, od, soc, invest in cases:
        for der in (1.0, 0.85):
            key = (vk, od, soc, der)
            if key in done:
                continue
            print(f"[P1.3] {vk} {od} soc={soc} derate={der}", flush=True)
            pack = prepare_mission(
                vehicle_key=vk,
                od_id=od,
                payload=5300.0,
                soc=soc,
                weather_id="cool",
                refrigeration_on=True,
                charge_power_derate=None if der >= 1.0 - 1e-15 else der,
            )
            row = _eval(
                pack,
                invest,
                stem=f"p13_{vk}_{od}_s{int(soc*100)}_d{int(der*100)}",
            )
            row["family"] = "p13_charge_envelope_derate"
            row["envelope_tag"] = "nominal" if der >= 1.0 - 1e-15 else "conservative_085"
            print(
                f"  -> {row.get('status')} cert={row.get('certification_status')} "
                f"served={row.get('operationally_served')} charge_min={row.get('charge_min_phys')}",
                flush=True,
            )
            rows.append(row)
            done.add(key)
            pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    df = pd.DataFrame(rows)
    _guarded_to_csv(df, TAB / "R-T36_charge_envelope_derate.csv", index=False, lineterminator="\n")
    return df


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    # Corrected respiration derivation note
    resp = respiration_heat_w(rate_ml_co2_per_kg_h=RESP_RATE, payload_t=PAYLOAD_T)
    (OUT / "P1_2_respiration_derivation.json").write_text(
        json.dumps(
            {
                "source": "https://postharvest.ucdavis.edu/ar/produce-facts-sheets/tomato",
                "access_date": "2026-11-29",
                "formula": "Q_W = r * 122 * m_t * 4184 / 86400",
                "rate_ml_co2_per_kg_h_midpoint": RESP_RATE,
                "payload_t": PAYLOAD_T,
                "Q_respiration_W": resp,
                "range_5p3t_W": [219, 250],
                "note": "Previous 61.2 kcal factor was wrong; 15 ml/kg/h assumption withdrawn",
            },
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    d11 = run_p11_reserve()
    d12 = run_p12_hot_thermal()
    d13 = run_p13_charge_derate()
    print(
        "DONE",
        {"p11": len(d11), "p12": len(d12), "p13": len(d13), "resp_W": round(resp, 2)},
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
