# Final numerical validation and scientific results report

Baseline commit: `8b0cbf716cc342550299895d4da58889b8239d37`

## Strongest supported findings

1. Dataset headline counts independently verified.
2. eActros stressed infrastructure ladder reproduced: I0=9/14, I1=11/14, I2=12/14 (0 LIMIT).
3. Common 80% SOC raises eActros coverage (11/12/13); infrastructure gains partly SOC-dependent.
4. Volvo on eActros-selected sites: stressed 7/7/8 — Benguerir CA alone gives no Volvo gain.
5. Settat vs Benguerir: coverage tie at 11/14 after escalate; Benguerir 65 min vs Settat 120 min stationary.
6. `agadir_casa` failure under I2 is directional (Benguerir AC restores); `marrakech_agadir`@50% is SOC/energy.
7. DEM increases traction ~50–100 kWh on long corridors; refrigeration ~0.1% of traction+aux at 9°C tomato.

## Primary coverage table

vehicle_key   soc_scenario      infra_config_id  n_missions  ops_served  ops_frac  energy_served  n_optimal  n_infeasible  n_limit_reached  n_audit_failed                   installed
eactros_600 stressed_mixed              I0_none          14           9  0.642857              9          9             5                0               0                         NaN
eactros_600 stressed_mixed      I1_benguerir_ca          14          11  0.785714             11         11             3                0               0              y_benguerir_ca
eactros_600 stressed_mixed I2_benguerir_larache          14          12  0.857143             12         12             2                0               0 y_benguerir_ca,y_larache_rt
eactros_600  common_soc_80              I0_none          14          11  0.785714             11         11             3                0               0                         NaN
eactros_600  common_soc_80      I1_benguerir_ca          14          12  0.857143             12         12             2                0               0              y_benguerir_ca
eactros_600  common_soc_80 I2_benguerir_larache          14          13  0.928571             13         13             1                0               0 y_benguerir_ca,y_larache_rt
  volvo_475 stressed_mixed              I0_none          14           7  0.500000              7          7             7                0               0                         NaN
  volvo_475 stressed_mixed      I1_benguerir_ca          14           7  0.500000              7          7             7                0               0              y_benguerir_ca
  volvo_475 stressed_mixed I2_benguerir_larache          14           8  0.571429              8          8             6                0               0 y_benguerir_ca,y_larache_rt
  volvo_475  common_soc_80              I0_none          14           8  0.571429              9          8             6                0               0                         NaN
  volvo_475  common_soc_80      I1_benguerir_ca          14           9  0.642857             10          9             5                0               0              y_benguerir_ca
  volvo_475  common_soc_80 I2_benguerir_larache          14          10  0.714286             11         10             4                0               0 y_benguerir_ca,y_larache_rt

## Conditional findings

- q=1 can hit LIMIT (computational), not model infeasibility.
- Historical q=5 INF / q=2 OPT pattern not reproduced under current matched Agadir→Casa setups.
- Payload–SOC brackets are tested points only (no interpolated thresholds).

## Negative / unexpected

- Amskroud on Marrakech→Agadir union does not restore feasibility at 50% SOC.
- HGV tags unknown throughout expanded network.

## Limitations

- Constructed OD missions, not observed freight trips.
- Hypothetical chargers at ADM service areas.
- Single-duty HOS screen only (no multi-day Art.16).

## Most informative figures/tables

- R-Figure 1, 3; D-Figure 1, 3; R-T02, R-T04, R-T12, R-T09
