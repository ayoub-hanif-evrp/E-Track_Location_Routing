# P1.1 HGV / facility access audit

- Edges audited: **58157** (candidate entrances/exits + multiroute ways).
- Class counts: `{'unknown_missing': 58140, 'other_or_conflicting': 17}`.
- Site audit source: `reports/site_access_audit.csv` (9 directional candidates).
- **Do not infer legal HGV access from missing tags.**
- Entrance/exit connectivity establishes directed OSM topology only.
- Reduced optimization graph remains the actual search scope.
