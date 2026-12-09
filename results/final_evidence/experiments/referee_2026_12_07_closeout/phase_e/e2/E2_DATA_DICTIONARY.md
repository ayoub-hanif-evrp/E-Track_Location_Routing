# E2 data dictionary (principal figures and compact tables)

Generated: 2026-12-09T14:46:52Z

## Figure group remap (closeout)

| Group | Scientific content | Authoritative sources |
|---|---|---|
| D1–D5 | Dataset geography/pipeline/access/terrain/quality | `figures/dataset/D-Figure*` |
| R1 | Infrastructure ladder; 14-OD denominators; legacy_round panel | R-T37b |
| R2 | Volvo matched Settat vs Benguerir; unlock/loss | R-T02b Step8 + D1/D3 floor pointer |
| R3 | Operational profiles | R-Figure5 casa_marrakech profile |
| R4 | Payload/SOC envelope | R-Figure14 |
| R5 | Operating margins (pp/kWh) | R-T44 |
| **R6 NEW** | Agadir terrain mechanism | Phase C1 segments + grade summary |
| **R7 NEW** | Matched terrain robustness | Phase C4 matched CSVs |
| **R8 NEW** | Mathematical verification | Phase B1/B2/B3 |
| R9 | Physical sensitivity | R-Figure12 (+ refrigeration/physics panels) |

Old Step9 assignments of R6=triptych / R7=HOS / R8=charging are **not** substitutes for NEW R6–R8.

## Units and denominators

- Coverage denominators: distinct OD count from panel rows (typically 14 headline ODs), not national freight.
- Reserve margins: fraction; percentage points = 100 × fraction; kWh = fraction × usable capacity.
- Init policy: production default `legacy_round`; figures showing Volvo 50% under floor must label `conservative_floor_q` / E_init=236.
- Energy-only SKIPPED ≠ False.

## Compact tables under `phase_e/e2/tables/`

| File | Content |
|---|---|
| `E2_coverage_compact.csv` | Dynamic recount metrics from E1 |
| `E2_provenance_panel.csv` | Panel provenance / init policy |
| `E2_R6_agadir_mechanism_compact.csv` | First-violation markers by terrain |
| `E2_R7_matched_terrain_compact.csv` | MA30/MA90 and three-profile counts |
| `E2_R8_math_verification_compact.csv` | Oracle + certification counts |

## Group status snapshot

| Group | Status | Path | Note |
|---|---|---|---|
| D1 | reused | `figures/dataset/D-Figure1_study_area.png` | regen_failed_keep_existing:script_failed:1:ams\Python\Python312\Lib\site-packages\pandas\io\parsers\readers.py", line 1907, in _make_engine
    self.handles = get_handle(
                   ^^^^^^^^^^^
  File "C:\Users\AYOUB\AppData\Local\Programs\Python\Python312\Lib\site-packages\pandas\io\common.py", line 930, in get_handle
    handle = open(
             ^^^^^
FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\AYOUB\\OneDrive - EMSI\\Bureau\\PHD_WORK\\E-Track_Location_Routing\\data\\processed\\multiroute\\nodes.csv'
 |
| D2 | reused | `figures/dataset/D-Figure2_graph_reduction.png` | source_newer_than_png; existing figure retained (no safe regenerator) |
| D3 | reused | `figures/dataset/D-Figure4_directional_candidates.png` | source_newer_than_png; existing figure retained (no safe regenerator) |
| D4 | regenerated | `figures/dataset/D-Figure5_elevation_profiles.png` | regenerated |
| D5 | reused | `figures/dataset/D-Figure6_dataset_descriptive_stats.png` | reused_current |
| R1 | reused | `figures/results/R-Figure1_infrastructure_coverage_step9.png` | reused_current |
| R2 | reused | `figures/results/R-Figure2_volvo_settat_benguerir_matched_step9.png` | reused_current |
| R3 | reused | `figures/results/R-Figure5_casa_marrakech_operational_profile.png` | reused_current |
| R4 | reused | `figures/results/R-Figure14_payload_envelope_heatmap.png` | source_newer_than_png; existing figure retained (no safe regenerator) |
| R5 | reused | `figures/results/R-Figure5_operating_margins_step9.png` | reused_current |
| R6 | regenerated | `figures/results/R-Figure6_agadir_terrain_mechanism_closeout.png` | regenerated |
| R7 | regenerated | `figures/results/R-Figure7_matched_terrain_robustness_closeout.png` | regenerated |
| R8 | regenerated | `figures/results/R-Figure8_mathematical_verification_closeout.png` | regenerated |
| R9 | reused | `figures/results/R-Figure12_charging_constant_vs_taper.png` | reused_current |

