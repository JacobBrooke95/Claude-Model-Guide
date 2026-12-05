"""Adversarial checks on aeci-v1 (review round 1). Recomputes claims from the committed folds
and output, without the pipeline's own summary code where possible.

    python3 capability/aeci/research/review-scripts/review_v1_checks.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import grade  # noqa: E402
from aecimodel import mapping  # noqa: E402
from aecimodel.data import load_all  # noqa: E402

pd.set_option("display.width", 200)
out = json.loads((HERE / "output" / "aeci_forecast.json").read_text())
f = pd.read_csv(HERE / "output" / "backtest_folds.csv", parse_dates=["origin", "target_date"])

print("== C1 recompute ens metrics from fold rows (internal)")
g = f[(f.series == "internal") & (f.model == "ens")]
for h, gg in g.groupby("h"):
    e = gg.y - gg["median"]
    print(h, len(gg), "distinct", gg.y.round(2).nunique(), "rmse %.2f bias %.2f crps %.2f cov80 %.2f" % (
        np.sqrt((e ** 2).mean()), e.mean(), gg.crps.mean(), ((gg.y >= gg.q100) & (gg.y <= gg.q900)).mean()))

print("\n== C2 leakage: stacking uses only resolved folds? (target_date < origin) - verified in code; "
      "here: do any fold rows have target_date > cutoff?")
print("max target", f.target_date.max())

print("\n== C3 12-month calibration: in-sample CRPS of ens after widening by k (quantile-interpolated samples)")
g12 = g[g.h == 12]
for k in (1.0, 1.5, 2.0, 3.0, 3.98):
    cr, cov = [], []
    for _, r in g12.iterrows():
        q = {kk: r[c] for kk, c in zip(["lo95", "lo80", "lo50", "median", "hi50", "hi80", "hi95"],
                                         ["q025", "q100", "q250", "q500", "q750", "q900", "q975"])}
        s = grade.quantile_samples(q)
        s = np.maximum(r["median"] + k * (s - r["median"]), r["f0"])
        cr.append(grade.crps(s, r.y))
        cov.append(np.quantile(s, 0.1) <= r.y <= np.quantile(s, 0.9))
    print(f"k={k:4.2f} crps {np.mean(cr):.2f} cov80 {np.mean(cov):.2f}")
print("12-month errors by origin:", g12[["origin", "y", "median"]].assign(err=g12.y - g12["median"]).round(1)
      .to_string(index=False))

print("\n== C4 live tails at end-2027 (internal, released)")
for key in ("internal", "internal_uncalibrated", "released"):
    r = [x for x in out["fan"][key] if x["date"] == "2027-12-31"][0]
    print(key, {k: r[k] for k in ("median", "lo80", "hi80", "hi95")})

print("\n== C5 gap below zero? (released above internal is impossible by definition)")
for r in out["fan"]["gap"]:
    if r["lo95"] < 0:
        print(r["date"], r["lo95"], r["lo80"])

print("\n== C6 offset pool for Opus/Fable: Opus 4.1 is the 'no thinking' configuration")
D = load_all()
fp = mapping.family_points(D["models"], D["eci"], D["fits"])
print(fp[fp.family.isin(["opus", "fable"]) & (fp.t_internal >= 2025)][["name", "value", "offset"]].to_string(index=False))

print("\n== C7 next releases: Sonnet median vs Opus median, and P(> released frontier)")
for k, v in out["next_release"].items():
    print(k, v["aeci"]["median"], v["p_above_released_frontier"], v["expected_date"]["median"])

print("\n== C8 next-release backtest: structural vs two-line, paired absolute errors by target (lead 1)")
nr = pd.read_csv(HERE / "output" / "backtest_next_release.csv")
for lead, gg in nr.groupby("lead_m"):
    d = gg.err_structural_median.abs() - gg.err_twoline.abs()
    rng = np.random.default_rng(0)
    bs = [d.values[rng.integers(0, len(d), len(d))].mean() for _ in range(4000)]
    print(lead, "n", len(d), "mean |e| diff %.2f  90%% [%.2f, %.2f]" % (d.mean(), *np.quantile(bs, [0.05, 0.95])))

print("\n== C9 logistic: does the fitted ceiling ever bind? live median end-2027 vs pw")
print([r for r in out["scenarios"]["live_candidate_medians"] if r["model"] in ("logistic", "pw", "ens", "loss")])

print("\n== C10 next-release backtest offsets use family_points built on the full data (hindsight mapping)?")
print("ECI mapping fitted on all released models from 2025 (incl. later ones): yes -> used in offsets for "
      "Sonnet/Haiku only; Opus/Fable offsets come from post values, internal frontier at internal date (known by then).")
