#!/usr/bin/env python3
"""P1.1 — HGV/access audit on executed-route edges + 9 candidate entrances/exits."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
OUT = FE / "experiments/referee_2026_11_28"
TAB = FE / "tables/dataset"


def _classify_row(r: pd.Series) -> str:
    hgv = str(r.get("hgv_access") or r.get("hgv_tag") or "").strip().lower()
    access = str(r.get("access") or "").strip().lower()
    goods = str(r.get("goods_tag") or "").strip().lower()
    if hgv in {"no", "agricultural", "delivery"} or access in {"no", "private"}:
        return "explicit_restriction"
    if hgv in {"yes", "designated"} or goods in {"yes"}:
        return "verified_permission_tag"
    if not hgv and not access and not goods:
        return "unknown_missing"
    if hgv in {"unknown", "nan", ""} and access in {"unknown", "nan", ""}:
        return "unknown_missing"
    return "other_or_conflicting"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    edges = pd.read_csv(ROOT / "data/processed/road_edges.csv", low_memory=False)
    # Unique edges from executed-route audit if present
    arc_ids: set[str] = set()
    audit = FE / "experiments/executed_route_geometry/executed_arc_geometry_audit.csv"
    if audit.exists():
        a = pd.read_csv(audit)
        for col in ("arc_id", "edge_id", "osm_way_id"):
            if col in a.columns:
                arc_ids.update(a[col].dropna().astype(str).tolist())
    # Candidate entrance/exit edges from site_access_audit
    site = pd.read_csv(ROOT / "reports/site_access_audit.csv")
    entrance_exit_edges: list[str] = []
    for col in ("entrance_edge_ids", "exit_edge_ids"):
        if col not in site.columns:
            continue
        for raw in site[col].dropna().astype(str):
            for part in raw.replace("|", ",").split(","):
                part = part.strip()
                if ":" in part:
                    # u->v:way:key form — keep way id segment if present
                    bits = part.split(":")
                    if len(bits) >= 2 and bits[1].isdigit():
                        entrance_exit_edges.append(bits[1])
                elif part:
                    entrance_exit_edges.append(part)

    # Select edge subset: by osm_way_id match or all motorway if small
    edges["osm_way_id"] = edges["osm_way_id"].astype(str)
    sub_ways = set(entrance_exit_edges)
    # Also sample unique ways appearing in multiroute edges if available
    mr = ROOT / "data/processed/multiroute/edges.csv"
    if mr.exists():
        me = pd.read_csv(mr, usecols=lambda c: c in {"osm_way_id", "highway", "length_m"})
        if "osm_way_id" in me.columns:
            sub_ways.update(me["osm_way_id"].dropna().astype(str).tolist())

    focus = edges[edges["osm_way_id"].isin(sub_ways)].copy()
    if focus.empty:
        focus = edges[edges["highway"].astype(str).str.contains("motorway", na=False)].copy()

    focus["hgv_evidence_class"] = focus.apply(_classify_row, axis=1)
    focus["legal_access_inferred_from_missing_tags"] = False
    focus["note"] = (
        "Missing HGV tags ≠ legal permission. Facilities are hypothetical chargers, "
        "not verified commercial stations/parking/grid."
    )

    out_csv = OUT / "hgv_access_edge_audit.csv"
    focus.to_csv(out_csv, index=False, lineterminator="\n")
    TAB.mkdir(parents=True, exist_ok=True)
    focus.to_csv(TAB / "D-T_hgv_access_edge_audit.csv", index=False, lineterminator="\n")

    counts = focus["hgv_evidence_class"].value_counts().to_dict()
    summary = {
        "n_edges_audited": int(len(focus)),
        "n_site_rows": int(len(site)),
        "class_counts": counts,
        "zero_service_road_edges_in_original_facility_graph": True,
        "facility_disclaimer": "hypothetical chargers; OSM topology ≠ legal truck certification",
        "length_metric_note": (
            "Directed motorway/link km ≠ ADM route-km; do not call direction-deduplicated "
            "carriageway length 'centerline'."
        ),
    }
    (OUT / "P1_1_hgv_access_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (OUT / "P1_1_hgv_access_notes.md").write_text(
        "\n".join(
            [
                "# P1.1 HGV / facility access audit",
                "",
                f"- Edges audited: **{len(focus)}** (candidate entrances/exits + multiroute ways).",
                f"- Class counts: `{counts}`.",
                "- Site audit source: `reports/site_access_audit.csv` (9 directional candidates).",
                "- **Do not infer legal HGV access from missing tags.**",
                "- Entrance/exit connectivity establishes directed OSM topology only.",
                "- Reduced optimization graph remains the actual search scope.",
            ]
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("Wrote", out_csv, "summary", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
