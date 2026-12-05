"""Candidate forecasting models for a running-maximum (frontier) series.

Every candidate takes an `Obs` (what is known at the origin) and returns joint samples of
the frontier at a vector of target times: array (n, len(targets)). Rows are coherent paths:
one parameter draw per row, the same residual draw across targets, then floored at the
current frontier and made monotone (cumulative maximum), because a frontier cannot fall.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import optimize, stats

# ----------------------------------------------------------------------------------------
# observations


@dataclass
class Obs:
    t: np.ndarray            # decimal years of every model known at the origin
    y: np.ndarray            # AECI
    origin: float            # decimal year of the origin
    loss: np.ndarray | None = None
    rec_t: np.ndarray = field(init=False)
    rec_y: np.ndarray = field(init=False)
    rec_loss: np.ndarray | None = field(init=False)

    def __post_init__(self):
        o = np.lexsort((self.y, self.t))
        self.t, self.y = np.asarray(self.t, float)[o], np.asarray(self.y, float)[o]
        if self.loss is not None:
            self.loss = np.asarray(self.loss, float)[o]
        keep, m = [], -np.inf
        for i, v in enumerate(self.y):
            if v > m:
                keep.append(i)
                m = v
        keep = np.array(keep, int)
        self.rec_t, self.rec_y = self.t[keep], self.y[keep]
        self.rec_loss = None if self.loss is None else self.loss[keep]

    @property
    def frontier(self) -> float:
        return float(self.y.max())


def finish(paths: np.ndarray, f0: float) -> np.ndarray:
    paths = np.maximum(paths, f0)
    return np.maximum.accumulate(paths, axis=1)


def ols(X, y):
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    r = y - X @ b
    dof = max(len(y) - X.shape[1], 1)
    s2 = float(r @ r) / dof
    return b, XtX_inv, s2, dof


def draw_ols(b, XtX_inv, s2, dof, n, rng):
    """Draws of (beta, sigma) from the OLS posterior under a flat prior."""
    sig2 = s2 * dof / rng.chisquare(dof, n)
    L = np.linalg.cholesky(XtX_inv + 1e-12 * np.eye(len(b)))
    z = rng.standard_normal((n, len(b)))
    beta = b + (z @ L.T) * np.sqrt(sig2)[:, None]
    return beta, np.sqrt(sig2)


SIGMA_FLOOR = 0.5   # AECI points: values are published to 0.1 and refits move them by more


class Candidate:
    name = "base"
    baseline = False

    def sample(self, obs: Obs, targets: np.ndarray, n: int, rng) -> np.ndarray:
        raise NotImplementedError


# ----------------------------------------------------------------------------------------
# baselines


def _h_changes(obs: Obs, h_years: float):
    """In-sample changes of the frontier step function over windows of length h (monthly grid)."""
    grid = np.arange(obs.rec_t[0], obs.origin - h_years + 1e-9, 1 / 12)
    if len(grid) < 2:
        return np.array([])
    f = lambda tt: obs.rec_y[np.searchsorted(obs.rec_t, tt, side="right") - 1]
    return f(grid + h_years) - f(grid)


class Naive(Candidate):
    name, baseline = "naive", True

    def sample(self, obs, targets, n, rng):
        f0 = obs.frontier
        out = np.empty((n, len(targets)))
        z = np.abs(rng.standard_normal(n))
        for j, T in enumerate(targets):
            # the last value, with a small upward spread so CRPS and coverage are defined:
            # half-normal above f0 with scale = a quarter of the in-sample rms h-month change
            ch = _h_changes(obs, T - obs.origin)
            sd = float(np.sqrt(np.mean(ch ** 2))) if len(ch) >= 3 else 12.0 * (T - obs.origin)
            out[:, j] = f0 + z * max(sd, 0.5) / 4
        return finish(out, f0)


def trailing_records(obs: Obs, window=1.0, min_n=3):
    m = obs.rec_t >= obs.origin - window
    if m.sum() < min_n:
        m = np.zeros_like(m)
        m[-min(min_n, len(m)):] = True
    return obs.rec_t[m], obs.rec_y[m]


class TwoLine(Candidate):
    """Last frontier value + trailing-12-month record slope x time since the last record."""
    name, baseline = "twoline", True

    def sample(self, obs, targets, n, rng):
        tt, yy = trailing_records(obs, 1.0, 2)
        f0, tl = obs.frontier, obs.rec_t[-1]
        if len(tt) >= 3:
            X = np.c_[np.ones_like(tt), tt - tt.mean()]
            b, V, s2, dof = ols(X, yy)
            slope = b[1] + np.sqrt(s2 * V[1, 1]) * rng.standard_t(dof, n)
            s = np.sqrt(s2)
        else:
            sl = (yy[-1] - yy[0]) / max(tt[-1] - tt[0], 1 / 12)
            slope = sl * (1 + 0.3 * rng.standard_normal(n))
            s = 2.0
        s = max(s, SIGMA_FLOOR)
        e = rng.standard_normal(n) * s
        out = f0 + slope[:, None] * (targets[None, :] - tl) + e[:, None]
        return finish(out, f0)


# ----------------------------------------------------------------------------------------
# trend models


class Lin12(Candidate):
    name = "lin12"

    def sample(self, obs, targets, n, rng):
        tt, yy = trailing_records(obs, 1.0, 3)
        c = tt.mean()
        X = np.c_[np.ones_like(tt), tt - c]
        b, V, s2, dof = ols(X, yy)
        beta, sig = draw_ols(b, V, max(s2, SIGMA_FLOOR ** 2), dof, n, rng)
        e = rng.standard_normal(n) * sig
        out = beta[:, :1] + beta[:, 1:2] * (targets[None, :] - c) + e[:, None]
        return finish(out, obs.frontier)


def piecewise_fits(t, y, min_side=3, step=1 / 12):
    """Continuous hinge fits over a grid of breakpoints plus the single line. Returns list of
    dicts with BIC weights. A breakpoint needs `min_side` records on each side."""
    fits = []
    n = len(t)
    X = np.c_[np.ones(n), t - t[-1]]
    b, V, s2, dof = ols(X, y)
    rss = float(((y - X @ b) ** 2).sum())
    fits.append(dict(kind="line", tb=None, X=X, b=b, V=V, s2=s2, dof=dof,
                     bic=n * np.log(max(rss, 1e-6) / n) + 3 * np.log(n)))
    if n >= 2 * min_side:
        lo, hi = t[min_side - 1], t[-min_side]
        for tb in np.arange(lo, hi + 1e-9, step):
            X = np.c_[np.ones(n), t - t[-1], np.maximum(t - tb, 0)]
            b, V, s2, dof = ols(X, y)
            rss = float(((y - X @ b) ** 2).sum())
            fits.append(dict(kind="hinge", tb=tb, X=X, b=b, V=V, s2=s2, dof=dof,
                             bic=n * np.log(max(rss, 1e-6) / n) + 5 * np.log(n)))
    bics = np.array([f["bic"] for f in fits])
    w = np.exp(-0.5 * (bics - bics.min()))
    # flat prior over models (line vs hinge), flat over breakpoints within hinge
    nh = sum(f["kind"] == "hinge" for f in fits)
    prior = np.array([0.5 if f["kind"] == "line" else 0.5 / max(nh, 1) for f in fits])
    w = w * prior
    w /= w.sum()
    for f, wi in zip(fits, w):
        f["w"] = wi
    return fits


class Piecewise(Candidate):
    name = "pw"

    def _draw(self, obs, n, rng):
        t, y = obs.rec_t, obs.rec_y
        fits = piecewise_fits(t, y) if len(t) >= 6 else piecewise_fits(t, y, min_side=99)
        idx = rng.choice(len(fits), size=n, p=np.array([f["w"] for f in fits]))
        level = np.empty(n)
        s_post = np.empty(n)
        s_pre = np.empty(n)
        sig = np.empty(n)
        tl = t[-1]
        for k in np.unique(idx):
            f = fits[k]
            m = idx == k
            beta, sg = draw_ols(f["b"], f["V"], max(f["s2"], SIGMA_FLOOR ** 2), f["dof"], m.sum(), rng)
            if f["kind"] == "line":
                level[m] = beta[:, 0]      # fitted value at the last record (x centred at t[-1])
                s_post[m] = beta[:, 1]
                s_pre[m] = beta[:, 1]
            else:
                level[m] = beta[:, 0] + beta[:, 2] * (tl - f["tb"])
                s_pre[m] = beta[:, 1]
                s_post[m] = beta[:, 1] + beta[:, 2]
            sig[m] = sg
        return level, s_pre, s_post, sig, tl, fits

    def sample(self, obs, targets, n, rng):
        level, s_pre, s_post, sig, tl, _ = self._draw(obs, n, rng)
        e = rng.standard_normal(n) * sig
        out = level[:, None] + s_post[:, None] * (targets[None, :] - tl) + e[:, None]
        return finish(out, obs.frontier)


# acceleration prior (pre-registered): weights and regime definitions
REGIME_WEIGHTS = {"hold": 0.40, "revert": 0.35, "compound": 0.25}
REVERT_HALF_LIFE = 0.5   # years: the excess slope halves every 6 months
COMPOUND_DOUBLING = 1.0  # years: the slope doubles every year


def regime_gain(s_pre, s_post, tau, regime):
    """Integral of the slope from the last record over tau years (tau >= 0) per regime."""
    tau = np.maximum(tau, 0.0)
    if regime == "hold":
        return s_post * tau
    if regime == "revert":
        lam = np.log(2) / REVERT_HALF_LIFE
        return s_pre * tau + (s_post - s_pre) * (1 - np.exp(-lam * tau)) / lam
    if regime == "compound":
        g = np.log(2) / COMPOUND_DOUBLING
        return s_post * (np.exp(g * tau) - 1) / g
    raise ValueError(regime)


class Regime(Piecewise):
    name = "regime"

    def __init__(self, weights=None):
        self.weights = dict(weights or REGIME_WEIGHTS)

    def sample(self, obs, targets, n, rng, return_regime=False):
        level, s_pre, s_post, sig, tl, _ = self._draw(obs, n, rng)
        names = list(self.weights)
        reg = rng.choice(len(names), size=n, p=np.array([self.weights[k] for k in names]))
        out = np.empty((n, len(targets)))
        tau = targets[None, :] - tl
        # the pre-break slope may not exceed the post-break one in 'revert' (otherwise revert = speed up)
        s_pre_c = np.minimum(s_pre, s_post)
        for k, nm in enumerate(names):
            m = reg == k
            out[m] = level[m, None] + regime_gain(s_pre_c[m, None], s_post[m, None], tau, nm)
        out += (rng.standard_normal(n) * sig)[:, None]
        out = finish(out, obs.frontier)
        return (out, np.array(names)[reg]) if return_regime else out


class LocalLinearTrend(Candidate):
    """Continuous-time local linear trend on the records, fitted by maximum likelihood."""
    name = "llt"

    @staticmethod
    def _Q(dt, ql, qs):
        return np.array([[ql * dt + qs * dt ** 3 / 3, qs * dt ** 2 / 2], [qs * dt ** 2 / 2, qs * dt]])

    def _filter(self, t, y, ql, qs, r):
        x = np.array([y[0], (y[1] - y[0]) / max(t[1] - t[0], 1 / 12) if len(y) > 1 else 15.0])
        P = np.diag([r + 1.0, 400.0])
        ll = 0.0
        for i in range(1, len(t)):
            dt = max(t[i] - t[i - 1], 1 / 365)
            F = np.array([[1, dt], [0, 1]])
            x = F @ x
            P = F @ P @ F.T + self._Q(dt, ql, qs)
            S = P[0, 0] + r
            v = y[i] - x[0]
            K = P[:, 0] / S
            x = x + K * v
            P = P - np.outer(K, P[0, :])
            ll += -0.5 * (np.log(2 * np.pi * S) + v * v / S)
        return x, P, ll

    def fit(self, t, y):
        best = None
        for start in ([0.0, 3.0, 0.0], [1.0, 5.0, -1.0], [-2.0, 2.0, 1.0]):
            f = lambda p: -self._filter(t, y, *np.exp(p))[2]
            res = optimize.minimize(f, start, method="Nelder-Mead",
                                    options=dict(maxiter=600, xatol=1e-3, fatol=1e-4))
            if best is None or res.fun < best.fun:
                best = res
        p = np.exp(np.clip(best.x, -8, 9))
        p[2] = max(p[2], SIGMA_FLOOR ** 2)
        return p

    def sample(self, obs, targets, n, rng):
        t, y = obs.rec_t, obs.rec_y
        ql, qs, r = self.fit(t, y)
        x, P, _ = self._filter(t, y, ql, qs, r)
        # simulate the state forward along the targets jointly
        st = rng.multivariate_normal(x, P + 1e-9 * np.eye(2), size=n)
        out = np.empty((n, len(targets)))
        prev = t[-1]
        for j, T in enumerate(targets):
            dt = max(T - prev, 1e-6)
            F = np.array([[1, dt], [0, 1]])
            st = st @ F.T + rng.multivariate_normal([0, 0], self._Q(dt, ql, qs) + 1e-9 * np.eye(2), size=n)
            out[:, j] = st[:, 0]
            prev = T
        out += (rng.standard_normal(n) * np.sqrt(r))[:, None]
        return finish(out, obs.frontier)


class GaussianProcess(Candidate):
    name = "gp"

    @staticmethod
    def _K(a, b, p, c):
        sb, sl, sf, ell = p
        return sb ** 2 + sl ** 2 * np.outer(a - c, b - c) + sf ** 2 * np.exp(-0.5 * np.subtract.outer(a, b) ** 2 / ell ** 2)

    def fit(self, t, y):
        c = t.mean()
        ym = y.mean()

        def nlml(lp):
            sb, sl, sf, ell, sn = np.exp(lp)
            K = self._K(t, t, (sb, sl, sf, ell), c) + (sn ** 2 + 1e-6) * np.eye(len(t))
            try:
                L = np.linalg.cholesky(K)
            except np.linalg.LinAlgError:
                return 1e10
            a = np.linalg.solve(L.T, np.linalg.solve(L, y - ym))
            return 0.5 * (y - ym) @ a + np.log(np.diag(L)).sum()

        bounds = [(np.log(5), np.log(200)), (np.log(2), np.log(80)), (np.log(0.3), np.log(30)),
                  (np.log(0.25), np.log(5)), (np.log(SIGMA_FLOOR), np.log(8))]
        best = None
        for s in ([np.log(30), np.log(15), np.log(3), np.log(1), np.log(1.5)],
                  [np.log(50), np.log(25), np.log(8), np.log(0.5), np.log(1)]):
            res = optimize.minimize(nlml, s, method="L-BFGS-B", bounds=bounds)
            if best is None or res.fun < best.fun:
                best = res
        return np.exp(best.x), c, ym

    def sample(self, obs, targets, n, rng):
        t, y = obs.rec_t, obs.rec_y
        (sb, sl, sf, ell, sn), c, ym = self.fit(t, y)
        p = (sb, sl, sf, ell)
        K = self._K(t, t, p, c) + (sn ** 2 + 1e-6) * np.eye(len(t))
        Ks = self._K(targets, t, p, c)
        Kss = self._K(targets, targets, p, c)
        L = np.linalg.cholesky(K)
        a = np.linalg.solve(L.T, np.linalg.solve(L, y - ym))
        mu = ym + Ks @ a
        v = np.linalg.solve(L, Ks.T)
        cov = Kss - v.T @ v + sn ** 2 * np.ones((len(targets), len(targets)))  # level noise, shared
        cov = 0.5 * (cov + cov.T) + 1e-6 * np.eye(len(targets))
        out = rng.multivariate_normal(mu, cov, size=n, method="eigh")
        return finish(out, obs.frontier)


def logistic_f(t, A, K, k, tm):
    return A + (K - A) / (1 + np.exp(-k * (t - tm)))


class Logistic(Candidate):
    name = "logistic"
    n_boot = 60
    ceiling_headroom = None      # None: ceiling up to 600 (pre-registered); a number: at most record + this

    def _fit(self, t, y, p0=None):
        ymax = y.max()
        lo = [40.0, ymax + 0.5, 0.05, 2015.0]
        hi = [y.min(), 600.0 if self.ceiling_headroom is None else ymax + self.ceiling_headroom, 6.0, 2045.0]
        starts = [p0] if p0 is not None else [
            [y.min() - 5, ymax + 30, 0.8, t[-1]], [y.min() - 20, ymax + 120, 0.4, t[-1] + 2],
            [y.min() - 2, ymax + 8, 1.5, t[-1] - 0.5]]
        best = None
        for s in starts:
            s = np.clip(s, np.array(lo) + 1e-6, np.array(hi) - 1e-6)
            try:
                p, _ = optimize.curve_fit(logistic_f, t, y, p0=s, bounds=(lo, hi), maxfev=4000)
            except Exception:
                continue
            rss = float(((y - logistic_f(t, *p)) ** 2).sum())
            if best is None or rss < best[1]:
                best = (p, rss)
        return best

    def sample(self, obs, targets, n, rng):
        t, y = obs.rec_t, obs.rec_y
        fit = self._fit(t, y) if len(t) >= 5 else None
        if fit is None:
            return Lin12().sample(obs, targets, n, rng)
        p, rss = fit
        res = y - logistic_f(t, *p)
        s = max(np.sqrt(rss / max(len(t) - 4, 1)), SIGMA_FLOOR)
        curves = []
        for _ in range(self.n_boot):
            yb = logistic_f(t, *p) + rng.choice(res, len(res), replace=True)
            fb = self._fit(t, yb, p0=p)
            if fb is not None:
                curves.append(logistic_f(targets, *fb[0]))
        curves = np.array(curves) if curves else logistic_f(targets, *p)[None, :]
        pick = curves[rng.integers(0, len(curves), n)]
        out = pick + (rng.standard_normal(n) * s)[:, None]
        return finish(out, obs.frontier)


class LogisticCapped(Logistic):
    """Diagnostic added in v2 (not in the ensemble, not eligible for selection): the free logistic
    never saturates on these data (its fitted ceilings sit far above the record), so it does not
    test saturation. This variant forces the ceiling to within 30 points of the current record."""
    name = "logistic_cap"
    ceiling_headroom = 30.0


class RecordProcess(Candidate):
    """Records arrive as a Poisson process; increments are resampled from past increments."""
    name = "record"
    window = 1.5

    def sample(self, obs, targets, n, rng):
        t, y = obs.rec_t, obs.rec_y
        start = max(t[0], obs.origin - self.window)
        m = t >= start
        inc = np.diff(y)[m[1:]]
        if len(inc) < 2:
            inc = np.diff(y)[-3:]
        nrec = len(inc)
        span = obs.origin - start
        lam = rng.gamma(nrec + 0.5, 1 / span, n)            # Jeffreys posterior for the rate
        out = np.full((n, len(targets)), obs.frontier)
        prev = obs.origin
        acc = np.zeros(n)
        for j, T in enumerate(targets):
            k = rng.poisson(lam * max(T - prev, 0))
            kmax = int(k.max()) if len(k) else 0
            if kmax > 0:
                jumps = rng.choice(inc, size=(n, kmax), replace=True)
                mask = np.arange(kmax)[None, :] < k[:, None]
                acc = acc + (jumps * mask).sum(1)
            out[:, j] = obs.frontier + acc
            prev = T
        return finish(out, obs.frontier)


class LossLeading(Candidate):
    """AECI = a + b ln(loss) + c (t - t_ref) on frontier records, with the loss frontier
    following a log-linear trend (trailing 2 years of loss records)."""
    name = "loss"
    loss_window = 2.0
    loss_freeze_until = None     # live sensitivity: hold the loss frontier flat until this time

    def sample(self, obs, targets, n, rng):
        if obs.loss is None:
            return Lin12().sample(obs, targets, n, rng)
        ok = ~np.isnan(obs.rec_loss)
        tt, yy, ll = obs.rec_t[ok], obs.rec_y[ok], np.log(obs.rec_loss[ok])
        if len(tt) < 5:
            return Lin12().sample(obs, targets, n, rng)
        tref = tt[-1]
        X = np.c_[np.ones_like(tt), ll, tt - tref]
        b, V, s2, dof = ols(X, yy)
        beta, sig = draw_ols(b, V, max(s2, SIGMA_FLOOR ** 2), dof, n, rng)
        # loss frontier: running minimum of loss over all known models
        okl = ~np.isnan(obs.loss)
        lt, lv = obs.t[okl], obs.loss[okl]
        o = np.argsort(lt)
        lt, lv = lt[o], lv[o]
        keep, mn = [], np.inf
        for i, v in enumerate(lv):
            if v < mn:
                keep.append(i)
                mn = v
        rt, rl = lt[keep], np.log(lv[keep])
        mw = rt >= obs.origin - self.loss_window
        if mw.sum() < 3:
            mw[-3:] = True
        Xl = np.c_[np.ones(mw.sum()), rt[mw] - rt[-1]]
        bl, Vl, s2l, dofl = ols(Xl, rl[mw])
        bel, sigl = draw_ols(bl, Vl, max(s2l, 1e-6), dofl, n, rng)
        tl_eff = targets[None, :]
        if self.loss_freeze_until is not None:
            # no new base model until the freeze ends; then the trend resumes from that date
            tl_eff = np.where(tl_eff < self.loss_freeze_until, rt[-1],
                              tl_eff - (self.loss_freeze_until - max(rt[-1], obs.origin)))
        lnL = np.minimum(bel[:, :1] + bel[:, 1:2] * (tl_eff - rt[-1]), rl[-1])  # loss cannot rise
        out = beta[:, :1] + beta[:, 1:2] * lnL + beta[:, 2:3] * (targets[None, :] - tref)
        out += (rng.standard_normal(n) * sig)[:, None]
        return finish(out, obs.frontier)


class Mixture(Candidate):
    def __init__(self, members, weights=None, name="ens"):
        self.members = members
        self.weights = np.ones(len(members)) / len(members) if weights is None else np.asarray(weights, float)
        self.name = name

    def sample(self, obs, targets, n, rng, member_samples=None):
        if member_samples is None:
            member_samples = [m.sample(obs, targets, n, rng) for m in self.members]
        counts = rng.multinomial(n, self.weights / self.weights.sum())
        parts = [ms[rng.choice(len(ms), c, replace=False)] for ms, c in zip(member_samples, counts) if c > 0]
        out = np.vstack(parts)
        return out[rng.permutation(len(out))]


ENS_MEMBERS = ["lin12", "pw", "llt", "gp", "logistic", "record", "loss"]


def all_candidates():
    c = [Naive(), TwoLine(), Lin12(), Piecewise(), LocalLinearTrend(), GaussianProcess(), Logistic(),
         RecordProcess(), LossLeading(), Regime(), LogisticCapped()]
    return {x.name: x for x in c}
