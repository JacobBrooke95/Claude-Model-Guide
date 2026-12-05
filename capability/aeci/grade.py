#!/usr/bin/env python3
"""Grade the frozen AECI predictions (history/predictions_*_aeci-v*.json, status 'open').

Inputs you add when a value is published:
  data/resolutions.csv   prediction_id, fit_id, model, value, source, published
                         (fit_id 'post' = the 2026-12-04 post's scale; anything else needs the fit's
                         overlap rows in data/new_fits.csv so it can be mapped)
  data/new_fits.csv      fit_id, model, value  (every value the new fit prints for models that are
                         also in the post: the overlap used for the affine map)

Outputs: scorecard.csv (appended; one row per prediction, never re-graded), and 'expired' rows
for predictions past their expiry with no resolution.

    python3 capability/aeci/grade.py [--today YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from aecimodel.common import DATA, HIST  # noqa: E402

SCORECARD = HERE / "scorecard.csv"
FIELDS = ["prediction_id", "model_version", "issued", "status", "graded_on", "fit_id", "observed", "mapped",
          "mapping_sd", "map_n", "median", "lo80", "hi80", "crps", "pit", "in50", "in80", "in95", "source"]
QK = [("lo95", 0.025), ("lo80", 0.10), ("lo50", 0.25), ("median", 0.5), ("hi50", 0.75), ("hi80", 0.90),
      ("hi95", 0.975)]
MIN_OVERLAP = 4
MAX_OVERLAP = 6


def post_values():
    import pandas as pd
    m = pd.read_csv(DATA / "models.csv")
    return {r["name"]: (float(r["aeci"]), float(r["t_internal"])) for _, r in m.iterrows()}


def map_to_post(new_fit: dict, post: dict | None = None):
    """Affine map new-fit -> post scale over shared models (the most recent MAX_OVERLAP by internal
    date). Returns (a, b, resid_sd, n). Needs at least MIN_OVERLAP shared models."""
    post = post or post_values()
    common = sorted((k for k in new_fit if k in post), key=lambda k: post[k][1])[-MAX_OVERLAP:]
    if len(common) < MIN_OVERLAP:
        raise ValueError(f"only {len(common)} shared models with the post; need {MIN_OVERLAP}")
    x = np.array([new_fit[k] for k in common])
    y = np.array([post[k][0] for k in common])
    b, a = np.polyfit(x, y, 1)
    res = y - (a + b * x)
    sd = float(np.sqrt((res ** 2).sum() / max(len(x) - 2, 1)))
    return float(a), float(b), sd, len(common)


def quantile_samples(p: dict, n=4000, rng=None):
    """Samples from the piecewise-linear quantile function through the stored quantiles, with
    linear tails beyond 2.5% / 97.5% (slope of the outer segment)."""
    ps = np.array([q for _, q in QK])
    vs = np.array([p[k] for k, _ in QK], float)
    u = (np.arange(n) + 0.5) / n
    out = np.interp(u, ps, vs)
    lo, hi = u < ps[0], u > ps[-1]
    out[lo] = vs[0] - (ps[0] - u[lo]) * (vs[1] - vs[0]) / (ps[1] - ps[0])
    out[hi] = vs[-1] + (u[hi] - ps[-1]) * (vs[-1] - vs[-2]) / (ps[-1] - ps[-2])
    return out


def crps(samples, y):
    x = np.sort(samples)
    n = len(x)
    i = np.arange(1, n + 1)
    return float(np.mean(np.abs(x - y)) - np.sum((2 * i - n - 1) * x) / n ** 2)


def score(p: dict, y: float, map_sd: float = 0.0, seed=0):
    s = quantile_samples(p)
    if map_sd > 0:
        s = s + np.random.default_rng(seed).standard_normal(len(s)) * map_sd
    q = lambda a: float(np.quantile(s, a))
    return dict(crps=round(crps(s, y), 3), pit=round(float((s <= y).mean()), 3),
                in50=int(q(0.25) <= y <= q(0.75)), in80=int(q(0.10) <= y <= q(0.90)),
                in95=int(q(0.025) <= y <= q(0.975)))


def read_csv(p):
    if not p.exists():
        return []
    with p.open() as f:
        return list(csv.DictReader(f))


def grade(today: dt.date, hist=HIST, data=DATA, scorecard=SCORECARD, write=True):
    done = {r["prediction_id"] + "|" + r["model_version"] for r in read_csv(scorecard)}
    res = {r["prediction_id"]: r for r in read_csv(data / "resolutions.csv")}
    fits = {}
    for r in read_csv(data / "new_fits.csv"):
        fits.setdefault(r["fit_id"], {})[r["model"]] = float(r["value"])
    post = post_values()
    rows = []
    for pf in sorted(hist.glob("predictions_*_aeci-v*.json")):
        d = json.loads(pf.read_text())
        if d.get("status") != "open":
            continue
        for p in d["predictions"]:
            key = p["id"] + "|" + d["model_version"]
            if key in done:
                continue
            base = dict(prediction_id=p["id"], model_version=d["model_version"], issued=d["issued"],
                        graded_on=str(today), median=p["median"], lo80=p["lo80"], hi80=p["hi80"])
            r = res.get(p["id"])
            if r:
                y = float(r["value"])
                if r["fit_id"] == "post":
                    a, b, sd, n = 0.0, 1.0, 0.0, 0
                else:
                    a, b, sd, n = map_to_post(fits[r["fit_id"]], post)
                ym = a + b * y
                rows.append(base | dict(status="resolved", fit_id=r["fit_id"], observed=y, mapped=round(ym, 2),
                                        mapping_sd=round(sd, 3), map_n=n, source=r.get("source", ""))
                            | score(p, ym, sd))
            elif today > dt.date.fromisoformat(p["expires"]):
                rows.append(base | dict(status="expired", source="no published value by expiry"))
    if write and rows:
        new = not scorecard.exists()
        with scorecard.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in FIELDS})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=str(dt.date.today()))
    a = ap.parse_args()
    rows = grade(dt.date.fromisoformat(a.today))
    print(f"graded {len(rows)} prediction(s)")
    for r in rows:
        print(r["prediction_id"], r["status"], r.get("mapped", ""), r.get("crps", ""))


if __name__ == "__main__":
    main()
