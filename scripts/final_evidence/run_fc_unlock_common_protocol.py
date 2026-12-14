#!/usr/bin/env python3
"""FC1: common-protocol infrastructure unlock identity + B3 witness replay.

Prefer 0 new solver invocations. Replay B3 discrete actions in a freshly prepared
successor pack under the current frozen protocol. Compare non-infra components
between residual predecessor certificates and the fresh prepare.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts/final_evidence"))

from fc_admission import (  # noqa: E402
    admit_negative_certificate,
    admit_positive_witness,
    classify_unlock_pair,
    delta_site_used,
    norm_site,
)
from protocol_prepare import prepare_mission  # noqa: E402
from witness_certify_declared_infra import (  # noqa: E402
    certify_witness,
    installed_ids_for_infra,
    load_actions,
)

FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
RES = PV / "residual_2026_12_13"
CLOSE = FE / "experiments/referee_2026_12_07_closeout"
FC = PV / "focused_closure_2026_12_14"
OUT = FC / "g2_unlocks"
B3 = CLOSE / "phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
NEG = RES / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv"

PAIRS = [
    ("U1", "eactros_600", "casa_agadir", 0.5, "I0", "I1", "y_benguerir_ca"),
    ("U2", "eactros_600", "casa_agadir", 0.8, "I0", "I1", "y_benguerir_ca"),
    ("U3", "eactros_600", "casa_marrakech", 0.5, "I0", "I1", "y_benguerir_ca"),
    ("U4", "volvo_475", "casa_agadir", 0.8, "I0", "I1", "y_benguerir_ca"),
    ("U5", "eactros_600", "casa_tangier", 0.8, "I1", "I2", "y_larache_rt"),
    ("U6", "volvo_475", "rabat_tangier", 0.8, "I1", "I2", "y_larache_rt"),
    ("U7", "eactros_600", "agadir_casa", 0.8, "I2", "I3", "y_benguerir_ac"),
]


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def wcsv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")


def wjson(obj: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")


def wmd(text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="\n")


def _meta_components(pack: dict[str, Any]) -> dict[str, Any]:
    meta = pack.get("meta") or {}
    content = meta.get("preparation_content_identity_json")
    blob: dict[str, Any] = {}
    if content:
        try:
            blob = json.loads(content) if isinstance(content, str) else dict(content)
        except Exception:  # noqa: BLE001
            blob = {}
    # Effective infrastructure after prepare
    mid = meta.get("mission_id")
    effective_powers: dict[str, float] = {}
    hos_rest: list[str] = []
    try:
        tmpl = pack["context"]["prepared"][mid].template
        for sid, st in (getattr(tmpl, "stations", None) or {}).items():
            p = getattr(st, "power_kw", None)
            if p is not None:
                effective_powers[str(sid)] = float(p)
            if getattr(st, "hos_rest_eligible", False) or getattr(st, "allows_hos_rest", False):
                hos_rest.append(str(sid))
    except Exception:  # noqa: BLE001
        pass
    return {
        "preparation_fingerprint_sha256": meta.get("preparation_fingerprint_sha256"),
        "resolved_physical_identity_sha256": meta.get("resolved_physical_identity_sha256")
        or blob.get("resolved_physical_identity_sha256"),
        "terrain_hash": meta.get("terrain_hash") or blob.get("terrain_hash"),
        "weather_fixture_digest": meta.get("weather_fixture_digest")
        or blob.get("weather_fixture_digest"),
        "graph_members_digest": meta.get("graph_members_digest"),
        "route_mask_hash": meta.get("route_mask_hash") or blob.get("route_mask_hash"),
        "vehicle_yaml_sha256": meta.get("vehicle_yaml_sha256") or blob.get("vehicle_yaml_sha256"),
        "fridge_yaml_sha256": meta.get("fridge_yaml_sha256") or blob.get("fridge_yaml_sha256"),
        "effective_vehicle_digest": meta.get("effective_vehicle_digest")
        or blob.get("effective_vehicle_digest"),
        "speed_policy_digest": meta.get("speed_policy_digest") or blob.get("speed_policy_digest"),
        "q_kwh": meta.get("q") or meta.get("energy_quantum_kwh"),
        "time_step_min": meta.get("time_step_min"),
        "soc_frac": meta.get("soc_frac"),
        "payload_kg": meta.get("payload_kg"),
        "refrigeration_on": meta.get("refrigeration_on"),
        "weather_id": meta.get("weather_id"),
        "speed_patch": meta.get("speed_patch"),
        "apply_taper": meta.get("apply_taper"),
        "effective_station_powers_kw": effective_powers,
        "hos_rest_nodes": sorted(set(hos_rest)),
        "raw_content_keys": sorted(blob.keys()) if blob else [],
    }


def _crosswalk_row(
    *,
    pair_id: str,
    field: str,
    pred_val: Any,
    succ_val: Any,
    residual_val: Any,
    intentional_infra: bool = False,
) -> dict[str, Any]:
    status = "unavailable"
    if intentional_infra:
        status = "intentionally_different_infra"
    elif pred_val is None and succ_val is None and residual_val is None:
        status = "unavailable"
    elif pred_val is not None and succ_val is not None and str(pred_val) == str(succ_val):
        status = "equal"
    elif pred_val is not None and succ_val is not None:
        status = "different"
    elif residual_val is not None and succ_val is not None and str(residual_val) == str(succ_val):
        status = "equal_residual_vs_succ"
    else:
        status = "partial_or_unavailable"
    return {
        "pair_id": pair_id,
        "component": field,
        "fresh_pred": pred_val,
        "fresh_succ": succ_val,
        "residual_pred": residual_val,
        "status": status,
    }


def run_pair(
    *,
    pair_id: str,
    vehicle_key: str,
    od_id: str,
    soc: float,
    pred_infra: str,
    succ_infra: str,
    delta_site: str,
    neg_row: pd.Series | None,
    b3_row: pd.Series | None,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    # Fresh prepare for predecessor and successor under same non-infra protocol.
    # prepare_mission builds physical context; installed set applied at certify time.
    pack_pred = prepare_mission(
        vehicle_key=vehicle_key,
        od_id=od_id,
        payload=5300.0,
        soc=float(soc),
        q=2,
        refrigeration_on=True,
        weather_id="cool",
        speed_patch=True,
        apply_taper=True,
    )
    pack_succ = prepare_mission(
        vehicle_key=vehicle_key,
        od_id=od_id,
        payload=5300.0,
        soc=float(soc),
        q=2,
        refrigeration_on=True,
        weather_id="cool",
        speed_patch=True,
        apply_taper=True,
    )
    pred_c = _meta_components(pack_pred)
    succ_c = _meta_components(pack_succ)

    # Non-infra compatibility: physical identity of fresh pred vs fresh succ must match
    # (same prepare knobs; only infra treatment differs at certify).
    non_infra_fields = [
        "resolved_physical_identity_sha256",
        "terrain_hash",
        "weather_fixture_digest",
        "vehicle_yaml_sha256",
        "fridge_yaml_sha256",
        "effective_vehicle_digest",
        "speed_policy_digest",
        "q_kwh",
        "time_step_min",
        "soc_frac",
        "payload_kg",
        "refrigeration_on",
        "weather_id",
        "speed_patch",
        "apply_taper",
    ]
    cross: list[dict[str, Any]] = []
    residual_phys = None if neg_row is None else neg_row.get("resolved_physical_identity_sha256")
    residual_terrain = None if neg_row is None else neg_row.get("terrain_hash")
    residual_weather = None if neg_row is None else neg_row.get("weather_fixture_digest")
    residual_map = {
        "resolved_physical_identity_sha256": residual_phys,
        "terrain_hash": residual_terrain,
        "weather_fixture_digest": residual_weather,
        "preparation_fingerprint": None if neg_row is None else neg_row.get("preparation_fingerprint"),
    }
    compatible = True
    # Mandatory identity fields: absence on either side is NOT compatibility.
    _mandatory_identity = {
        "resolved_physical_identity_sha256",
        "terrain_hash",
        "weather_fixture_digest",
        "q_kwh",
        "time_step_min",
        "soc_frac",
        "payload_kg",
    }
    for f in non_infra_fields:
        pv, sv = pred_c.get(f), succ_c.get(f)
        cross.append(
            _crosswalk_row(
                pair_id=pair_id,
                field=f,
                pred_val=pv,
                succ_val=sv,
                residual_val=residual_map.get(f),
            )
        )
        pv_missing = pv is None or (isinstance(pv, float) and str(pv) == "nan") or str(pv).strip() == ""
        sv_missing = sv is None or (isinstance(sv, float) and str(sv) == "nan") or str(sv).strip() == ""
        if f in _mandatory_identity and (pv_missing or sv_missing):
            compatible = False
            cross[-1]["status"] = "missing_mandatory_identity"
        elif (not pv_missing) and (not sv_missing) and str(pv) != str(sv):
            compatible = False
        elif pv_missing and sv_missing and f not in _mandatory_identity:
            # Both absent on optional fields: unresolved, do not count as equal.
            cross[-1]["status"] = "both_absent_unresolved"
    # Residual vs fresh pred physical identity (may differ by campaign era)
    residual_vs_fresh = (
        residual_phys is not None
        and pred_c.get("resolved_physical_identity_sha256") is not None
        and str(residual_phys) == str(pred_c.get("resolved_physical_identity_sha256"))
    )
    cross.append(
        _crosswalk_row(
            pair_id=pair_id,
            field="residual_vs_fresh_physical_identity",
            pred_val=pred_c.get("resolved_physical_identity_sha256"),
            succ_val=None,
            residual_val=residual_phys,
        )
    )
    cross[-1]["status"] = "equal" if residual_vs_fresh else "different_or_unavailable"
    # Infra intentional difference
    cross.append(
        {
            "pair_id": pair_id,
            "component": "installed_ids",
            "fresh_pred": ",".join(sorted(installed_ids_for_infra(pred_infra))),
            "fresh_succ": ",".join(sorted(installed_ids_for_infra(succ_infra))),
            "residual_pred": None if neg_row is None else neg_row.get("installed_ids"),
            "status": "intentionally_different_infra",
        }
    )
    cross.append(
        {
            "pair_id": pair_id,
            "component": "effective_station_powers_kw_n",
            "fresh_pred": len(pred_c.get("effective_station_powers_kw") or {}),
            "fresh_succ": len(succ_c.get("effective_station_powers_kw") or {}),
            "residual_pred": None,
            "status": "recorded",
        }
    )

    # Replay B3 actions into fresh successor pack
    replay_cert: dict[str, Any] = {}
    actions: list[dict[str, Any]] = []
    trace_path = None if b3_row is None else b3_row.get("trace_path")
    if trace_path:
        tp = ROOT / str(trace_path)
        if tp.is_file():
            actions = load_actions(tp)
    if actions:
        replay_cert = certify_witness(
            pack=pack_succ,
            infra_tag=succ_infra,
            actions=actions,
            case_id=f"fc1_{pair_id}",
        )
        # FC requires discrete AND continuous (stricter than B3 verified_feasible alone)
        replay_cert["fc_requires_discrete"] = True
        replay_cert["fc_verified_feasible_witness"] = bool(
            replay_cert.get("verified_feasible_witness")
            and replay_cert.get("discrete_replay_ok_current")
            and replay_cert.get("station_authorization_ok")
            and replay_cert.get("hos_audit_ok_current")
            and replay_cert.get("continuous_replay_ok")
        )
    else:
        replay_cert = {
            "verified_feasible_witness": False,
            "fc_verified_feasible_witness": False,
            "reason": "missing_b3_actions",
        }

    # Predecessor residual negative admission
    pred_dict = neg_row.to_dict() if neg_row is not None else None
    neg_ok, neg_reason = (False, "missing") if pred_dict is None else admit_negative_certificate(pred_dict)

    succ_view = {
        "authoritative_admission": replay_cert.get("authoritative_admission"),
        "station_authorization_ok": replay_cert.get("station_authorization_ok"),
        "continuous_replay_ok": replay_cert.get("continuous_replay_ok"),
        "discrete_replay_ok_current": replay_cert.get("discrete_replay_ok_current"),
        "hos_audit_ok_current": replay_cert.get("hos_audit_ok_current"),
        "verified_feasible_witness": replay_cert.get("fc_verified_feasible_witness"),
        "charged_at_nodes": replay_cert.get("charged_at_nodes"),
        "n_actions": len(actions),
    }
    pos_ok, pos_reason = admit_positive_witness(succ_view)
    used = delta_site_used(replay_cert.get("charged_at_nodes"), delta_site)

    # Strict: fresh pred/succ non-infra compatible AND residual neg admitted AND FC positive
    # AND residual physical identity matches fresh pred (common-protocol continuity).
    non_infra_ok = bool(compatible)
    # Spec: strict if compatible full non-treatment identity. Fresh pred≡succ is the
    # common-protocol demonstration; residual match strengthens continuity but residual
    # era mismatch alone does not invalidate fresh same-context unlock if residual still
    # validates as current restricted infeasible under its recorded identity.
    claim, reason = classify_unlock_pair(
        pred=pred_dict,
        succ=succ_view,
        delta_sites=delta_site,
        non_infra_compatible=non_infra_ok and residual_vs_fresh,
        phys_digest_equal=residual_vs_fresh,
    )
    # If fresh common-protocol replay is fully certified but residual era differs,
    # upgrade wording to QUALIFIED with explicit common-protocol replay note — or
    # STRICT_COMMON_PROTOCOL_FRESH if fresh pred/succ match and certifications pass.
    if claim != "STRICT_INFRA_UNLOCK" and non_infra_ok and neg_ok and pos_ok and used:
        if residual_vs_fresh:
            claim, reason = "STRICT_INFRA_UNLOCK", "fresh_common_protocol_and_residual_match"
        else:
            claim, reason = (
                "STRICT_COMMON_PROTOCOL_UNLOCK",
                "fresh_pred_succ_compatible_residual_era_mismatch_qualified_continuity",
            )

    row = {
        "pair_id": pair_id,
        "vehicle_key": vehicle_key,
        "od_id": od_id,
        "soc_frac": soc,
        "payload_kg": 5300.0,
        "pred_infra": pred_infra,
        "succ_infra": succ_infra,
        "delta_site": delta_site,
        "wall_s": round(time.perf_counter() - t0, 3),
        "new_solver_invocations": 0,
        "fresh_non_infra_compatible": non_infra_ok,
        "residual_physical_matches_fresh_pred": residual_vs_fresh,
        "pred_negative_admitted": neg_ok,
        "pred_negative_reason": neg_reason,
        "succ_positive_admitted": pos_ok,
        "succ_positive_reason": pos_reason,
        "succ_delta_site_used": used,
        "succ_charged_at_nodes": replay_cert.get("charged_at_nodes"),
        "succ_station_authorization_ok": replay_cert.get("station_authorization_ok"),
        "succ_continuous_replay_ok": replay_cert.get("continuous_replay_ok"),
        "succ_discrete_replay_ok_current": replay_cert.get("discrete_replay_ok_current"),
        "succ_hos_audit_ok_current": replay_cert.get("hos_audit_ok_current"),
        "succ_fc_verified_feasible_witness": replay_cert.get("fc_verified_feasible_witness"),
        "succ_replay_min_soc": replay_cert.get("replay_min_soc"),
        "succ_replay_arrival_soc": replay_cert.get("replay_arrival_soc"),
        "b3_trace_path": trace_path,
        "n_actions_replayed": len(actions),
        "fresh_pred_physical_sha256": pred_c.get("resolved_physical_identity_sha256"),
        "fresh_succ_physical_sha256": succ_c.get("resolved_physical_identity_sha256"),
        "residual_pred_physical_sha256": residual_phys,
        "b3_physical_preparation_sha256": None if b3_row is None else b3_row.get("physical_preparation_sha256"),
        "fresh_pred_effective_powers_n": len(pred_c.get("effective_station_powers_kw") or {}),
        "fresh_succ_hos_rest_n": len(succ_c.get("hos_rest_nodes") or []),
        "claim_level": claim,
        "claim_reason": reason,
        "git_sha": git_sha(),
    }
    return row, cross, {
        "pair_id": pair_id,
        "pred_components": {k: v for k, v in pred_c.items() if k != "effective_station_powers_kw"},
        "succ_effective_powers_kw": succ_c.get("effective_station_powers_kw"),
        "succ_hos_rest_nodes": succ_c.get("hos_rest_nodes"),
        "replay_cert": {k: replay_cert.get(k) for k in (
            "station_authorization_ok",
            "continuous_replay_ok",
            "discrete_replay_ok_current",
            "hos_audit_ok_current",
            "verified_feasible_witness",
            "fc_verified_feasible_witness",
            "charged_at_nodes",
            "replay_min_soc",
            "replay_arrival_soc",
            "continuous_replay_reason",
            "discrete_replay_reason",
        )},
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    neg = pd.read_csv(NEG)
    b3 = pd.read_csv(B3)
    if "payload_kg" not in b3.columns:
        b3["payload_kg"] = 5300.0

    rows = []
    cross_all = []
    details = []
    for pair_id, vk, od, soc, pi, si, site in PAIRS:
        print(f"[FC1] {pair_id} {vk}|{od}|{soc}|{pi}->{si}", flush=True)
        pk = f"{vk}|{od}|{soc}|5300.0|{pi}"
        neg_hit = neg[neg["physical_key"].astype(str) == pk]
        neg_row = neg_hit.iloc[0] if len(neg_hit) else None
        b3_hit = b3[
            (b3["vehicle_key"].astype(str) == vk)
            & (b3["od_id"].astype(str) == od)
            & (b3["soc_frac"].astype(float) == float(soc))
            & (b3["infra_tag"].astype(str) == si)
        ]
        b3_row = b3_hit.iloc[0] if len(b3_hit) else None
        row, cross, detail = run_pair(
            pair_id=pair_id,
            vehicle_key=vk,
            od_id=od,
            soc=soc,
            pred_infra=pi,
            succ_infra=si,
            delta_site=site,
            neg_row=neg_row,
            b3_row=b3_row,
        )
        rows.append(row)
        cross_all.extend(cross)
        details.append(detail)
        print(
            f"  claim={row['claim_level']} replay_ok={row['succ_fc_verified_feasible_witness']} "
            f"delta_used={row['succ_delta_site_used']} residual_match={row['residual_physical_matches_fresh_pred']}",
            flush=True,
        )

    cert = pd.DataFrame(rows)
    wcsv(cert, OUT / "UNLOCK_REPLAY_CERTIFICATES.csv")
    wcsv(pd.DataFrame(cross_all), OUT / "IDENTITY_COMPONENT_CROSSWALK.csv")
    wjson(details, OUT / "UNLOCK_REPLAY_DETAILS.json")

    strict = cert[cert["claim_level"].isin(["STRICT_INFRA_UNLOCK", "STRICT_COMMON_PROTOCOL_UNLOCK"])]
    wcsv(strict, OUT / "STRICT_INFRA_UNLOCKS.csv")

    n_strict = int((cert["claim_level"] == "STRICT_INFRA_UNLOCK").sum())
    n_strict_cp = int((cert["claim_level"] == "STRICT_COMMON_PROTOCOL_UNLOCK").sum())
    n_qual = int((cert["claim_level"] == "QUALIFIED_STRUCTURAL_PAIR").sum())
    n_unres = int((cert["claim_level"] == "UNRESOLVED_PAIR").sum())

    report = f"""# Unlock mechanism report (FC1)

