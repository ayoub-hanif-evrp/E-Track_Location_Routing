# F2 — Release integrity and environment

## Pinned graph and members

- Pin: `data/metadata/multiroute_graph_archive_pin.json`
- Artifact: `multiroute-graph-v2` (`archive_sha256` recorded in pin)
- Restore URL: release asset `multiroute_graph.zip` under tag `multiroute-graph-v2`
- Local restore command:

```text
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --archive artifacts/multiroute_graph.zip
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --check-only
```

- GHA restore uses `--url` to the same release asset on `ubuntu-latest` (clean Linux checkout).

## Dependency / environment

- Lockfile: `requirements-lock.txt`
- Editable install: `pip install -e ".[dev,dem,extract]" --no-deps` (CI)
- Local F1 environment recorded in `phase_f/f1/F1_ENVIRONMENT.json` (Windows host); authoritative Linux env is GHA full-reproducibility.

## Licensing / attribution (no new license chosen)

- OSM-derived graph inherits **ODbL 1.0** obligations (stated in pin `licence`).
- Copernicus GLO-30 / ERA5 / third-party sources: see Phase D4 source ledger; permissions unavailable stay reported as limitations.
- **LICENSE / CITATION.cff / DOI:** not added or changed in this campaign (requires researcher authorization).

## Line endings / attributes

- `.gitattributes` retained for canonical LF on evidence text where configured.
- Release manifest generated from committed blobs via `generate_release_manifest.py`; verification is read-only (`verify_release_manifest.py --git`).

## Clean Linux checkout evidence

Local WSL/Docker unavailable. Phase F treats GitHub Actions `ubuntu-latest` full-reproducibility as the clean Linux checkout + pinned restore path. Exact SHA and run URLs recorded under `phase_f/f3/` after final push.

## Software / data availability index

See `F2_AVAILABILITY_INDEX.md`.
