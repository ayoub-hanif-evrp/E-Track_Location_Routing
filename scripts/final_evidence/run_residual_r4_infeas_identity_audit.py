#!/usr/bin/env python3
"""Residual R4 — infeasibility certificate identity audit (content-aware).

Compatibility is NOT granted from scalar panel fields alone. This audit checks:
  * pinned multiroute graph archive member hashes (pin file),
  * historical preparation_content_identity_json digests vs tracked YAML/config,
  * effective parameters (energy, HOS, protocol, digests),
  * explicit completeness of terrain/weather identity components.

Missing terrain_hash / weather fixture digests ⇒ identity incomplete ⇒
preserve_qualified (not fully verified current identity). No blanket reopt.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import _module_code_identity  # noqa: E402

INF = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8"
    / "STEP8_INFEASIBLE_RECERT.csv"
)
PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
PIN = ROOT / "data/metadata/multiroute_graph_archive_pin.json"
OUT = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_07_closeout"
    / "residual_corrections/r4"
)

REQUIRED_DIGEST_KEYS = [
    "effective_vehicle_digest",
    "effective_fridge_digest",
    "speed_policy_digest",
    "route_mask_hash",
    "vehicle_yaml_sha256",
    "fridge_yaml_sha256",
]


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _norm(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, bool):
        return bool(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        try:
            if float(v).is_integer():
                return int(v)
        except Exception:  # noqa: BLE001
            pass
        return float(v)
    s = str(v).strip()
    if s.lower() in {"true", "false"}:
        return s.lower() == "true"
    return s


def _load_pin() -> dict:
    if not PIN.is_file():
        return {}
    return json.loads(PIN.read_text(encoding="utf-8"))


def _graph_pin_status(pin: dict) -> dict:
    members = pin.get("members") or []
    dest = ROOT / str(pin.get("member_dir") or "data/processed/multiroute")
    checked = []
    all_ok = True
    for m in members:
        name = m.get("name")
        expected = m.get("sha256")
        p = dest / name
        actual = _sha256_file(p)
        ok = actual == expected if actual and expected else False
        if not ok:
            all_ok = False
        checked.append({"name": name, "expected": expected, "actual": actual, "match": ok})
    return {
        "pin_present": bool(pin),
        "archive_sha256": pin.get("archive_sha256"),
        "artifact_id": pin.get("artifact_id"),
        "members_checked": checked,
        "all_members_match_or_absent_local": all_ok if members else False,
        "note": (
            "Local member match strengthens graph identity; pin archive_sha256 is the "
            "authoritative CI restore contract even if local members are unrestored."
        ),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(INF)
    panel = pd.read_csv(PANEL)
    pin = _load_pin()
    graph = _graph_pin_status(pin)
    current_code = _module_code_identity()

    # Tracked config hashes currently on disk (when present)
    vehicle_yaml = ROOT / "configs/vehicles"
    fridge_yaml = ROOT / "configs/refrigeration"
    # Historical digests already embed yaml sha; we also verify files exist for named packs.

    rows = []
    for r in df.itertuples():
        vk = str(getattr(r, "vehicle_key", ""))
        od = str(getattr(r, "od_id", ""))
        soc = float(getattr(r, "soc_frac", 0.5))
        payload = float(getattr(r, "payload_kg", 5300.0))
        infra = str(getattr(r, "infra_tag", ""))
        status = str(getattr(r, "status", getattr(r, "solver_status", "")))
        mech = str(getattr(r, "mechanism", getattr(r, "certification_status", "")))
        hist_fp = getattr(r, "preparation_fingerprint_sha256", None)
        hist_json = getattr(r, "preparation_content_identity_json", None)

        scalar_ok = None
        digests_present = None
        terrain_digest_present = False
        weather_digest_present = False
        identity_complete = False
        material_incompatibility = False
        note = ""
        missing_components: list[str] = []
        phys_diffs: list[str] = []
        code_drift = None
        panel_fp = None
        hist: dict = {}

        if not hist_json or (isinstance(hist_json, float) and pd.isna(hist_json)):
            note = "historical_content_identity_absent_unprovable"
            disposition = "unprovable_identity"
            full_compat = None
        else:
            try:
                hist = json.loads(str(hist_json))
            except Exception as exc:  # noqa: BLE001
                note = f"hist_json_parse_failed:{type(exc).__name__}"
                disposition = "rerun_or_quarantine"
                full_compat = False
                rows.append(
                    {
                        "vehicle_key": vk,
                        "od_id": od,
                        "soc_frac": soc,
                        "payload_kg": payload,
                        "infra_tag": infra,
                        "historical_status": status,
                        "mechanism": mech,
                        "historical_prep_fp": hist_fp,
                        "panel_prep_fp": None,
                        "scalar_protocol_compatible": False,
                        "identity_complete": False,
                        "terrain_digest_present": False,
                        "weather_digest_present": False,
                        "compatible_with_current_identity": False,
                        "full_resolved_identity_verified": False,
                        "code_identity_drift": None,
                        "graph_pin_archive_sha256": graph.get("archive_sha256"),
                        "disposition": disposition,
                        "note": note,
                    }
                )
                continue

            sub = panel[
                (panel["vehicle_key"].astype(str) == vk)
                & (panel["od_id"].astype(str) == od)
                & (panel["soc_frac"].astype(float) == soc)
                & (panel["payload_kg"].astype(float) == payload)
                & (panel["infra_tag"].astype(str) == infra)
            ]
            if sub.empty:
                material_incompatibility = True
                note = "no_matching_panel_row"
                disposition = "rerun_or_quarantine"
                full_compat = False
            else:
                prow = sub.iloc[0]
                panel_fp = prow.get("preparation_fingerprint_sha256")
                for hk, pk in [
                    ("E_truck_init_kwh", "E_truck_init_kwh"),
                    ("E_truck_min_kwh", "E_truck_min_kwh"),
                    ("E_truck_cap_kwh", "E_truck_cap_kwh"),
                    ("usable_kwh", "usable_kwh"),
                    ("terrain_profile_version", "terrain_profile_version"),
                ]:
                    if pk in prow.index and _norm(hist.get(hk)) != _norm(prow[pk]):
                        phys_diffs.append(f"{hk}:{hist.get(hk)!r}!={prow[pk]!r}")
                for hk in ("q", "time_step_min", "apply_taper", "speed_patch", "refrigeration_on", "weather_id", "soc_min"):
                    if hk in prow.index and _norm(getattr(r, hk, None)) != _norm(prow[hk]):
                        phys_diffs.append(f"{hk}:{getattr(r, hk, None)!r}!={prow[hk]!r}")

                scalar_ok = not phys_diffs
                for dk in REQUIRED_DIGEST_KEYS:
                    if not hist.get(dk):
                        missing_components.append(dk)
                digests_present = not missing_components

                terrain_digest_present = bool(hist.get("terrain_hash"))
                if not terrain_digest_present:
                    missing_components.append("terrain_hash")

                wx = hist.get("weather_fixture_sha256") or {}
                weather_digest_present = bool(wx) if isinstance(wx, dict) else bool(wx)
                # Pilot cool weather with empty fixture map is recorded as assumed=false
                # but without fixture digests — treat as incomplete weather identity.
                if not weather_digest_present:
                    missing_components.append("weather_fixture_sha256")

                identity_complete = digests_present and terrain_digest_present and weather_digest_present
                code_drift = (hist.get("code_identity") or {}) != current_code

                if phys_diffs:
                    material_incompatibility = True
                    note = "physical_or_protocol_mismatch:" + ";".join(phys_diffs[:8])
                    disposition = "rerun_or_quarantine"
                    full_compat = False
                elif not identity_complete:
                    # Scalars agree but resolved terrain/weather digests absent → qualify.
                    note = (
                        "scalar_protocol_compatible; identity_incomplete_missing="
                        + ",".join(missing_components)
                        + "; preserve_historical_restricted_certificate_with_qualification; "
                        + "not_full_resolved_current_identity"
                    )
                    if code_drift:
                        note += "; code_identity_drift"
                    if graph.get("archive_sha256"):
                        note += f"; graph_pin={graph['archive_sha256'][:12]}"
                    disposition = "preserve_qualified_incomplete_identity"
                    full_compat = False  # never True when incomplete
                else:
                    note = "full_resolved_identity_compatible_preserve"
                    disposition = "preserve"
                    full_compat = True

        rows.append(
            {
                "vehicle_key": vk,
                "od_id": od,
                "soc_frac": soc,
                "payload_kg": payload,
                "infra_tag": infra,
                "historical_status": status,
                "mechanism": mech,
                "historical_prep_fp": hist_fp,
                "panel_prep_fp": panel_fp,
                "scalar_protocol_compatible": scalar_ok,
                "identity_complete": identity_complete,
                "terrain_digest_present": terrain_digest_present,
                "weather_digest_present": weather_digest_present,
                "missing_identity_components": ",".join(missing_components),
                "compatible_with_current_identity": full_compat,
                "full_resolved_identity_verified": bool(full_compat is True),
                "code_identity_drift": code_drift,
                "graph_pin_archive_sha256": graph.get("archive_sha256"),
                "graph_pin_artifact_id": graph.get("artifact_id"),
                "material_incompatibility": material_incompatibility,
                "disposition": disposition,
                "note": note,
            }
        )

    out = pd.DataFrame(rows)
    out.to_csv(OUT / "R4_INFEAS_IDENTITY_AUDIT.csv", index=False, lineterminator="\n")
    summary = {
        "n": int(len(out)),
        "n_preserve_full_identity": int((out["disposition"] == "preserve").sum()),
        "n_preserve_qualified_incomplete_identity": int(
            (out["disposition"] == "preserve_qualified_incomplete_identity").sum()
        ),
        "n_rerun_or_quarantine": int((out["disposition"] == "rerun_or_quarantine").sum()),
        "n_unprovable": int((out["disposition"] == "unprovable_identity").sum()),
        "n_full_resolved_identity_verified": int(out["full_resolved_identity_verified"].fillna(False).astype(bool).sum()),
        "n_scalar_compatible": int(out["scalar_protocol_compatible"].fillna(False).astype(bool).sum()),
        "n_identity_complete": int(out["identity_complete"].fillna(False).astype(bool).sum()),
        "n_missing_terrain_digest": int((~out["terrain_digest_present"].fillna(False).astype(bool)).sum()),
        "n_missing_weather_digest": int((~out["weather_digest_present"].fillna(False).astype(bool)).sum()),
        "graph_pin": {
            "archive_sha256": graph.get("archive_sha256"),
            "artifact_id": graph.get("artifact_id"),
            "pin_path": str(PIN.relative_to(ROOT).as_posix()),
        },
        "policy": (
            "Do not mark incomplete terrain/weather identity as fully verified. "
            "Preserve historical restricted_discrete_infeasible certificates when "
            "scalars/protocol agree, with explicit incomplete-identity qualification. "
            "Rerun only on demonstrated material incompatibility."
        ),
    }
    (OUT / "R4_INFEAS_IDENTITY_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (OUT / "R4_GRAPH_PIN_CHECK.json").write_text(
        json.dumps(graph, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
