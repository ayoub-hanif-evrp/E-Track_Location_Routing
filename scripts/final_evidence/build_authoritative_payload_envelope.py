#!/usr/bin/env python3
"""Build authoritative payload–SOC envelope by merging R-T28 with approved successors.

Rules:
  * Exact scenario identity: vehicle_key, od_id, soc_frac, payload_kg.
  * Replace only LIMIT_REACHED base cells when a compatible successor is OPTIMAL
    and operationally_served.
  * Preserve genuinely unresolved LIMIT cells (no compatible successor).
  * Refuse incompatible merges (protocol mismatch / non-OPTIMAL successor /
    incomplete identity).
  * Do not invent feasibility.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
TAB = FE / "tables/results"
STEP8 = FE / "experiments/referee_2026_12_03_stepwise/step8"
OUT_TAB = TAB / "R-T28c_authoritative_payload_envelope.csv"
OUT_SRC = FE / "figures/results/source_data/R-Fig14_authoritative_payload_envelope.csv"
OUT_SUM = (
    FE
    / "experiments/referee_2026_12_07_closeout/residual_corrections"
    / "payload_soc/P1_PAYLOAD_ENVELOPE_MERGE_SUMMARY.json"
)

KEY = ["vehicle_key", "od_id", "soc_frac", "payload_kg"]
PROTO = ["q", "time_step_min", "apply_taper", "speed_patch", "refrigeration_on", "weather_id"]


def _norm_key(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["vehicle_key"] = out["vehicle_key"].astype(str)
    out["od_id"] = out["od_id"].astype(str)
    out["soc_frac"] = pd.to_numeric(out["soc_frac"], errors="coerce")
    out["payload_kg"] = pd.to_numeric(out["payload_kg"], errors="coerce")
    return out


def load_successors() -> pd.DataFrame:
    """Approved OPTIMAL successors only (STEP8 merged LIMIT/payload ladder).

    R-T28b intervention is historical and may still contain LIMIT/INFEASIBLE
    rows for the same keys — it is not used as a replacement source here.
    """
    path = STEP8 / "STEP8_MERGED_LIMIT_PAYLOAD_SOC.csv"
    if not path.is_file():
        return pd.DataFrame()
    m = _norm_key(pd.read_csv(path))
    m = m[m["status"].notna() & m["soc_frac"].notna() & m["payload_kg"].notna()].copy()
    m["successor_source"] = "STEP8_MERGED_LIMIT_PAYLOAD_SOC"
    return m


def _norm_proto(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, bool):
        return bool(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        fv = float(v)
        if fv.is_integer():
            return int(fv)
        return fv
    s = str(v).strip()
    if s.lower() in {"true", "false"}:
        return s.lower() == "true"
    try:
        fv = float(s)
        if fv.is_integer():
            return int(fv)
        return fv
    except Exception:  # noqa: BLE001
        return s.lower()


def compatible_protocol(base_row: pd.Series, succ_row: pd.Series) -> tuple[bool, str]:
    for c in PROTO:
        if c not in base_row.index or c not in succ_row.index:
            continue
        bv, sv = base_row.get(c), succ_row.get(c)
        nb, ns = _norm_proto(bv), _norm_proto(sv)
        if nb is None or ns is None:
            continue
        if nb != ns:
            return False, f"protocol_mismatch:{c}:{bv!r}!={sv!r}"
    return True, "ok"


def merge_authoritative(
    base: pd.DataFrame,
    successors: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    base = _norm_key(base)
    successors = _norm_key(successors)
    # Prefer OPTIMAL served successors; first by source order then OPTIMAL
    succ_ok = successors[
        (successors["status"].astype(str) == "OPTIMAL")
        & (
            successors.get("operationally_served", pd.Series(True, index=successors.index))
            .astype(str)
            .str.lower()
            .isin(["true", "1"])
        )
    ].copy()
    succ_by_key: dict[tuple, pd.Series] = {}
    for _, row in succ_ok.iterrows():
        k = (row["vehicle_key"], row["od_id"], float(row["soc_frac"]), float(row["payload_kg"]))
        if k not in succ_by_key:
            succ_by_key[k] = row

    rows = []
    n_replaced = 0
    n_preserved_limit = 0
    n_incompatible = 0
    replacements: list[dict] = []
    for _, brow in base.iterrows():
        out = brow.to_dict()
        k = (
            str(brow["vehicle_key"]),
            str(brow["od_id"]),
            float(brow["soc_frac"]),
            float(brow["payload_kg"]),
        )
        st = str(brow.get("status") or "")
        out["merge_action"] = "retain_base"
        out["successor_source"] = None
        out["base_status"] = st
        if st == "LIMIT_REACHED":
            succ = succ_by_key.get(k)
            if succ is None:
                out["merge_action"] = "preserve_unresolved_limit"
                n_preserved_limit += 1
            else:
                ok, reason = compatible_protocol(brow, succ)
                if not ok:
                    out["merge_action"] = "incompatible_refused"
                    out["merge_refuse_reason"] = reason
                    n_incompatible += 1
                    n_preserved_limit += 1
                else:
                    # Replace operational outcome fields from successor; keep infra_tag from base.
                    for col in (
                        "status",
                        "operationally_served",
                        "objective",
                        "solver_status",
                        "min_soc",
                        "arrival_soc",
                        "discrete_replay_valid",
                        "physical_replay_valid",
                        "audit_ok",
                        "hos_ok",
                        "certification_status",
                    ):
                        if col in succ.index and pd.notna(succ.get(col)):
                            out[col] = succ.get(col)
                    out["status"] = "OPTIMAL"
                    out["operationally_served"] = True
                    out["merge_action"] = "replaced_limit_with_successor"
                    out["successor_source"] = succ.get("successor_source")
                    n_replaced += 1
                    replacements.append(
                        {
                            "key": "|".join(map(str, k)),
                            "infra_tag": brow.get("infra_tag"),
                            "base_status": st,
                            "successor_status": "OPTIMAL",
                            "successor_source": succ.get("successor_source"),
                        }
                    )
        rows.append(out)

    merged = pd.DataFrame(rows)
    summary = {
        "n_base": int(len(base)),
        "n_successor_optimal_keys": int(len(succ_by_key)),
        "n_limit_replaced": n_replaced,
        "n_limit_preserved_unresolved": n_preserved_limit,
        "n_incompatible_refused": n_incompatible,
        "replacements": replacements,
        "output_table": str(OUT_TAB.relative_to(ROOT).as_posix()),
        "policy": (
            "Exact key identity; LIMIT→OPTIMAL only via approved successors; "
            "unresolved LIMIT preserved; incompatible merges refused"
        ),
    }
    return merged, summary


def main() -> int:
    base_path = TAB / "R-T28_payload_envelope.csv"
    if not base_path.is_file():
        print(f"REFUSE: missing {base_path}", file=sys.stderr)
        return 2
    base = pd.read_csv(base_path)
    successors = load_successors()
    merged, summary = merge_authoritative(base, successors)
    OUT_TAB.parent.mkdir(parents=True, exist_ok=True)
    OUT_SRC.parent.mkdir(parents=True, exist_ok=True)
    OUT_SUM.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(OUT_TAB, index=False, lineterminator="\n")
    merged.to_csv(OUT_SRC, index=False, lineterminator="\n")
    OUT_SUM.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
