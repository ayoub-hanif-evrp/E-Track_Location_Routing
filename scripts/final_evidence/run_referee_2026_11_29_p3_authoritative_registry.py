#!/usr/bin/env python3
"""P3 correction: exact historical 14-OD / stressed-SOC registry.

Physical evaluations are keyed by (vehicle, od, soc, infra). Scenario rows
(stressed_mixed / common_soc_80) may share a physical evaluation when the
historical stressed SOC equals 0.8 -- that reuse is explicit, not a new solve.
Missing physical cells: fes_rabat / rabat_fes at 0.8 (16 cells).
Extra 0.5 cells from v1 panel are preserved as diagnostic, not authoritative.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from direction_blind_access import installed_for_model  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
TAB = ROOT / "results/final_evidence/tables/results"
TRACES = OUT / "traces"

ODS = [
    "casa_agadir", "agadir_casa", "casa_marrakech", "marrakech_casa",
    "casa_rabat", "rabat_casa", "casa_tangier", "tangier_casa",
    "fes_rabat", "rabat_fes",
    "marrakech_agadir", "agadir_marrakech", "rabat_tangier", "tangier_rabat",
]
STRESSED = {od: 0.8 for od in ODS}
STRESSED.update({"casa_agadir": 0.5, "casa_marrakech": 0.5, "marrakech_agadir": 0.5})
I = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}
INFRA_HIST = {
    "I0": "I0_none",
    "I1": "I1_benguerir_ca",
    "I2": "I2_benguerir_larache",
    "I3": "I3_benguerir_ca_larache_benguerir_ac",
}



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def _save_trace(row: dict, stem: str) -> str:
    TRACES.mkdir(parents=True, exist_ok=True)
    blob = {k: row.get(k) for k in (
        "solver_action_trace_json", "action_trace_json", "status",
        "certification_status", "physical_failure_reason",
        "preparation_fingerprint_sha256", "min_soc", "objective")}
    raw = json.dumps(blob, allow_nan=False, sort_keys=True).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()[:12]
    p = TRACES / f"{stem}_{h}.json"
    p.write_bytes(raw + b"\n")
    return str(p.relative_to(ROOT)).replace("\\", "/")


def load_physical() -> dict:
    """Index physical evaluations by content-addressed preparation identity.

    Legacy rows without ``preparation_fingerprint_sha256`` are retained under a
    label-only key but tagged ``compatibility_uncertain`` so they cannot be
    silently promoted as fingerprint-matched evidence for a new protocol.
    Prefer fingerprint keys when present; never overwrite a fingerprint-keyed
    row with a label-only clone.
    """
    phys: dict[tuple, dict] = {}

    def _ingest(df: pd.DataFrame) -> None:
        for _, r in df.iterrows():
            row = r.to_dict()
            od = str(row["od_id"])
            vk = str(row["vehicle_key"])
            soc = float(row["soc_frac"])
            tag = str(row["infra_tag"])
            fp = row.get("preparation_fingerprint_sha256")
            fp_s = None if fp is None or (isinstance(fp, float) and pd.isna(fp)) else str(fp)
            if fp_s:
                key = (od, vk, soc, tag, fp_s)
                row["registry_compatibility"] = "fingerprint_matched"
            else:
                key = (od, vk, soc, tag, "NO_PREP_FP")
                row["registry_compatibility"] = "compatibility_uncertain"
                row["registry_note_step4"] = (
                    "legacy_label_only_reuse; missing preparation_fingerprint_sha256"
                )
            # Do not let a weaker key overwrite a stronger fingerprint entry.
            if key in phys and phys[key].get("registry_compatibility") == "fingerprint_matched":
                if row.get("registry_compatibility") != "fingerprint_matched":
                    continue
            phys[key] = row

    src = OUT / "matched_corrected_224_panel.csv"
    if src.exists():
        df = pd.read_csv(src)
        df = df[df["status"] != "INPUT_FAILED"]
        _ingest(df)
    missing = OUT / "p3_fes_physical_cells.csv"
    if missing.exists():
        _ingest(pd.read_csv(missing))
    return phys


def run_missing_fes(phys: dict) -> None:
    path = OUT / "p3_fes_physical_cells.csv"
    rows: list[dict] = []
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {(r["od_id"], r["vehicle_key"], float(r["soc_frac"]), r["infra_tag"]) for _, r in old.iterrows()}
    for od in ("fes_rabat", "rabat_fes"):
        for vk in ("eactros_600", "volvo_475"):
            soc = 0.8
            need = [t for t in I if (od, vk, soc, t) not in done and (od, vk, soc, t) not in phys]
            if not need:
                continue
            print(f"[P3-fes] {vk} {od} soc={soc} need={need}", flush=True)
            pack = prepare_mission(vehicle_key=vk, od_id=od, payload=5300.0, soc=soc,
                                    weather_id="cool", refrigeration_on=True, soc_min=0.10)
            mid = pack["meta"]["mission_id"]
            tmpl = pack["context"]["prepared"][mid].template
            key_of = {s.id: s.station_key for s in pack["cfg"].sites}
            tmpl_keys = set(tmpl.stations.keys())
            for tag in need:
                invest = I[tag]
                installed, _, notes = installed_for_model(invest=invest, model="direction_aware",
                                                          template_stations=tmpl_keys, key_of=key_of)
                if tag == "I3":
                    installed = {s for s in invest if key_of.get(s, s[2:]) in tmpl_keys or s in tmpl_keys}
                row = evaluate_prepared(pack, installed=installed, max_seconds=300.0,
                                        max_expansions=1_000_000, include_energy_only=False)
                row["trace_path"] = _save_trace(row, f"p3_{vk}_{od}_s80_{tag}")
                for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
                    row.pop(k, None)
                row["infra_tag"] = tag
                row["installed_effective"] = ",".join(sorted(installed))
                row["mapping_notes"] = str(notes)
                row["family"] = "matched_corrected_224_fes_physical"
                print(f"  -> {row.get('status')} served={row.get('operationally_served')}", flush=True)
                rows.append(row)
                done.add((od, vk, soc, tag))
                pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    phys = load_physical()
    run_missing_fes(phys)
    phys = load_physical()

    def _lookup_physical(od: str, vk: str, soc: float, tag: str) -> dict | None:
        # Prefer any fingerprint-keyed row for this label; else legacy NO_PREP_FP.
        matches = [
            v
            for k, v in phys.items()
            if k[0] == od and k[1] == vk and abs(float(k[2]) - float(soc)) < 1e-12 and k[3] == tag
        ]
        if not matches:
            return None
        matched = [m for m in matches if m.get("registry_compatibility") == "fingerprint_matched"]
        return matched[0] if matched else matches[0]

    scenario_rows: list[dict] = []
    missing_keys = []
    for od in ODS:
        for vk in ("eactros_600", "volvo_475"):
            for scen, soc in (("stressed_mixed", STRESSED[od]), ("common_soc_80", 0.8)):
                for tag in I:
                    key = (od, vk, float(soc), tag)
                    base = _lookup_physical(od, vk, float(soc), tag)
                    if base is None:
                        missing_keys.append(key)
                        scenario_rows.append({
                            "od_id": od, "vehicle_key": vk, "soc_scenario": scen,
                            "soc_frac": soc, "infra_tag": tag,
                            "infra_config_id": INFRA_HIST[tag],
                            "status": "NOT_EVALUATED", "certification_status": "not_evaluated",
                            "operationally_served": False, "family": "matched_corrected_224_authoritative",
                        })
                        continue
                    r = dict(base)
                    r["soc_scenario"] = scen
                    r["infra_config_id"] = INFRA_HIST[tag]
                    r["family"] = "matched_corrected_224_authoritative"
                    if r.get("registry_compatibility") == "compatibility_uncertain":
                        r["registry_note"] = (
                            "legacy_label_reuse_compatibility_uncertain;"
                            + (
                                "physical_evaluation_shared_stressed_equals_common80"
                                if scen == "stressed_mixed" and abs(float(soc) - 0.8) < 1e-12
                                else "physical_evaluation_direct"
                            )
                        )
                    else:
                        r["registry_note"] = (
                            "physical_evaluation_shared_stressed_equals_common80"
                            if scen == "stressed_mixed" and abs(float(soc) - 0.8) < 1e-12
                            else "physical_evaluation_direct"
                        )
                    scenario_rows.append(r)

    df = pd.DataFrame(scenario_rows)
    out_path = OUT / "matched_corrected_224_authoritative.csv"
    df.to_csv(out_path, index=False, lineterminator="\n")
    _guarded_to_csv(df, TAB / "R-T37_matched_corrected_224_panel.csv", index=False, lineterminator="\n")

    # Coverage by vehicle x scenario x infra (scenario rows, historical denominators)
    def served(s):
        return s.astype(str).str.lower().isin(["true", "1"])
    cov = (df.assign(served=served(df["operationally_served"]))
             .groupby(["vehicle_key", "soc_scenario", "infra_tag"])["served"]
             .agg(["sum", "count"]).reset_index()
             .rename(columns={"sum": "n_served", "count": "n_missions"}))
    cov.to_csv(OUT / "P3_corrected_224_coverage.csv", index=False, lineterminator="\n")
    _guarded_to_csv(cov, TAB / "R-T37b_corrected_224_coverage.csv", index=False, lineterminator="\n")

    bounds = {
        "n_scenario_rows": int(len(df)),
        "n_planned": 224,
        "n_missing_physical_keys": len(missing_keys),
        "missing_keys": [list(k) for k in missing_keys],
        "verified_feasible_scenario_rows": int(served(df["operationally_served"]).sum()),
        "status_counts": df["status"].value_counts(dropna=False).to_dict(),
        "certification_counts": df["certification_status"].value_counts(dropna=False).to_dict() if "certification_status" in df else {},
        "unique_physical_keys_used": len({(r["od_id"], r["vehicle_key"], float(r["soc_frac"]), r["infra_tag"]) for _, r in df.iterrows() if r["status"] != "NOT_EVALUATED"}),
        "wall_sec_this_run": time.time() - t0,
        "note": "Scenario rows = historical registry (stressed may equal common80; shared physical evaluation flagged). Discrete INFEASIBLE is model/grid-relative.",
    }
    (OUT / "P3_corrected_224_bounds.json").write_text(json.dumps(bounds, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("BOUNDS", bounds)
    return 0 if not missing_keys else 2


if __name__ == "__main__":
    raise SystemExit(main())
