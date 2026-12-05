"""Self-check of aeci-v3 against the independent review (research/03-independent-review.md).

    python3 capability/aeci/research/review-scripts/selfcheck_v3.py [--rerun]
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from aecimodel import mapping, structural  # noqa: E402
from aecimodel.data import load_all  # noqa: E402

out = json.loads((HERE / "output" / "aeci_forecast.json").read_text())
D = load_all()
fp = mapping.family_points(D["models"], D["eci"], D["fits"])

print("B1 frontier offset pool:", np.round(structural.offset_pool(fp, "opus")[0], 2))
print("B1 sonnet offset pool:", np.round(structural.offset_pool(fp, "sonnet")[0], 2))
s55 = fp[fp.name == "Sonnet 5.5"].iloc[0]
print("B1 Sonnet 5.5 offset (lag-averaged) %.2f, lag sd %.2f, range %.2f-%.2f" % (
    s55.offset, s55.offset_lag_sd, s55.offset_lag_min, s55.offset_lag_max))
for k, v in out["next_release"].items():
    if k == "haiku":
        print("B1 haiku in headline:", v["in_headline"], "| offset", v["offset_below_internal_frontier"]["median"],
              "| predecessor", v["predecessor"]["model"], v["predecessor"]["aeci"])
    else:
        b = v["case_b"]["aeci"]
        print(f"B1 {k}: case a {v['case_a']['aeci']}; case b median {b['median']} 80% {b['lo80']}-{b['hi80']} "
              f"95% {b['lo95']}-{b['hi95']}; P(b > 179.4) {v['case_b']['p_above_released_frontier']}; "
              f"predecessor {v['predecessor']['model']}")

fi = {r["date"]: r for r in out["fan"]["internal"]}
fw = {r["date"]: r for r in out["fan"]["internal_widened_v2_reference"]}
print("M2 published end-2027 q10/q97.5:", fi["2027-12-31"]["lo80"], fi["2027-12-31"]["hi95"],
      "| v2 widened:", fw["2027-12-31"]["lo80"], fw["2027-12-31"]["hi95"], "| bias", out["fan"]["internal_bias_by_horizon_months"])

j = out["release_dates_joint"]
print("M3 P(any by Dec 31) model/pause:", j["p_any_release_by_2026_12_31"], "forecaster (independence):",
      j["forecaster_any_by_2026_12_31"])
for r in j["rho_sensitivity"]:
    print("M3 rho", r)
fr = {r["date"]: r for r in out["fan"]["released"]}
print("M3 released (mixture) end-2026 median", fr["2026-12-31"]["median"])
for r in out["backtest"]["paired"]["structural_released"]:
    print("M3 paired", r["model"], r["h"], round(r["mean"], 2), round(r["lo90"], 2), round(r["hi90"], 2))

ro = out["released_only_sensitivity"]
print("M4 slope", ro["trailing_12m_slope"], "| end-2027", ro["live_medians_published"]["2027-12-31"], "->",
      ro["live_medians_released_only"]["2027-12-31"])
for r in ro["twelve_month_folds"][-3:]:
    print("M4 12m fold", r)

print("MIN tested until", out["metadata"]["fan_tested_until"], "| display", out["display"]["main_chart_until"], out["display"]["cap"])
errs = [r for r in out["backtest"]["internal"] if r["model"] == "ens" and r["h"] == 12][0]
print("MIN ens 12m bias", errs["bias"])
for r in out["backtest"]["paired"]["internal"]:
    if r["model"] == "ens" and r["reference"] == "twoline":
        print("MIN ens - twoline", r["h"], round(r["mean"], 3), round(r["lo90"], 3), round(r["hi90"], 3), r.get("share_a_better"))
print("MIN Haiku 5.5 mapped", round(float(fp[fp.name == "Haiku 5.5"].value.iloc[0]), 2))

if "--rerun" in sys.argv:
    def h():
        m = hashlib.sha256()
        for p in sorted((HERE / "data").rglob("*")) + sorted((HERE / "output").rglob("*")):
            if p.is_file():
                m.update(p.read_bytes())
        return m.hexdigest()
    before = h()
    r = subprocess.run([sys.executable, str(HERE / "run.py"), "--check", "--rerun"], capture_output=True, text=True)
    print("MIN --check --rerun:", r.stdout.strip().splitlines()[-1], "| data/output unchanged:", before == h())
