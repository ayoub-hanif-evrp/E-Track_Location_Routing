# Numerical verification report (PV G6)

Reused R-T11, R-T14, D1, B2, HOS oracle. **0 new solver invocations.**

- Conservative Volvo 50% floor 236 kWh vs legacy 238 remains a sensitivity (D1: 18 solves, 1 served).
- q=1 vs q=2 is not a monotone feasibility refinement (R-T11 AC q=1 LIMIT).
- No unproved generic optimality. Baseline `optimality_proven_current=0/97`.
