"""Round-2 checks on aeci-v2: were the round-1 findings fixed, and is anything new broken?

    python3 capability/aeci/research/review-scripts/review_v2_checks.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from aecimodel import structural  # noqa: E402
from aecimodel.data import load_all  # noqa: E402
from aecimodel import mapping  # noqa: E402

out = json.loads((HERE / "output" / "aeci_forecast.json").read_text())
f = pd.read_csv(HERE / "output" / "backtest_folds.csv", parse_dates=["origin", "target_date"])

print("== R1 calibration: v2 factor improves the primary metric in-sample and on the second half?")
for r in out["backtest"]["calibration"]["internal"]:
    print(r["h"], "trigger", r["apply"], "k_cov", r["k_coverage"], "k_crps", r["k_crps"],
          "crps raw/cov-k/crps-k %.2f/%.2f/%.2f" % (r["crps_raw"], r["crps_with_k_coverage"], r["crps_with_k_crps"]),
          "| 2nd half raw %.2f, with first-half k %.2f" % (r.get("crps_second_half_raw", np.nan),
                                                           r.get("crps_second_half_with_k_first", np.nan)))

print("\n== R2 gap never negative")
print(min(r["lo95"] for r in out["fan"]["gap"]))

print("\n== R3 offset pool without the no-thinking configuration")
D = load_all()
fp = mapping.family_points(D["models"], D["eci"], D["fits"])
offs, sds = structural.offset_pool(fp, "opus")
print(sorted(np.round(offs, 2)))

print("\n== R4 Sonnet freeze: next Sonnet median vs Opus; P(above released frontier)")
for k, v in out["next_release"].items():
    print(k, v["aeci"]["median"], v["aeci"]["lo80"], v["aeci"]["hi80"], v["p_above_released_frontier"])

print("\n== R5 saturation test (capped logistic) vs free logistic, primary metric")
pm = {r["model"]: r["crps"] for r in out["backtest"]["primary_metric"]["internal"]}
print({k: pm[k] for k in ("logistic", "logistic_cap", "ens", "twoline")})

print("\n== R6 structural released (cadence) vs released-only ensemble, pooled paired CRPS")
for r in out["backtest"]["paired"]["structural_released"]:
    if r["h"] == "pooled":
        print(r["model"], round(r["mean"], 3), round(r["lo90"], 3), round(r["hi90"], 3))
pmr = {r["model"]: r["crps"] for r in out["backtest"]["primary_metric"]["released"]}
print("primary released:", {k: round(pmr[k], 3) for k in ("ens", "structural_cadence", "structural_dates_given")})

print("\n== R7 next-release backtest by lead")
for r in out["backtest"]["next_release_summary"]:
    print(r)

print("\n== R8 v1 predictions superseded, v2 frozen and consistent")
for p in sorted((HERE / "history").glob("predictions_*.json")):
    print(p.name, json.loads(p.read_text())["status"])

print("\n== R9 reproducibility: run.py --check --rerun")
r = subprocess.run([sys.executable, str(HERE / "run.py"), "--check", "--rerun"], capture_output=True, text=True)
print(r.stdout.strip()[-400:])

print("\n== R10 Monte Carlo noise of the headline: medians with a different seed offset")
from aecimodel.candidates import Obs  # noqa: E402
from aecimodel.common import yr, AS_OF  # noqa: E402
m = D["models"]
ob = Obs(m.t_internal.values, m.aeci.values, yr(AS_OF), m.loss.values)
T = np.array([yr("2027-06-30"), yr("2027-12-31")])
for seed in (1, 2, 3):
    P = structural.internal_paths(ob, T, 8000, np.random.default_rng(seed))
    print(seed, np.round(np.median(P, axis=0), 2))
