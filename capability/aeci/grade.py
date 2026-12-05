#!/usr/bin/env python3
"""Grade the frozen AECI predictions (history/predictions_*_aeci-v*.json, status 'open').

Inputs you add when values are published:
  data/resolutions.csv   prediction_id, fit_id, model, value, source, published
                         One row per resolving model. A frontier prediction takes several rows (one
                         per model released by the date, each from its own fit); the maximum of the
                         mapped values resolves it. fit_id 'post' = the 2026-12-04 post's scale.
  data/new_fits.csv      fit_id, model, value: EVERY value the new fit prints (not a chosen subset);
                         the map uses every model it shares with the post.

Mapping a later fit onto the post's scale (all shared models, nothing chosen by hand):
  4 or more shared  affine least squares; sd = residual sd
  1 to 3 shared     anchor on the shared models, distances divided by STRETCH_PRIOR (1.15: later refits
                    have stretched the recent top, so a plain shift would err one way);
                    sd = sqrt(spread^2 + (STRETCH_SD x distance)^2 + 1)
  none              unmappable: the prediction stays open (and expires at its expiry date)

Outputs: scorecard.csv (appended; one row per prediction, never re-graded), 'expired' rows for
predictions past expiry without a resolution. A problem with one prediction is reported and
skipped; it never aborts the run.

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
FIELDS = ["prediction_id", "model_version", "issued", "status", "graded_on", "fit_id", "resolving_model", "observed",
          "mapped", "mapping_sd", "map_n", "map_method", "median", "lo80", "hi80", "crps", "pit", "in50", "in80",
          "in95", "source"]
QK = [("lo95", 0.025), ("lo80", 0.10), ("lo50", 0.25), ("median", 0.5), ("hi50", 0.75), ("hi80", 0.90),
      ("hi95", 0.975)]
MIN_AFFINE = 4
STRETCH_SD = 0.25     # sd of the slope of a refit relative to the post (observed stretches 1.06 to 1.9)
STRETCH_PRIOR = 1.15  # v3.1: a later refit is expected to stretch the recent top relative to the post (observed
                      # 1.06 for Nov 6 -> post, 1.2-1.9 card to card), so the low-overlap map divides distances
                      # from the shared models by this instead of assuming no stretch (one-sided error otherwise)


class Unmappable(ValueError):
    pass


def post_values():
    import pandas as pd
    m = pd.read_csv(DATA / "models.csv")
    return {r["name"]: (float(r["aeci"]), float(r["t_internal"])) for _, r in m.iterrows()}


def map_to_post(new_fit: dict, post: dict | None = None, value: float | None = None):
    """Map a later fit onto the post's scale using EVERY model the fit shares with the post.
    Returns (a, b, sd, n, method); sd may depend on `value` for the shift fallback."""
    post = post or post_values()
    common = [k for k in new_fit if k in post]
    if not common:
        raise Unmappable("the fit shares no model with the post")
    x = np.array([new_fit[k] for k in common])
    y = np.array([post[k][0] for k in common])
    if len(common) >= MIN_AFFINE:
        b, a = np.polyfit(x, y, 1)
        res = y - (a + b * x)
        sd = float(np.sqrt((res ** 2).sum() / max(len(x) - 2, 1)))
        return float(a), float(b), sd, len(common), "affine"
    # 1-3 shared models: anchor on their mean, compress distances by the expected stretch
    b = 1.0 / STRETCH_PRIOR
    a = float(np.mean(y) - b * np.mean(x))
    spread = float(np.std(y - (a + b * x))) if len(common) > 1 else 0.0
    dist = 0.0 if value is None else float(np.min(np.abs(x - value)))
    sd = float(np.sqrt(spread ** 2 + (STRETCH_SD * dist) ** 2 + 1.0))
    return a, b, sd, len(common), "anchor + stretch prior"


def quantile_samples(p: dict, n=4000):
    """Samples from the piecewise-linear quantile function through the stored quantiles, with
    linear tails beyond 2.5% / 97.5%."""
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


def resolve(rows, fits, post):
    """Map every resolution row of one prediction and return the one with the highest mapped value
    (a single row for a model; one row per released model for a frontier prediction)."""
    best = None
    for r in rows:
        y = float(r["value"])
        if r["fit_id"] == "post":
            a, b, sd, n, method = 0.0, 1.0, 0.0, 0, "post scale"
        else:
            if r["fit_id"] not in fits:
                raise Unmappable(f"fit {r['fit_id']} has no rows in new_fits.csv")
            a, b, sd, n, method = map_to_post(fits[r["fit_id"]], post, value=y)
        ym = a + b * y
        if best is None or ym > best["mapped"]:
            best = dict(fit_id=r["fit_id"], resolving_model=r.get("model", ""), observed=y, mapped=round(ym, 2),
                        mapping_sd=round(sd, 3), map_n=n, map_method=method, source=r.get("source", ""))
    return best


def grade(today: dt.date, hist=HIST, data=DATA, scorecard=SCORECARD, write=True, log=print):
    done = {r["prediction_id"] + "|" + r["model_version"] for r in read_csv(scorecard)}
    res = {}
    for r in read_csv(data / "resolutions.csv"):
        res.setdefault(r["prediction_id"], []).append(r)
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
            expired = today > dt.date.fromisoformat(p["expires"])
            try:
                if p["id"] in res:
                    best = resolve(res[p["id"]], fits, post)
                    rows.append(base | dict(status="resolved") | best | score(p, best["mapped"], best["mapping_sd"]))
                    continue
            except Unmappable as e:
                log(f"{p['id']}: not resolvable yet ({e})")
            except Exception as e:  # never abort the run for one prediction
                log(f"{p['id']}: skipped ({type(e).__name__}: {e})")
                continue
            if expired:
                rows.append(base | dict(status="expired", source="no mappable published value by expiry"))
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
