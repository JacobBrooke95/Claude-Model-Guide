"""Mappings onto the post's scale, each tested by leave-one-out, with the error carried.

1. Card-overlap mapping ('anchor + stretch'): a model printed only in a card whose fit shares
   one model (the anchor) with the post. value_post = post(anchor) + b x (card(m) - card(anchor)),
   where b is the stretch from the closest full fit (the reference fit) to the post, fitted on
   the frontier models both contain. Error = leave-one-out error of the same construction on
   the reference fit, plus the uncertainty of b times the distance, plus the mismatch between
   the card's own anchor value and the reference fit's.
2. Public-ECI mapping: post AECI regressed on Epoch's public ECI (and time) over the released
   models both contain; forms compared by leave-one-out RMSE; used for Claude models that have
   no AECI anywhere (Sonnet 4, 4.6, 5; Haiku 3, 3.5, 4.5) and as a cross-check.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import dec_to_date, yr

CARD_ONLY = {
    # model: (card fit id, anchor model, reference fit id with >= 5 overlaps with the post)
    "Sonnet 5.5": ("sonnet5.5", "Opus 5.5", "opus5.5"),
    "Haiku 5.5": ("haiku5.5", "Opus 5.5", "fable5.2"),
}
FRONTIER_MIN = 160.0   # reference-fit models used for the stretch: the recent frontier only


def _fit_series(fits, fit):
    return fits[fits.fit == fit].drop_duplicates("model").set_index("model").value


def card_overlap(fits: pd.DataFrame) -> pd.DataFrame:
    post = _fit_series(fits, "post")
    rows = []
    for m, (card, anchor, ref) in CARD_ONLY.items():
        C, R = _fit_series(fits, card), _fit_series(fits, ref)
        common = [k for k in R.index.intersection(post.index) if R[k] >= FRONTIER_MIN]
        x, y = R[common].values, post[common].values
        X = np.c_[np.ones_like(x), x]
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ coef
        s2 = float((res ** 2).sum() / max(len(x) - 2, 1))
        se_b = float(np.sqrt(s2 / ((x - x.mean()) ** 2).sum()))
        b = float(coef[1])
        # leave-one-out of the anchor construction on the reference fit
        loo = []
        for k in common:
            if k == anchor:
                continue
            keep = [j for j in common if j != k]
            xk, yk = R[keep].values, post[keep].values
            bk = np.polyfit(xk, yk, 1)[0]
            pred = post[anchor] + bk * (R[k] - R[anchor])
            loo.append(dict(model=k, distance=float(R[k] - R[anchor]), error=float(post[k] - pred)))
        loo = pd.DataFrame(loo)
        loo_rmse = float(np.sqrt((loo.error ** 2).mean()))
        delta = float(C[m] - C[anchor])
        mismatch = abs(float(C[anchor] - R[anchor]))
        value = float(post[anchor] + b * delta)
        sd = float(np.sqrt(loo_rmse ** 2 + (delta * se_b) ** 2 + mismatch ** 2))
        # v3: the site's chain (data/benchmarks.json charts.aeci.converted_nov6): card -> Nov 6 fit by the
        # anchor's shift, then Nov 6 -> post by the piecewise map (hinge 160) fitted on the 14 shared models.
        nov6 = _fit_series(fits, "fable5.2")
        pw = nov6_to_post(fits)
        on_nov6 = float(C[m] + (nov6[anchor] - C[anchor]))
        chain = float(pw["predict"](on_nov6))
        # sd: the site's own term, but never below the anchor-stretch LOO sd or the two methods' disagreement
        chain_sd = float(max(np.sqrt(pw["rmse"] ** 2 + SITE_NOV6_PM ** 2), sd, abs(chain - value)))
        rows.append(dict(model=m, card_fit=card, card_value=float(C[m]), anchor=anchor,
                         card_anchor=float(C[anchor]), ref_fit=ref, ref_anchor=float(R[anchor]),
                         n_ref=len(common), stretch_b=b, stretch_se=se_b, delta=delta,
                         anchor_stretch=value, anchor_stretch_sd=sd,
                         on_nov6=on_nov6, mapped=chain, sd=chain_sd, method="site chain (card -> Nov 6 shift -> piecewise)",
                         loo_rmse=loo_rmse, loo_n=len(loo), loo_max_abs=float(loo.error.abs().max()),
                         mismatch=mismatch))
    return pd.DataFrame(rows)


SITE_NOV6_PM = 1.0   # the site's stated uncertainty of a one-overlap shift onto the Nov 6 fit


def nov6_to_post(fits, hinge=160.0):
    """The site's map (charts.aeci.converted_nov6): post = a + b1 min(x - 160, 0) + b2 max(x - 160, 0),
    least squares over every model both the Nov 6 card fit and the post contain."""
    A, P = _fit_series(fits, "fable5.2"), _fit_series(fits, "post")
    common = [k for k in A.index.intersection(P.index)]
    x, y = A[common].values, P[common].values
    X = np.c_[np.ones_like(x), np.minimum(x - hinge, 0), np.maximum(x - hinge, 0)]
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    rmse = float(np.sqrt(np.mean((y - X @ b) ** 2)))

    def predict(v):
        return b[0] + b[1] * min(v - hinge, 0) + b[2] * max(v - hinge, 0)

    return dict(coef=b.tolist(), rmse=rmse, n=len(common), predict=predict)


def _design(eci, t, form):
    if form == "linear":
        return np.c_[np.ones_like(eci), eci]
    if form == "linear_time":
        return np.c_[np.ones_like(eci), eci, t - 2026]
    if form == "quadratic":
        return np.c_[np.ones_like(eci), eci - 150, (eci - 150) ** 2]
    raise ValueError(form)


FORMS = ["linear", "linear_time", "quadratic"]


def eci_mapping(models: pd.DataFrame, eci: pd.DataFrame, recent_from=2025.0):
    """Post AECI ~ public ECI over the shared released models from `recent_from` (public date).
    Returns (table of LOO results per form, chosen form, predict(eci, t) -> (mean, sd))."""
    m = models[models.kind == "released"].merge(eci[["release_id", "eci"]], on="release_id")
    m = m[m.t_public >= recent_from]
    x, t, y = m.eci.values, m.t_public.values, m.aeci.values
    res = []
    for f in FORMS:
        errs = []
        for i in range(len(y)):
            k = np.arange(len(y)) != i
            X = _design(x[k], t[k], f)
            b, *_ = np.linalg.lstsq(X, y[k], rcond=None)
            errs.append(float(y[i] - (_design(x[i:i + 1], t[i:i + 1], f) @ b)[0]))
        res.append(dict(form=f, n=len(y), loo_rmse=float(np.sqrt(np.mean(np.square(errs)))),
                        loo_max_abs=float(np.max(np.abs(errs)))))
    res = pd.DataFrame(res)
    form = res.sort_values("loo_rmse").iloc[0]["form"]
    X = _design(x, t, form)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    XtX_inv = np.linalg.pinv(X.T @ X)
    s2 = float(((y - X @ b) ** 2).sum() / max(len(y) - X.shape[1], 1))
    loo = float(res.set_index("form").loc[form, "loo_rmse"])

    def predict(e, tt):
        Xp = _design(np.atleast_1d(e).astype(float), np.atleast_1d(tt).astype(float), form)
        mu = Xp @ b
        se = np.sqrt(np.einsum("ij,jk,ik->i", Xp, XtX_inv, Xp) * s2)
        return mu, np.sqrt(se ** 2 + loo ** 2)   # LOO error as the per-model term (conservative)

    return res, form, predict, dict(coef=b.tolist(), s2=s2, n=len(y))


def internal_frontier_at(models: pd.DataFrame, t):
    m = models.t_internal <= t + 1e-9
    return float(models.aeci[m].max())


MEDIAN_LAG_DAYS = 7


def family_points(models: pd.DataFrame, eci: pd.DataFrame, fits: pd.DataFrame):
    """Every Claude model of the four families with a value on the post's scale (published,
    card-mapped or ECI-mapped), its mapping sd, and its offset below the internal frontier at
    its internal date: offset = I(t_int) - value."""
    co = card_overlap(fits).set_index("model")
    _, form, predict, _ = eci_mapping(models, eci)
    rows = []
    post_ids = set(models.release_id.dropna())
    for _, r in models[models.kind == "released"].iterrows():
        if r.family not in ("opus", "sonnet", "fable", "haiku"):
            continue
        rows.append(dict(name=r["name"], release_id=r.release_id, family=r.family, t_internal=r.t_internal,
                         public_date=r.public_date, value=r.aeci, sd=0.0, source="post"))
    names = {"sonnet55": "Sonnet 5.5", "haiku55": "Haiku 5.5"}
    for _, e in eci.iterrows():
        rid = e.release_id
        if rid in post_ids or e.family not in ("sonnet", "haiku", "opus", "fable"):
            continue
        t_int = e.t_public - MEDIAN_LAG_DAYS / 365
        if rid in names and names[rid] in co.index:
            c = co.loc[names[rid]]
            rows.append(dict(name=names[rid], release_id=rid, family=e.family, t_internal=t_int,
                             public_date=e.public_date, value=float(c.mapped), sd=float(c.sd),
                             source=f"card {c.card_fit} -> Nov 6 fit (shift on {c.anchor}) -> post (site piecewise map)"))
            mu, sd = predict(e.eci, e.t_public)
            rows[-1]["eci_crosscheck"] = float(mu[0])
            rows[-1]["eci_crosscheck_sd"] = float(sd[0])
        else:
            if e.t_public < 2025.0:
                continue      # the ECI mapping is fitted from 2025 on; earlier models are not extrapolated
            mu, sd = predict(e.eci, e.t_public)
            rows.append(dict(name=e.eci_name, release_id=rid, family=e.family, t_internal=t_int,
                             public_date=e.public_date, value=float(mu[0]), sd=float(sd[0]),
                             source=f"public ECI {e.eci} mapped ({form})"))
    df = pd.DataFrame(rows)
    df["frontier_at_internal"] = [internal_frontier_at(models, t) for t in df.t_internal]
    df["offset"] = df.frontier_at_internal - df.value
    # v3: a model with no internal date in the post gets its offset averaged over the observed
    # internal-to-public lags (not a fixed 7 days); the spread over lags joins its sd.
    lags = models[(models.kind == "released") & (models.release_id != "claude2")].lag_days.values.astype(float)
    df["offset_lag_sd"] = 0.0
    for i, r in df.iterrows():
        if r.source == "post":
            continue
        t_pub = yr(r.public_date)
        o = np.array([internal_frontier_at(models, t_pub - L / 365) for L in lags]) - r.value
        df.loc[i, "offset"] = float(o.mean())
        df.loc[i, "offset_lag_sd"] = float(o.std())
        df.loc[i, "offset_lag_min"] = float(o.min())
        df.loc[i, "offset_lag_max"] = float(o.max())
    return df.sort_values("t_internal").reset_index(drop=True)
