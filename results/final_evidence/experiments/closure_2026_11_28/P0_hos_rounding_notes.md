# P0.1 — HOS rounding correction

Implemented hos_step_limits_from_minutes: floor(270/ts), ceil(45/ts), floor(540/ts).
Aligned wait_max_steps bootstrap in 
un_final_operational_correction.py.
Regression tests: 	ests/unit/test_hos_step_rounding.py (ts=1,2,3,4,5,7).

Historical 
ound policy results remain labeled historical and are not deleted.
