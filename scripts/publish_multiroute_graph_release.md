# Publish multiroute graph for CI (v2)

The pinned scientific archive is `artifacts/multiroute_graph.zip`
(SHA-256 `9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a`, 22,792,404 bytes).
Members: `build_manifest.json`, `road_edges.csv` (397,255 rows), `road_nodes.csv` (391,653 rows).
ODbL 1.0 (OSM-derived). Historical release `multiroute-graph-v1` is retained and must not be overwritten.

```powershell
python scripts/pack_multiroute_graph_artifact.py --write-pin

# Requires GitHub CLI authenticated to ayoub-hanif-evrp/E-Track_Location_Routing
gh release create multiroute-graph-v2 artifacts/multiroute_graph.zip `
  --title "Multiroute graph CSVs (pinned scientific members)" `
  --notes "Exact pinned members for CI restore. Retains historical multiroute-graph-v1. sha256 9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a"
```

Workflows read:
`https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/download/multiroute-graph-v2/multiroute_graph.zip`
