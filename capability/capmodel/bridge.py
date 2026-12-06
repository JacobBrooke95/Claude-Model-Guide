"""cap-v2.3: the bridge from AECI on the fit of Anthropic's 2026-12-04 post to Epoch's public ECI.

Pre-registered (capmodel/prereg_v23.py, section 1): public ECI = a + b x AECI_post, ordinary least
squares with ECI as the response, on released Claude models that have both values and a public
release date in the 24 months before the origin (at least 5). Predictive Student-t with n-2 df,
coefficient uncertainty included, residual scale = max(in-sample residual sd, leave-one-out RMSE).

Inputs, read and never re-derived:
  capability/aeci/data/models.csv      the post's values (aeci-v3.1's copy of Figure 2's data)
  capability/aeci/data/public_eci.csv  release_id -> Epoch's model name (aeci-v3.1's crosswalk)
  capability/data/models.csv           Epoch's public ECI, as this model already uses it
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats

from .common import ROOT, DATA

AECI_DIR = ROOT / "aeci"
WINDOW_YEARS = 2.0
MIN_N = 5
HINGE = 160.0


def load_pairs() -> pd.DataFrame:
    """Released models with a post value and an Epoch public ECI (Epoch's value from this model's own table)."""
    post = pd.read_csv(AECI_DIR / "data" / "models.csv")
    xw = pd.read_csv(AECI_DIR / "data" / "public_eci.csv")[["release_id", "eci_name"]]
    cm = pd.read_csv(DATA / "models.csv")
    cm = cm[cm.in_public_eci == 1][["model_id", "eci", "eci_lo90", "eci_hi90"]]
    p = post[post.kind == "released"].merge(xw, on="release_id").merge(cm, left_on="eci_name", right_on="model_id")
    p = p.rename(columns={"aeci": "aeci_post", "name": "post_name"})
    return p[["post_name", "release_id", "model_id", "family", "public_date", "t_public", "aeci_post", "eci", "eci_lo90", "eci_hi90"]] \
        .sort_values("t_public").reset_index(drop=True)


def internal_models() -> pd.DataFrame:
    post = pd.read_csv(AECI_DIR / "data" / "models.csv")
    return post[post.kind == "internal"][["name", "internal_date", "aeci"]].reset_index(drop=True)


def _ols(x, y):
    X = np.c_[np.ones_like(x), x]
    XtX_inv = np.linalg.inv(X.T @ X)
    coef = XtX_inv @ X.T @ y
    res = y - X @ coef
    return coef, XtX_inv, res


class Bridge:
    """The pre-registered straight line, fitted on the window before `origin` (decimal year)."""

    def __init__(self, pairs: pd.DataFrame, origin: float, window=WINDOW_YEARS, min_n=MIN_N):
        w = pairs[(pairs.t_public < origin) & (pairs.t_public >= origin - window)].reset_index(drop=True)
        self.sample = w
        self.n = len(w)
        self.ok = self.n >= min_n
        if not self.ok:
            return
        x, y = w.aeci_post.to_numpy(float), w.eci.to_numpy(float)
        self.coef, self.XtX_inv, res = _ols(x, y)
        self.df = self.n - 2
        self.s = float(np.sqrt((res ** 2).sum() / self.df))
        loo = []
        for i in range(self.n):
            k = np.arange(self.n) != i
            c, _, _ = _ols(x[k], y[k])
            loo.append(y[i] - (c[0] + c[1] * x[i]))
        self.loo = np.asarray(loo)
        self.loo_rmse = float(np.sqrt(np.mean(self.loo ** 2)))
        self.sd_used = max(self.s, self.loo_rmse)
        self.res = res
        self.rmse = float(np.sqrt(np.mean(res ** 2)))
        i_max = int(np.argmax(np.abs(res)))
        self.max_resid = dict(model=w.post_name.iloc[i_max], residual=float(res[i_max]))
        self.x_range = (float(x.min()), float(x.max()))

    def mean(self, x):
        x = np.asarray(x, float)
        return self.coef[0] + self.coef[1] * x

    def pred_sd(self, x):
        x = np.atleast_1d(np.asarray(x, float))
        v = np.array([1.0 + np.array([1.0, xi]) @ self.XtX_inv @ np.array([1.0, xi]) for xi in x])
        return self.sd_used * np.sqrt(v)

    def interval(self, x, level):
        q = stats.t.ppf(0.5 + level / 2, self.df)
        m, s = self.mean(x), self.pred_sd(x)
        return m - q * s, m + q * s

    def summary_at(self, x):
        x = float(x)
        m, s = float(self.mean(x)), float(self.pred_sd(x)[0])
        out = dict(aeci_post=x, eci_mean=round(m, 2), predictive_sd=round(s, 2), extrapolation_above_fit=round(max(0.0, x - self.x_range[1]), 2))
        for lv, tag in ((0.5, "50"), (0.8, "80"), (0.95, "95")):
            lo, hi = self.interval(x, lv)
            out["lo" + tag], out["hi" + tag] = round(float(lo[0]), 2), round(float(hi[0]), 2)
        return out

    def sample_eci(self, aeci_draws, rng):
        """Public-ECI draws for AECI_post draws: coefficients from their sampling distribution (scaled-t),
        plus a t residual at the pre-registered scale."""
        a = np.asarray(aeci_draws, float)
        n = a.size
        L = np.linalg.cholesky(self.XtX_inv * self.sd_used ** 2)
        g = np.sqrt(self.df / rng.chisquare(self.df, n))
        cf = self.coef[None, :] + (rng.standard_normal((n, 2)) @ L.T) * g[:, None]
        return cf[:, 0] + cf[:, 1] * a + self.sd_used * rng.standard_t(self.df, n)

    def inverse_mean(self, eci):
        """AECI_post whose bridged mean is `eci` (for reconciliation only)."""
        return (np.asarray(eci, float) - self.coef[0]) / self.coef[1]

    def describe(self):
        if not self.ok:
            return dict(ok=False, n=self.n)
        return dict(
            ok=True, form="public ECI = a + b x AECI_post (OLS; ECI is the response)", n=self.n,
            a=round(float(self.coef[0]), 3), b=round(float(self.coef[1]), 4),
            se_b=round(float(self.s * np.sqrt(self.XtX_inv[1, 1])), 4),
            rmse_in_sample=round(self.rmse, 3), residual_sd=round(self.s, 3), loo_rmse=round(self.loo_rmse, 3),
            loo_max_abs=round(float(np.abs(self.loo).max()), 3), sd_used=round(self.sd_used, 3),
            max_residual=dict(model=self.max_resid["model"], residual=round(self.max_resid["residual"], 2)),
            aeci_range=[round(v, 1) for v in self.x_range],
            sample=[dict(model=r.post_name, model_id=r.model_id, public_date=r.public_date, aeci_post=r.aeci_post, eci=r.eci,
                         fitted=round(float(self.mean(r.aeci_post)), 2), residual=round(float(e), 2), loo_error=round(float(l), 2))
                    for r, e, l in zip(self.sample.itertuples(), self.res, self.loo)])


def sensitivity_forms(pairs: pd.DataFrame, origin: float, internal: pd.DataFrame):
    """Not candidates (pre-registration section 1): a hinge at 160 on the same window, and an all-history line."""
    out = []
    w = pairs[(pairs.t_public < origin) & (pairs.t_public >= origin - WINDOW_YEARS)]
    allh = pairs[pairs.t_public < origin]
    for name, df, design in (
            ("hinge at 160, same window", w, lambda x: np.c_[np.ones_like(x), np.minimum(x - HINGE, 0), np.maximum(x - HINGE, 0)]),
            ("straight line, all history", allh, lambda x: np.c_[np.ones_like(x), x])):
        x, y = df.aeci_post.to_numpy(float), df.eci.to_numpy(float)
        X = design(x)
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ b
        loo = []
        for i in range(len(x)):
            k = np.arange(len(x)) != i
            bk, *_ = np.linalg.lstsq(X[k], y[k], rcond=None)
            loo.append(y[i] - X[i] @ bk)
        out.append(dict(form=name, n=int(len(x)), rmse_in_sample=round(float(np.sqrt(np.mean(res ** 2))), 3),
                        loo_rmse=round(float(np.sqrt(np.mean(np.square(loo)))), 3), max_abs_residual=round(float(np.abs(res).max()), 3),
                        internal_models={r.name: round(float(design(np.array([r.aeci]))[0] @ b), 2) for r in internal.itertuples()}))
    return out
