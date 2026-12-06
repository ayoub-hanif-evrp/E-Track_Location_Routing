# Dataset geographical and meteorological quality report (referee P1)

## Graph and length metrics

| Metric | Value | Definition |
|---|---|---|
| Expanded nodes | 391,653 | Original expanded network |
| Expanded directed edges | 397,255 | Original expanded directed edges |
| Reduced nodes / arcs | 198 / 293 | **Actual optimization scope** |
| Paths in union | 36 | Multiroute alternatives |
| ODs / headline | 18 / 14 | Inventory vs primary experimental set |
| Service areas initial / matched / candidates | 19 / 11 / 9 | Facility inventory stages |
| Directed motorway+link km | ~3,964 | **Not** ADM ~1,800 route-km; **not** centerline |

Source table: `tables/dataset/D-T_graph_count_inventory.csv`.

## Terminal anchors

Forward/reverse OD distances differ (e.g. Casa–Agadir ~445.62 vs ~429.15 km). Separate **terminal connector differences** from terrain and charger direction when interpreting reverse-route gaps. Causal attribution of *all* reverse differences to elevation alone is withdrawn unless a matched physical terminal pair is constructed.

## HGV / facility access

- Audit: `results/final_evidence/tables/dataset/D-T_hgv_access_edge_audit.csv` + `reports/site_access_audit.csv`. (The per-experiment copy `hgv_access_edge_audit.csv` in this folder was a byte-identical duplicate and was removed.)
- Dominant evidence class: **unknown_missing** tags.
- **Missing tags ≠ legal HGV permission.**
- Zero service-road edges in original facility-access construction; entrance/exit paths establish directed OSM topology only.
- Facilities are **hypothetical chargers**, not verified commercial stations, parking bays or grid connections.
- Several ADM tokens unmatched (Marrakech, Oum Rbii); Berrechid east opposite-carriageway-only.

## Weather

- Pilot: 3 sampling locations × cool/warm dates (2025-01-15 / 2025-07-15).
- Disposition: **sparse pilot**, not national weather validation (`P1_2_weather_disposition.md`).
- Expanded ERA5 acquisition deferred; no invented observations.

## DEM / terrain

- Copernicus GLO-30 DSM (~30 m), not surveyed road grade.
- Steep short-arc example retained (23% / 2.61 m).
- Processed DEM = sensitivity representation; DEM-vs-flat mechanism evidence in `R-T09*` / R-Fig9b.
- No global grade clipping adopted as baseline correction.

## Licensing / provenance

Preserve raw geography artifacts, processing hashes and licensing statements with the processed graph/DEM/weather caches. Unknowns remain labeled unknown.
