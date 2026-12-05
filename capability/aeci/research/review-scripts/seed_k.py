import sys, numpy as np
sys.path.insert(0, sys.argv[1])
from aecimodel import data as dl, backtest as bt
from aecimodel.candidates import all_candidates, ENS_MEMBERS
D = dl.load_all(); m = D["models"]
t, y, l = bt.series_points(m, "internal")
c = {k: v for k, v in all_candidates().items() if k in ENS_MEMBERS}
for seed in (1, 2, 3):
    df, S = bt.run_series(t, y, l, np.random.default_rng(seed), candidates=c, n=2000)
    cal = bt.calibration(df, "ens", horizons=[12], samples=S).iloc[0]
    print(seed, {k: round(float(cal[k]), 3) for k in ("crps_raw","k_coverage","crps_with_k_coverage","k_crps","crps_with_k_crps","k_crps_first_half","crps_second_half_raw","crps_second_half_with_k_first")})