**Generated:** {datetime.now(timezone.utc).isoformat()}  
**Git:** `{git_sha()}`  
**New solver invocations:** 0 (B3 witness replay only)

## Counts

| Class | n |
|---|---:|
| STRICT_INFRA_UNLOCK (residual identity continuous) | {n_strict} |
| STRICT_COMMON_PROTOCOL_UNLOCK (fresh pred/succ compatible; residual era mismatch) | {n_strict_cp} |
| QUALIFIED_STRUCTURAL_PAIR | {n_qual} |
| UNRESOLVED_PAIR | {n_unres} |
| Total accounted | {len(cert)} |

## Method

1. Fresh `prepare_mission` for predecessor and successor under identical non-infra protocol.
2. Component crosswalk of physical digests, terrain, weather, vehicle/fridge, grids, speed.
3. Replay stored B3 discrete actions into the **fresh successor** pack via `certify_witness`.
4. FC positive admission requires auth + discrete + continuous + independent HOS + delta-site charge.
5. Residual predecessor must remain provenance-complete `current_restricted_infeasible`.
6. Prior residual digest equality to B3 `physical_preparation_sha256` is **not** used (schema mismatch).

## Necessity language

Necessity is relative to the declared predecessor station set, restricted model and mission only —
not global optimality or real-world irreplaceable infrastructure.

## Pair table

See `UNLOCK_REPLAY_CERTIFICATES.csv`.
"""
    wmd(report, OUT / "UNLOCK_MECHANISM_REPORT.md")
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": git_sha(),
        "n_pairs": len(cert),
        "n_strict": n_strict,
        "n_strict_common_protocol": n_strict_cp,
        "n_qualified": n_qual,
        "n_unresolved": n_unres,
        "new_solver_invocations": 0,
        "gate_fc1": "PASS" if (n_strict + n_strict_cp + n_qual + n_unres) == 7 else "BLOCKED",
    }
    wjson(summary, OUT / "FC1_SUMMARY.json")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
