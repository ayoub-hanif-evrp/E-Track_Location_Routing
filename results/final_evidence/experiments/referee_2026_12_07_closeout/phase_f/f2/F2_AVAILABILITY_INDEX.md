# F2 — Software and data availability index

| Resource | Location | Notes |
|----------|----------|-------|
| Source code | GitHub `ayoub-hanif-evrp/E-Track_Location_Routing` | Public repo; final SHA in F3/F5 |
| Dependency lock | `requirements-lock.txt` | Use with Python 3.12 CI image |
| Graph archive pin | `data/metadata/multiroute_graph_archive_pin.json` | SHA-256 verified members |
| Graph release asset | `multiroute-graph-v2` / `multiroute_graph.zip` | ODbL-derived; not redistributed beyond pin |
| Release manifest | `results/final_evidence/manifests/release_manifest_sha256.json` | Generated after commits; verify read-only |
| Evidence closeout | `results/final_evidence/experiments/referee_2026_12_07_closeout/` | Phases A–F |
| Claim ledger | `results/final_evidence/FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv` | F4 schema |
| Referee matrix | `results/final_evidence/FINAL_REFEREE_RESOLUTION_MATRIX.csv` | F4 |
| Technical report (current) | `phase_f/f4/F4_TECHNICAL_VALIDATION_CLOSEOUT.md` | Supersedes Step10 report for closeout |
| Figures | `results/final_evidence/figures/{dataset,results}/` | Incl. closeout R6–R8 |
| LICENSE / DOI / CITATION.cff | *(not modified)* | Pending researcher authorization |

## Estimated resources (from observed runs)

- Full GHA reproducibility: typically ~15–25 minutes on `ubuntu-latest` after graph restore.
- Local Windows unit suite (graph restored): order of tens of minutes depending on host.
- Graph archive ~23 MB compressed; expanded road tables tens of MB as pinned.
