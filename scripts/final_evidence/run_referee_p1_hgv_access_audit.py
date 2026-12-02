#!/usr/bin/env python3
"""P2.3 — HGV/access audit on executed-route micro-edges + 9 directional facility paths."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
OUT = FE / "experiments/referee_2026_11_29"
TAB = FE / "tables/dataset"
EXEC_AUDIT = FE / "experiments/executed_route_geometry/executed_arc_geometry_audit.csv"
DECISION_GRAPH = ROOT / "data/processed/multiroute/decision_graph.json"
EXPANDED_EDGES = ROOT / "data/processed/multiroute/edges.csv"
SITE_AUDIT = ROOT / "reports/site_access_audit.csv"
BBOX_JSON = ROOT / "data/raw/multiroute_national_longhaul.osm.bbox.json"
PBF = ROOT / "data/raw/morocco-261106.osm.pbf"

RESEARCH_GCM_KG = 40000.0  # documented heavy screen (configs/optimization/multiroute_pilot.yaml)

EXTRA_TAG_KEYS = (
    "hgv",
    "access",
    "motor_vehicle",
    "goods",
    "maxweight",
    "maxaxleload",
    "maxheight",
    "maxwidth",
    "maxlength",
    "turn",
    "conditional",
)

_EDGE_SPEC = re.compile(
    r"(?P<u>\d+)->(?P<v>\d+):(?P<way>\d+):(?P<key>\d+)"
)


def _parse_tags_cell(raw: Any) -> dict[str, str]:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return {}
    if isinstance(raw, dict):
        return {str(k): "" if v is None else str(v) for k, v in raw.items()}
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return {}
        try:
            data = json.loads(text.replace("'", '"'))
            if isinstance(data, dict):
                return {str(k): "" if v is None else str(v) for k, v in data.items()}
        except json.JSONDecodeError:
            pass
    return {}


def _classify_evidence(row: pd.Series) -> str:
    """Never infer legal access from absence."""
    hgv = str(row.get("tag_hgv") or "").strip().lower()
    access = str(row.get("tag_access") or "").strip().lower()
    goods = str(row.get("tag_goods") or "").strip().lower()
    motor = str(row.get("tag_motor_vehicle") or "").strip().lower()

    restrictions: list[str] = []
    permissions: list[str] = []

    if hgv in {"no", "agricultural", "delivery"}:
        restrictions.append(f"hgv={hgv}")
    if access in {"no", "private"}:
        restrictions.append(f"access={access}")
    if motor == "no":
        restrictions.append("motor_vehicle=no")
    if goods == "no":
        restrictions.append("goods=no")

    if hgv in {"yes", "designated"}:
        permissions.append(f"hgv={hgv}")
    if goods in {"yes", "designated"}:
        permissions.append(f"goods={goods}")
    if motor in {"yes", "destination"}:
        permissions.append(f"motor_vehicle={motor}")

    if restrictions and permissions:
        return "conflicting"
    if restrictions:
        return "explicit_restriction"
    if permissions:
        return "verified_permission_tag"
    if str(row.get("osm_way_id") or "").strip() == "" or not str(row.get("highway") or "").strip():
        return "missing_raw_data"
    if not hgv and not access and not goods and not motor:
        return "unknown_missing"
    if hgv in {"unknown", "nan"} and access in {"unknown", "nan", ""}:
        return "unknown_missing"
    return "unknown_missing"


def _load_edges_index(edges_path: Path) -> dict[tuple[int, int], list[pd.Series]]:
    usecols = [
        "u",
        "v",
        "edge_key",
        "osm_way_id",
        "length_m",
        "highway",
        "access",
        "hgv_tag",
        "goods_tag",
        "hgv_access",
        "geometry_wkt",
    ]
    edges = pd.read_csv(edges_path, usecols=usecols, low_memory=False)
    idx: dict[tuple[int, int], list[pd.Series]] = defaultdict(list)
    for _, row in edges.iterrows():
        idx[(int(row.u), int(row.v))].append(row)
    return idx


def _edge_length_m(idx: dict[tuple[int, int], list[pd.Series]], u: int, v: int) -> float:
    rows = idx.get((u, v), [])
    if not rows:
        return 0.0
    return float(max(float(r.length_m) for r in rows))


def _slice_parent_pairs(
    parent_arc: dict[str, Any],
    macro_s0_m: float,
    length_m: float,
    idx: dict[tuple[int, int], list[pd.Series]],
) -> list[tuple[int, int]]:
    pairs = [(int(p[0]), int(p[1])) for p in (parent_arc.get("osm_edge_pairs") or [])]
    if not pairs or length_m <= 0:
        return pairs
    if macro_s0_m <= 1e-6 and length_m >= sum(_edge_length_m(idx, u, v) for u, v in pairs) - 1.0:
        return pairs

    out: list[tuple[int, int]] = []
    traversed = 0.0
    started = macro_s0_m <= 1e-6
    for u, v in pairs:
        seg = _edge_length_m(idx, u, v)
        if not started:
            if traversed + seg > macro_s0_m:
                started = True
            else:
                traversed += seg
                continue
        out.append((u, v))
        span = sum(_edge_length_m(idx, a, b) for a, b in out)
        if span >= length_m - 0.5:
            break
    return out or pairs


def _expand_executed_micro_pairs(
    audit: pd.DataFrame,
    by_arc: dict[str, dict[str, Any]],
    idx: dict[tuple[int, int], list[pd.Series]],
) -> dict[tuple[int, int], set[str]]:
    """Map directed micro (u,v) -> set of provenance labels."""
    sources: dict[tuple[int, int], set[str]] = defaultdict(set)
    spec_cols = ["arc_id", "parent_arc_id", "macro_s0_m", "length_m_macro", "length_m_trace", "od_id"]
    for _, row in audit.drop_duplicates(subset=spec_cols).iterrows():
        aid = str(row.arc_id)
        arc = by_arc.get(aid)
        od = str(row.od_id)
        if arc:
            pairs = [(int(p[0]), int(p[1])) for p in (arc.get("osm_edge_pairs") or [])]
        else:
            pid = str(row.parent_arc_id or "")
            parent = by_arc.get(pid)
            if not parent:
                continue
            length = float(row.length_m_macro or row.length_m_trace or 0.0)
            pairs = _slice_parent_pairs(parent, float(row.macro_s0_m or 0.0), length, idx)
        for uv in pairs:
            sources[uv].add(f"executed_route:{od}:{aid}")
    return sources


def _parse_site_edge_specs(site: pd.DataFrame) -> dict[tuple[int, int], set[str]]:
    sources: dict[tuple[int, int], set[str]] = defaultdict(set)
    for _, row in site.iterrows():
        name = str(row.get("official_name") or "")
        for role in ("entrance", "exit"):
            col = f"{role}_edge_ids"
            raw = row.get(col)
            if pd.isna(raw) or not str(raw).strip():
                continue
            for chunk in str(raw).split("|"):
                chunk = chunk.strip()
                m = _EDGE_SPEC.search(chunk)
                if not m:
                    continue
                u, v = int(m.group("u")), int(m.group("v"))
                way = m.group("way")
                sources[(u, v)].add(f"facility_{role}:{name}:way{way}")
    return sources


def _merge_sources(
    *parts: dict[tuple[int, int], set[str]]
) -> dict[tuple[int, int], set[str]]:
    merged: dict[tuple[int, int], set[str]] = defaultdict(set)
    for part in parts:
        for uv, labels in part.items():
            merged[uv].update(labels)
    return merged


def _pick_row(rows: list[pd.Series], way_hint: str | None) -> pd.Series:
    if way_hint:
        for r in rows:
            if str(int(r.osm_way_id)) == way_hint:
                return r
    return rows[0]


def _build_audit_rows(
    merged: dict[tuple[int, int], set[str]],
    idx: dict[tuple[int, int], list[pd.Series]],
    way_tags: dict[str, dict[str, str]],
) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for (u, v), labels in sorted(merged.items()):
        rows = idx.get((u, v), [])
        way_hint = None
        for lab in labels:
            wm = re.search(r":way(\d+)$", lab)
            if wm:
                way_hint = wm.group(1)
                break
        if not rows:
            records.append(
                {
                    "u": u,
                    "v": v,
                    "edge_key": "",
                    "osm_way_id": way_hint or "",
                    "highway": "",
                    "length_m": "",
                    "source_scope": ";".join(sorted(labels)),
                    "scope_executed_route": any("executed_route:" in x for x in labels),
                    "scope_facility_access": any(x.startswith("facility_") for x in labels),
                    "raw_tags_recovered": False,
                    "hgv_evidence_class": "missing_raw_data",
                    "legal_access_inferred_from_missing_tags": False,
                    "note": "Micro-edge absent from expanded graph CSV; no invented tags.",
                }
            )
            continue
        base = _pick_row(rows, way_hint)
        way_id = str(int(base.osm_way_id))
        tags = way_tags.get(way_id, {})
        for k in EXTRA_TAG_KEYS:
            if k in tags:
                continue
        tag_hgv = tags.get("hgv") or (str(base.hgv_tag) if str(base.hgv_tag) != "nan" else "")
        tag_access = tags.get("access") or (str(base.access) if str(base.access) != "nan" else "")
        tag_goods = tags.get("goods") or (str(base.goods_tag) if str(base.goods_tag) != "nan" else "")
        tag_motor = tags.get("motor_vehicle", "")
        recovered = bool(tags) or any(
            x and str(x).lower() not in {"nan", "unknown", ""}
            for x in (tag_hgv, tag_access, tag_goods, tag_motor)
        )
        record: dict[str, Any] = {
            "u": u,
            "v": v,
            "edge_key": int(base.edge_key),
            "osm_way_id": way_id,
            "highway": str(base.highway),
            "length_m": float(base.length_m),
            "source_scope": ";".join(sorted(labels)),
            "scope_executed_route": any("executed_route:" in x for x in labels),
            "scope_facility_access": any(x.startswith("facility_") for x in labels),
            "tag_hgv": tag_hgv,
            "tag_access": tag_access,
            "tag_goods": tag_goods,
            "tag_motor_vehicle": tag_motor,
            "processed_hgv_access": str(base.hgv_access),
            "raw_tags_recovered": recovered,
            "legal_access_inferred_from_missing_tags": False,
            "research_gcm_kg": RESEARCH_GCM_KG,
            "note": (
                "Missing HGV/weight/turn tags ≠ legal permission. "
                "Facilities are hypothetical chargers, not verified commercial sites."
            ),
        }
        for key in EXTRA_TAG_KEYS:
            val = tags.get(key, "")
            record[f"raw_{key}"] = val if val not in ("", "nan") else ""
        record["hgv_evidence_class"] = _classify_evidence(pd.Series(record))
        records.append(record)
    return pd.DataFrame(records)


def _load_way_tags_from_pbf(way_ids: set[str], cache_path: Path) -> dict[str, dict[str, str]]:
    key = hashlib.sha256(",".join(sorted(way_ids)).encode()).hexdigest()[:16]
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached.get("focus_hash") == key:
            return {str(k): v for k, v in (cached.get("ways") or {}).items()}

    try:
        from pyrosm import OSM
    except ImportError:
        return {}

    bbox = json.loads(BBOX_JSON.read_text(encoding="utf-8"))["bbox"]
    osm = OSM(str(PBF), bounding_box=bbox)
    _, edges = osm.get_network(nodes=True, network_type="driving")
    id_col = "id" if "id" in edges.columns else "osmid"
    want = {int(w) for w in way_ids if str(w).isdigit()}
    sub = edges[edges[id_col].isin(want)]
    ways: dict[str, dict[str, str]] = {}
    for _, row in sub.iterrows():
        wid = str(int(row[id_col]))
        tags = _parse_tags_cell(row.get("tags"))
        for col in EXTRA_TAG_KEYS:
            if tags.get(col):
                continue
            if col in row.index and pd.notna(row[col]) and str(row[col]).strip():
                tags[col] = str(row[col])
        if tags:
            ways[wid] = {k: tags.get(k, "") for k in EXTRA_TAG_KEYS if tags.get(k)}
    cache_path.write_text(
        json.dumps({"focus_hash": key, "ways": ways}, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return ways


def _site_reconciliation(site: pd.DataFrame) -> dict[str, Any]:
    matched = site[site["location_match_status"].astype(str) == "matched_osm"]
    retained_directional = matched[
        matched["directed_access_status"].astype(str).isin(["entrance_and_exit", "opposite_carriageway_only"])
    ]
    return {
        "n_site_audit_rows": int(len(site)),
        "n_matched_osm": int(len(matched)),
        "n_retained_directional_candidates": int(len(retained_directional)),
        "n_investment_sites": 9,
        "reconciliation": (
            "10 CSV rows = 5 ADM facilities × 2 travel directions; "
            "19 inventory → 11 OSM-matched → 9 access-qualified investments "
            "(excludes unmatched Marrakech/Oum Rbii, Berrechid opposite-only, Oujda-related ODs)."
        ),
        "unmatched_rows": site[site["location_match_status"].astype(str) == "unmatched"][
            ["official_name", "evidence"]
        ].to_dict(orient="records"),
        "opposite_carriageway_only": site[
            site["directed_access_status"].astype(str) == "opposite_carriageway_only"
        ][["official_name", "evidence"]].to_dict(orient="records"),
    }


def _service_road_count_on_facility_edges(
    merged: dict[tuple[int, int], set[str]],
    idx: dict[tuple[int, int], list[pd.Series]],
) -> int:
    n = 0
    for uv, labels in merged.items():
        if not any(x.startswith("facility_") for x in labels):
            continue
        for row in idx.get(uv, []):
            if str(row.highway) == "service":
                n += 1
    return n


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--enrich-osm-tags",
        action="store_true",
        help="One-time pyrosm read to recover raw OSM tags for focused osm_way_id set (cached).",
    )
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    if not EXEC_AUDIT.exists():
        raise SystemExit(f"Missing executed route audit: {EXEC_AUDIT}")

    audit = pd.read_csv(EXEC_AUDIT)
    dg = json.loads(DECISION_GRAPH.read_text(encoding="utf-8"))
    by_arc = {a["arc_id"]: a for a in dg["arcs"]}
    idx = _load_edges_index(EXPANDED_EDGES)
    site = pd.read_csv(SITE_AUDIT)

    executed = _expand_executed_micro_pairs(audit, by_arc, idx)
    facility = _parse_site_edge_specs(site)
    merged = _merge_sources(executed, facility)

    # Provisional rows to learn way ids
    pre = _build_audit_rows(merged, idx, {})
    way_ids = {str(w) for w in pre["osm_way_id"].dropna().astype(str) if str(w).isdigit()}

    way_tags: dict[str, dict[str, str]] = {}
    tag_cache = OUT / "P2_3_osm_way_tags_focus_cache.json"
    if args.enrich_osm_tags and PBF.exists():
        way_tags = _load_way_tags_from_pbf(way_ids, tag_cache)
    focus = _build_audit_rows(merged, idx, way_tags)

    out_csv = OUT / "hgv_executed_edge_audit.csv"
    focus.to_csv(out_csv, index=False, lineterminator="\n")
    focus.to_csv(TAB / "D-T_hgv_executed_edge_audit.csv", index=False, lineterminator="\n")

    counts = focus["hgv_evidence_class"].value_counts().to_dict()
    n_exec = int(focus["scope_executed_route"].sum())
    n_fac = int(focus["scope_facility_access"].sum())
    site_info = _site_reconciliation(site)
    n_service_facility = _service_road_count_on_facility_edges(merged, idx)

    summary = {
        "task": "P2.3",
        "n_micro_edges_audited": int(len(focus)),
        "n_unique_osm_way_ids": int(focus["osm_way_id"].nunique()),
        "n_executed_scope_rows": n_exec,
        "n_facility_scope_rows": n_fac,
        "n_unique_executed_uv_pairs": len(executed),
        "n_unique_facility_uv_pairs": len(facility),
        "class_counts": counts,
        "research_gcm_kg": RESEARCH_GCM_KG,
        "processed_tags_available": ["hgv_tag", "access", "goods_tag", "hgv_access"],
        "extended_tags_policy": (
            "maxweight/maxheight/turn/conditional require raw OSM; "
            "use --enrich-osm-tags for pyrosm tags column on focused ways."
        ),
        "raw_osm_tag_enrichment": bool(way_tags),
        "zero_service_road_edges_on_facility_entrance_exit_paths": n_service_facility == 0,
        "n_service_highway_rows_on_facility_paths": n_service_facility,
        "facility_disclaimer": "hypothetical chargers; OSM topology ≠ legal truck certification",
        "length_metric_note": (
            "Directed motorway/link km ≠ ADM route-km; not centerline certification."
        ),
        **site_info,
    }
    (OUT / "P2_3_hgv_access_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    notes = [
        "# P2.3 HGV / executed-edge and facility access audit",
        "",
        f"- Micro-edges audited: **{len(focus)}** (union of principal executed routes + 9 directional sites).",
        f"- Unique OSM ways: **{focus['osm_way_id'].nunique()}** (not full 58k motorway extract).",
        f"- Class counts: `{counts}`.",
        "",
        "## Site inventory reconciliation",
        "",
        f"- {site_info['reconciliation']}",
        f"- Site CSV rows: **{site_info['n_site_audit_rows']}**; retained directional candidates: **{site_info['n_retained_directional_candidates']}**.",
        "- Unmatched: Marrakech and Oum Rbii tokens (both directions); Berrechid **opposite_carriageway_only**.",
        "- **Do not infer legal HGV access from missing tags.**",
        "",
        "## Facility / service topology",
        "",
        f"- Service-highway rows on audited entrance/exit paths: **{n_service_facility}** "
        "(routing graph facility construction uses motorway/link probes; not legal parking/grid certification).",
        "- Entrance/exit strings in `reports/site_access_audit.csv` establish directed OSM topology only.",
        "",
        "## Executed routes",
        "",
        f"- Joined `executed_arc_geometry_audit.csv` arc/parent IDs → decision-graph `osm_edge_pairs` "
        f"on expanded `multiroute/edges.csv` (**{len(executed)}** unique directed micro pairs).",
        "- Split macro arcs without decision-graph rows use parent window at `macro_s0_m` and trace length.",
        "",
        "## Opposite-direction terminals",
        "",
        "- Forward/reverse ODs use distinct terminal connectors; access audit does not attribute reverse-route "
        "energy or feasibility gaps to direction alone.",
        "",
        "## Raw tag recovery",
        "",
        f"- Pyrosm enrichment run: **{bool(way_tags)}** "
        f"({'cache `P2_3_osm_way_tags_focus_cache.json`' if way_tags else 'pass `--enrich-osm-tags` to extract raw tags column'}).",
    ]
    (OUT / "P2_3_hgv_access_notes.md").write_text(
        "\n".join(notes) + "\n", encoding="utf-8", newline="\n"
    )
    print("Wrote", out_csv, "edges", len(focus), "classes", counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())