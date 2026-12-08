#!/usr/bin/env python3
"""Phase D1 — conservative_floor_q init vs legacy historical references.

Predeclares 18 Volvo 50% keys (3 ODs × I0–I3 + V_settat_larache +
V_benguerir_larache). Documents legacy 238 kWh outcomes from STEP8 where
available; runs fresh conservative_floor_q (236 kWh) solves for all keys.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from historical_runner_policy import CLASS_AUTHORITATIVE_FINGERPRINT, declare_runner  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
from witness_certify_declared_infra import certify_witness, load_actions  # noqa: E402

declare_runner(__file__, classification=CLASS_AUTHORITATIVE_FINGERPRINT)

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d1"
TRACES = OUT / "traces"
STEP8_MATCHED = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8"
    / "STEP8_VOLVO_SETTAT_BENGUERIR_MATCHED.csv"
)
STEP8_AFFECTED = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step4"
    / "STEP8_INIT_ROUNDING_AFFECTED_KEYS.csv"
)

ODS = ("casa_marrakech", "casa_agadir", "marrakech_agadir")
INFRA_TAGS = (
    "I0",
    "I1",
    "I2",
    "I3",
    "V_settat_larache",
    "V_benguerir_larache",
)
I_MAP = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
    "V_benguerir_larache": {"y_benguerir_ca", "y_larache_rt"},
    "V_settat_larache": {"y_settat_ca", "y_larache_rt"},
}

COMPARE_FIELDS = (
    "E_truck_init_kwh",
    "status",
    "solver_status",
    "certification_status",
    "operationally_served",
    "charge_min_phys",
    "wait_min_phys",
    "min_soc",
    "objective",
    "optimality_proven",
    "feasible_incumbent_verified",
)


def _predeclared_keys() -> list[dict[str, Any]]:
    keys = []
    for od in ODS:
        for infra in INFRA_TAGS:
            keys.append(
                {
                    "case_id": f"volvo_475|s50|{od}|{infra}",
                    "vehicle_key": "volvo_475",
                    "od_id": od,
                    "soc_frac": 0.5,
                    "payload_kg": 5300.0,
                    "infra_tag": infra,
                    "installed": ",".join(sorted(I_MAP[infra])),
                }
            )
    assert len(keys) == 18, len(keys)
    assert len(keys) <= 24
    return keys


def _save_trace(row: dict[str, Any], stem: str) -> str:
    TRACES.mkdir(parents=True, exist_ok=True)
    tp = TRACES / f"{stem}.json"
    slim = {k: v for k, v in row.items() if "trace" not in k.lower() or k.endswith("_path")}
    # Keep action traces for certification
    for k in ("action_trace_json", "solver_action_trace_json"):
        if k in row:
            slim[k] = row[k]
    tp.write_text(json.dumps(slim, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
    return str(tp.relative_to(ROOT)).replace("\\", "/")


def _legacy_reference_rows() -> pd.DataFrame:
    """Pull historical legacy_round (238 kWh) rows from STEP8 matched panel."""
    if not STEP8_MATCHED.exists():
        return pd.DataFrame()
    df = pd.read_csv(STEP8_MATCHED)
    sub = df[
        (df["vehicle_key"] == "volvo_475")
        & (df["soc_frac"].astype(float) == 0.5)
        & (df["od_id"].isin(ODS))
    ].copy()
    # Map infra_config_id / infra_tag onto our tags
    rows = []
    for r in sub.itertuples():
        tag = str(getattr(r, "infra_config_id", "") or getattr(r, "infra_tag", "") or "")
        if tag not in I_MAP and str(getattr(r, "infra_tag", "")) in I_MAP:
            tag = str(r.infra_tag)
        if tag not in I_MAP:
            continue
        rows.append(
            {
                "case_id": f"volvo_475|s50|{r.od_id}|{tag}",
                "od_id": r.od_id,
                "infra_tag": tag,
                "init_energy_policy": "legacy_round",
                "source": "STEP8_VOLVO_SETTAT_BENGUERIR_MATCHED",
                "E_truck_init_kwh": getattr(r, "E_truck_init_kwh", 238),
                "status": getattr(r, "status", None),
                "solver_status": getattr(r, "solver_status", None),
                "certification_status": getattr(r, "certification_status", None),
                "operationally_served": getattr(r, "operationally_served", None),
                "charge_min_phys": getattr(r, "charge_min_phys", None),
                "wait_min_phys": getattr(r, "wait_min_phys", None),
                "min_soc": getattr(r, "min_soc", None),
                "objective": getattr(r, "objective", None),
                "optimality_proven": getattr(r, "optimality_proven", None),
                "feasible_incumbent_verified": getattr(r, "feasible_incumbent_verified", None),
                "trace_path": getattr(r, "trace_path", None),
                "note": "historical_legacy_238_not_mixed_with_floor_236",
            }
        )
    return pd.DataFrame(rows)


def _solve_conservative(key: dict[str, Any]) -> dict[str, Any]:
    installed = set(I_MAP[key["infra_tag"]])
    pack = prepare_mission(
        vehicle_key=key["vehicle_key"],
        od_id=key["od_id"],
        payload=float(key["payload_kg"]),
        soc=float(key["soc_frac"]),
        q=2,
        time_step_min=2,
        apply_taper=True,
        speed_patch=True,
        refrigeration_on=True,
        weather_id="cool",
        soc_min=0.1,
        init_energy_policy="conservative_floor_q",
    )
    assert int(pack["meta"]["E_truck_init_kwh"]) == 236, pack["meta"]["E_truck_init_kwh"]
    row = evaluate_prepared(
        pack,
        installed=installed,
        max_seconds=300.0,
        max_expansions=1_000_000,
        include_energy_only=False,
    )
    escalated = False
    status = str(row.get("status") or row.get("solver_status") or "")
    if status in {"LIMIT_REACHED", "UNKNOWN"} or (
        status == "INFEASIBLE"
        and row.get("certification_status")
        not in {"restricted_discrete_infeasible", "verified_feasible"}
    ):
        row = evaluate_prepared(
            pack,
            installed=installed,
            max_seconds=600.0,
            max_expansions=5_000_000,
            include_energy_only=False,
        )
        escalated = True
    row["escalated"] = escalated
    row["case_id"] = key["case_id"]
    row["infra_tag"] = key["infra_tag"]
    row["init_energy_policy"] = "conservative_floor_q"
    row["family"] = "d1_conservative_floor_q"
    stem = (
        f"d1_{key['od_id']}_{key['infra_tag']}_cons236".replace(".", "p")
    )
    row["trace_path"] = _save_trace(row, stem)
    # Station authorization via declared infra (not trace / install IDs)
    try:
        from witness_certify_declared_infra import (  # noqa: WPS433
            charged_at_nodes,
            effective_permitted_stations,
            station_authorization_ok,
        )

        acts = load_actions(ROOT / row["trace_path"])
        # Prefer I0–I3 helper path; V_* uses the same declared installed set.
        if key["infra_tag"] in {"I0", "I1", "I2", "I3"}:
            cert = certify_witness(
                pack=pack,
                infra_tag=key["infra_tag"],
                actions=acts,
                case_id=key["case_id"],
                panel_row=row,
            )
        else:
            permitted = effective_permitted_stations(pack, installed)
            charged = charged_at_nodes(acts)
            cert = {
                "station_authorization_ok": station_authorization_ok(charged, permitted),
                "permitted_stations": sorted(permitted),
                "charged_stations": sorted(charged),
                "verified_feasible_witness": bool(
                    row.get("operationally_served")
                    and station_authorization_ok(charged, permitted)
                ),
            }
        row["station_authorization_ok"] = cert.get("station_authorization_ok")
        row["verified_feasible_witness"] = cert.get("verified_feasible_witness")
        row["witness_cert_json"] = json.dumps(cert, default=str)
    except Exception as exc:  # noqa: BLE001
        row["station_authorization_ok"] = None
        row["witness_cert_json"] = json.dumps({"error": str(exc)})
    for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
        row.pop(k, None)
    return row


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TRACES.mkdir(parents=True, exist_ok=True)
    keys = _predeclared_keys()
    (OUT / "D1_PREDECLARED_KEYS.json").write_text(
        json.dumps(
            {
                "n_keys": len(keys),
                "budget_max": 24,
                "ods": list(ODS),
                "infra_tags": list(INFRA_TAGS),
                "keys": keys,
                "note": (
                    "Prioritize Settat+Larache casa_marrakech unlock and Benguerir "
                    "counterpart; I0–I3 for all three affected Volvo 50% ODs."
                ),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    if STEP8_AFFECTED.exists():
        aff = pd.read_csv(STEP8_AFFECTED)
        aff.to_csv(OUT / "D1_AFFECTED_KEYS_SOURCE.csv", index=False, lineterminator="\n")

    legacy = _legacy_reference_rows()
    legacy.to_csv(OUT / "D1_LEGACY_REFERENCE.csv", index=False, lineterminator="\n")

    cons_path = OUT / "D1_CONSERVATIVE_SOLVES.csv"
    prev = pd.read_csv(cons_path) if cons_path.exists() else pd.DataFrame()
    done = (
        set(prev["case_id"].astype(str))
        if not prev.empty and "case_id" in prev.columns
        else set()
    )
    rows = prev.to_dict(orient="records") if not prev.empty else []

    for key in keys:
        cid = key["case_id"]
        if cid in done:
            print(f"D1 resume-skip {cid}", flush=True)
            continue
        print(f"D1 conservative solve {cid}", flush=True)
        row = _solve_conservative(key)
        print(
            f"  -> E_init={row.get('E_truck_init_kwh')} status={row.get('status')} "
            f"served={row.get('operationally_served')} cert={row.get('certification_status')} "
            f"esc={row.get('escalated')}",
            flush=True,
        )
        rows = [x for x in rows if str(x.get("case_id")) != cid]
        rows.append(row)
        done.add(cid)
        pd.DataFrame(rows).to_csv(cons_path, index=False, lineterminator="\n")

    cons = pd.DataFrame(rows)
    # Paired comparison table (legacy historical vs conservative fresh)
    cmp_rows = []
    leg_by = (
        {str(r.case_id): r for r in legacy.itertuples()}
        if not legacy.empty
        else {}
    )
    for r in cons.itertuples():
        cid = str(r.case_id)
        leg = leg_by.get(cid)
        entry = {
            "case_id": cid,
            "od_id": r.od_id,
            "infra_tag": r.infra_tag,
            "legacy_E_init": getattr(leg, "E_truck_init_kwh", None) if leg else None,
            "conservative_E_init": r.E_truck_init_kwh,
            "legacy_status": getattr(leg, "status", None) if leg else None,
            "conservative_status": getattr(r, "status", None),
            "legacy_served": getattr(leg, "operationally_served", None) if leg else None,
            "conservative_served": getattr(r, "operationally_served", None),
            "legacy_charge_min": getattr(leg, "charge_min_phys", None) if leg else None,
            "conservative_charge_min": getattr(r, "charge_min_phys", None),
            "legacy_wait_min": getattr(leg, "wait_min_phys", None) if leg else None,
            "conservative_wait_min": getattr(r, "wait_min_phys", None),
            "legacy_min_soc": getattr(leg, "min_soc", None) if leg else None,
            "conservative_min_soc": getattr(r, "min_soc", None),
            "legacy_cert": getattr(leg, "certification_status", None) if leg else None,
            "conservative_cert": getattr(r, "certification_status", None),
            "legacy_source": getattr(leg, "source", None) if leg else "absent_no_fabricated",
            "policies_not_mixed": True,
        }
        cmp_rows.append(entry)
    cmp = pd.DataFrame(cmp_rows)
    cmp.to_csv(OUT / "D1_LEGACY_VS_CONSERVATIVE.csv", index=False, lineterminator="\n")

    summary = {
        "n_predeclared": len(keys),
        "n_conservative_solved": int(len(cons)),
        "n_legacy_references": int(len(legacy)),
        "conservative_E_init_unique": sorted(
            {int(x) for x in cons["E_truck_init_kwh"].dropna().astype(int).unique()}
        )
        if len(cons)
        else [],
        "n_conservative_served": int(
            cons["operationally_served"].fillna(False).astype(bool).sum()
        )
        if len(cons) and "operationally_served" in cons.columns
        else 0,
        "compare_fields": list(COMPARE_FIELDS),
        "production_default_remains": "legacy_round",
        "artifacts": {
            "predeclared": "D1_PREDECLARED_KEYS.json",
            "legacy": "D1_LEGACY_REFERENCE.csv",
            "conservative": "D1_CONSERVATIVE_SOLVES.csv",
            "comparison": "D1_LEGACY_VS_CONSERVATIVE.csv",
        },
    }
    (OUT / "D1_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
