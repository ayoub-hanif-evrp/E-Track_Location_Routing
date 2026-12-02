# P2.3 HGV / executed-edge and facility access audit

- Micro-edges audited: **13251** (union of principal executed routes + 9 directional sites).
- Unique OSM ways: **473** (not full 58k motorway extract).
- Class counts: `{'unknown_missing': 13251}`.

## Site inventory reconciliation

- 10 CSV rows = 5 ADM facilities × 2 travel directions; 19 inventory → 11 OSM-matched → 9 access-qualified investments (excludes unmatched Marrakech/Oum Rbii, Berrechid opposite-only, Oujda-related ODs).
- Site CSV rows: **10**; retained directional candidates: **6**.
- Unmatched: Marrakech and Oum Rbii tokens (both directions); Berrechid **opposite_carriageway_only**.
- **Do not infer legal HGV access from missing tags.**

## Facility / service topology

- Service-highway rows on audited entrance/exit paths: **0** (routing graph facility construction uses motorway/link probes; not legal parking/grid certification).
- Entrance/exit strings in `reports/site_access_audit.csv` establish directed OSM topology only.

## Executed routes

- Joined `executed_arc_geometry_audit.csv` arc/parent IDs → decision-graph `osm_edge_pairs` on expanded `multiroute/edges.csv` (**13241** unique directed micro pairs).
- Split macro arcs without decision-graph rows use parent window at `macro_s0_m` and trace length.

## Opposite-direction terminals

- Forward/reverse ODs use distinct terminal connectors; access audit does not attribute reverse-route energy or feasibility gaps to direction alone.

## Raw tag recovery

- Pyrosm enrichment run: **True** (cache `P2_3_osm_way_tags_focus_cache.json`).
