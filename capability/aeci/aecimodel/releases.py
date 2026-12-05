"""Release-date sampler built on the site's release forecaster (forecast/output/forecast.json).

Days 0-179 come from the published daily cdf (with_signals). Later days are interpolated
through the published quantiles and 'by' dates beyond day 179 and continued with the last
segment's constant hazard. The Opus judgement overlay ('opus-pause-2026-12') is read from the
same file. Releases after the next one in a family are drawn from the forecaster's own cadence
model: lognormal gaps with the family's current median gap and the shared sigma.
"""
from __future__ import annotations

import datetime as dt

import numpy as np

from .common import REPO, load_json, to_date, yr

FC_PATH = REPO / "forecast" / "output" / "forecast.json"
TARGET = {"opus": "opus", "sonnet": "sonnet", "fable": "fable", "haiku": "haiku"}


def _cdf_from(t: dict, as_of: dt.date):
    c = np.asarray(t["cdf180"], float)
    days, vals = list(range(len(c))), list(c)
    extra = []
    for k, p in (("q10", 0.10), ("q25", 0.25), ("median", 0.5), ("q75", 0.75), ("q90", 0.90)):
        if k in t:
            dd = (to_date(t[k]) - as_of).days
            extra.append((dd, p))
    for ds, p in t.get("by", {}).items():
        extra.append(((to_date(ds) - as_of).days, float(p)))
    for dd, p in sorted(set(extra)):
        if dd > days[-1] and p > vals[-1]:
            days.append(dd)
            vals.append(p)
    # constant-hazard tail from the last segment (last 30 days of the cdf if no later quantile)
    d1, d0 = days[-1], (days[-2] if len(days) > 180 else days[-31])
    p1, p0 = vals[-1], vals[days.index(d0)]
    haz = max(np.log((1 - p0) / max(1 - p1, 1e-6)) / max(d1 - d0, 1), 1e-4)
    dd, p = d1, p1
    while p < 0.999 and dd < 3000:
        dd += 15
        p = 1 - (1 - p1) * np.exp(-haz * (dd - d1))
        days.append(dd)
        vals.append(min(p, 0.9995))
    return np.asarray(days, float), np.maximum.accumulate(np.asarray(vals, float))


class ReleaseModel:
    def __init__(self, path=FC_PATH):
        self.fc = load_json(path)
        self.as_of = to_date(self.fc["as_of"])
        self.cdf = {f: _cdf_from(self.fc["targets"][TARGET[f]]["with_signals"], self.as_of) for f in TARGET}
        ov = self.fc.get("overlays", {}).get("opus-pause-2026-12")
        self.overlay = None
        if ov and ov.get("status") == "active":
            self.cdf["opus_overlay"] = _cdf_from(ov["curve"], self.as_of)
            self.overlay = ov
        self.sigma = float(self.fc["cadence_params"]["_shared"]["sigma"])
        self.median_gap = {f: float(self.fc["cadence_params"][TARGET[f]]["median_gap_now_days"]) for f in TARGET}

    def sample_next(self, key, n, rng):
        """Days after as_of of the next release (key: family or 'opus_overlay')."""
        days, cdf = self.cdf[key]
        u = rng.random(n) * cdf[-1]
        return np.interp(u, np.concatenate([[0.0], cdf]), np.concatenate([[0.0], days]))

    def sample_gaps(self, family, size, rng):
        return self.median_gap[family] * np.exp(self.sigma * rng.standard_normal(size))

    def t_as_of(self):
        return yr(self.as_of)

    def summary(self, key):
        t = self.overlay["curve"] if key == "opus_overlay" else self.fc["targets"][TARGET[key]]["with_signals"]
        out = {k: t[k] for k in ("q10", "q25", "median", "q75", "q90") if k in t}
        out["p_by_2026_12_31"] = round(float(t["by"]["2026-12-31"]), 3) if "by" in t and "2026-12-31" in t["by"] else None
        return out
