"""Scale drift between AECI fits (system cards and the post), and within-fit tests.

Every card refits the whole scale, so values from different fits are never pooled here.
Three things are measured:
  stretch      later fit regressed on an earlier fit over the models both contain
  increments   the same model-to-model increment as it appears in each fit
  one_step     within one fit, each frontier record predicted from the fit's earlier records
               (two-line rule); errors compared across fits on common targets
  realtime     each card's stated trend slope x time to the next frontier model, against the
               increment that model shows in every later fit containing both
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .data import CARD_FIT_ORDER

STATED_SLOPES = [
    # card (fit id), as-of internal frontier model in that fit, stated slope (AECI/yr), what
    ("opus4.8", "Mythos Preview", 13.6, "Opus 4.7 card: linear trend through Opus 4.6, n=8 (13.6/yr); the Opus 4.8 card leaves ratios unchanged"),
    ("opus5.5", "Opus 5.5", 22.2, "Opus 5.5 card: post-break slope 22.2/yr (break Sep 2025)"),
    ("fable5.2", "Fable 5.2", 28.7, "Fable 5.2 card: post-break slope 28.7/yr (break Oct 2025)"),
]


def _fit_table(fits: pd.DataFrame, fit: str) -> pd.DataFrame:
    return fits[fits.fit == fit].dropna(subset=["t_internal"]).drop_duplicates("model")


def stretch(fits: pd.DataFrame, min_common=3) -> pd.DataFrame:
    rows = []
    order = [f for f in CARD_FIT_ORDER if f in set(fits.fit)]
    for i, a in enumerate(order):
        A = fits[fits.fit == a].drop_duplicates("model").set_index("model").value
        for b in order[i + 1:]:
            B = fits[fits.fit == b].drop_duplicates("model").set_index("model").value
            common = A.index.intersection(B.index)
            if len(common) < min_common:
                continue
            x, y = A[common].values, B[common].values
            X = np.c_[np.ones_like(x), x]
            coef, *_ = np.linalg.lstsq(X, y, rcond=None)
            res = y - X @ coef
            sd = float(np.sqrt((res ** 2).sum() / max(len(x) - 2, 1))) if len(x) > 2 else np.nan
            rows.append(dict(earlier=a, later=b, n_common=len(common), models=", ".join(common),
                             mean_shift=float((y - x).mean()), slope=float(coef[1]), intercept=float(coef[0]),
                             resid_sd=sd, range_ratio=float(np.ptp(y) / np.ptp(x)) if np.ptp(x) > 0 else np.nan))
    return pd.DataFrame(rows)


def increments(fits: pd.DataFrame, pairs=(("Fable 5", "Opus 5"), ("Opus 5", "Fable 5.1"), ("Fable 5.1", "Opus 5.5"),
                                          ("Opus 5.5", "Fable 5.2"), ("Mythos Preview", "Fable 5"),
                                          ("Mythos Preview", "Opus 5.5"))) -> pd.DataFrame:
    rows = []
    for a, b in pairs:
        for f in [x for x in CARD_FIT_ORDER if x in set(fits.fit)]:
            T = fits[fits.fit == f].drop_duplicates("model").set_index("model").value
            if a in T.index and b in T.index:
                rows.append(dict(pair=f"{a} -> {b}", fit=f, increment=float(T[b] - T[a])))
    return pd.DataFrame(rows)


def one_step(fits: pd.DataFrame, min_prior=3) -> pd.DataFrame:
    rows = []
    for f in [x for x in CARD_FIT_ORDER if x in set(fits.fit)]:
        T = _fit_table(fits, f).sort_values(["t_internal", "value"])
        t, y, names = T.t_internal.values, T.value.values, T.model.values
        rec, m = [], -np.inf
        for i in range(len(y)):
            if y[i] > m:
                rec.append(i)
                m = y[i]
        for k in range(min_prior, len(rec)):
            i = rec[k]
            prior = rec[:k]
            tp, yp = t[prior], y[prior]
            w = tp >= t[i] - 1.0
            if w.sum() < 2:
                w[-2:] = True
            slope = np.polyfit(tp[w], yp[w], 1)[0]
            pred = yp[-1] + slope * (t[i] - tp[-1])
            rows.append(dict(fit=f, target=names[i], actual=float(y[i]), predicted=float(pred),
                             error=float(y[i] - pred), slope_used=float(slope), n_prior=len(prior)))
    return pd.DataFrame(rows)


def realtime(fits: pd.DataFrame, models: pd.DataFrame) -> pd.DataFrame:
    """Card-stated slope x time to the next frontier model vs that model's increment in later fits."""
    t_int = models.set_index("name").t_internal.to_dict()
    # frontier models in internal-date order (post's record set), used to find 'the next one'
    rec = models.sort_values("t_internal")
    rows = []
    for fit, base, slope, what in STATED_SLOPES:
        tb = t_int[base]
        later = rec[rec.t_internal > tb]
        later = later[later.aeci > models.set_index("name").aeci[base]]
        # every later frontier record within 120 days of the base (running maximum)
        nxts, mx = [], models.set_index("name").aeci[base]
        for _, r in later.iterrows():
            if r["aeci"] > mx and r["t_internal"] - tb <= 120 / 365:
                nxts.append(r["name"])
                mx = r["aeci"]
        for nxt in nxts:
            dt_ = t_int[nxt] - tb
            pred = slope * dt_
            for f in [x for x in CARD_FIT_ORDER if x in set(fits.fit)]:
                T = fits[fits.fit == f].drop_duplicates("model").set_index("model").value
                if base in T.index and nxt in T.index and CARD_FIT_ORDER.index(f) >= CARD_FIT_ORDER.index(fit):
                    rows.append(dict(card=fit, slope_stated=slope, base=base, next=nxt, days=round(dt_ * 365),
                                     predicted_increment=round(pred, 2), measured_in=f,
                                     actual_increment=round(float(T[nxt] - T[base]), 2),
                                     error=round(float(T[nxt] - T[base] - pred), 2), note=what))
    return pd.DataFrame(rows)


def run(fits: pd.DataFrame, models: pd.DataFrame) -> dict:
    st = stretch(fits)
    os_ = one_step(fits)
    common = None
    for f in ("opus5.5", "fable5.2", "post"):
        s = set(os_[os_.fit == f].target)
        common = s if common is None else common & s
    os_common = os_[os_.target.isin(common or set())]
    by_fit = os_common.groupby("fit").error.agg(lambda e: float(np.sqrt((e ** 2).mean()))).rename("rmse").reset_index()
    by_fit_all = os_.groupby("fit").agg(n=("error", "size"),
                                        rmse=("error", lambda e: float(np.sqrt((e ** 2).mean()))),
                                        bias=("error", "mean")).reset_index()
    return dict(stretch=st, increments=increments(fits), one_step=os_, one_step_common=os_common,
                one_step_common_rmse=by_fit, one_step_by_fit=by_fit_all, realtime=realtime(fits, models))
