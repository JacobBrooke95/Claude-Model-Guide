"""Rolling-origin backtests of the frontier candidates, scoring, paired bootstrap, stacking
and calibration."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
from scipy import optimize

from .candidates import ENS_MEMBERS, Mixture, Obs, all_candidates
from .common import DATA_CUTOFF, HORIZONS_M, add_months, to_date, yr

QPROBS = np.array([0.025, 0.1, 0.25, 0.5, 0.75, 0.9, 0.975])
FIRST_ORIGIN = "2024-11-01"
N_SAMPLES = 4000


# ----------------------------------------------------------------------------------------
# series definitions


def series_points(models: pd.DataFrame, series: str, openai: pd.DataFrame | None = None):
    """(t, y, loss) arrays for one series. t in decimal years."""
    if series == "internal":
        return models.t_internal.values, models.aeci.values, models.loss.values
    if series == "released":
        r = models[models.kind == "released"]
        return r.t_public.values.astype(float), r.aeci.values, r.loss.values
    if series == "openai":
        return openai.t.values, openai.aeci.values, openai.loss.values
    raise ValueError(series)


def frontier_at(t, y, T):
    m = t <= T + 1e-9
    return float(y[m].max()) if m.any() else np.nan


def obs_at(t, y, loss, origin):
    m = t < origin - 1e-9
    return Obs(t[m], y[m], origin, None if loss is None else loss[m])


# ----------------------------------------------------------------------------------------
# scores


def crps_sample(x, y):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    i = np.arange(1, n + 1)
    return float(np.mean(np.abs(x - y)) - np.sum((2 * i - n - 1) * x) / n ** 2)


def kde_density(x, y):
    x = np.asarray(x, float)
    s = np.std(x)
    iqr = np.subtract(*np.quantile(x, [0.75, 0.25]))
    bw = max(0.9 * min(s, iqr / 1.34 if iqr > 0 else s) * len(x) ** -0.2, 0.3)
    return float(np.mean(np.exp(-0.5 * ((y - x) / bw) ** 2)) / (bw * np.sqrt(2 * np.pi)))


def score_row(samples, y):
    q = np.quantile(samples, QPROBS)
    return dict(median=q[3], mean=float(np.mean(samples)), q=q, crps=crps_sample(samples, y),
                dens=kde_density(samples, y),
                cov50=float(q[2] - 1e-9 <= y <= q[4] + 1e-9), cov80=float(q[1] - 1e-9 <= y <= q[5] + 1e-9),
                cov95=float(q[0] - 1e-9 <= y <= q[6] + 1e-9), width80=float(q[5] - q[1]))


# ----------------------------------------------------------------------------------------
# rolling origins


def origins(first=FIRST_ORIGIN, cutoff=DATA_CUTOFF):
    o, out = to_date(first), []
    while o < to_date(cutoff):
        out.append(o)
        o = add_months(o, 1)
    return out


def run_series(t, y, loss, rng, candidates=None, min_records=4, n=N_SAMPLES, keep_samples=True):
    """Every (origin, horizon) fold with target date <= cutoff. Returns (rows DataFrame, samples dict)."""
    cands = candidates or all_candidates()
    cutoff = yr(DATA_CUTOFF)
    rows, samples = [], {}
    for o in origins():
        to = yr(o)
        ob = obs_at(t, y, loss, to)
        if len(ob.rec_t) < min_records:
            continue
        hs = [h for h in HORIZONS_M if yr(add_months(o, h)) <= cutoff + 1e-9]
        if not hs:
            continue
        T = np.array([yr(add_months(o, h)) for h in hs])
        truth = [frontier_at(t, y, Ti) for Ti in T]
        member = {}
        for nm, c in cands.items():
            member[nm] = c.sample(ob, T, n, rng)
        ens = Mixture([cands[k] for k in ENS_MEMBERS], name="ens").sample(
            ob, T, n, rng, member_samples=[member[k] for k in ENS_MEMBERS])
        member["ens"] = ens
        for j, h in enumerate(hs):
            for nm, s in member.items():
                r = score_row(s[:, j], truth[j])
                rows.append(dict(model=nm, h=h, origin=o, target_date=add_months(o, h), y=truth[j],
                                 f0=ob.frontier, n_known=len(ob.t), n_records=len(ob.rec_t), **{
                                     k: v for k, v in r.items() if k != "q"},
                                 **{f"q{int(p * 1000):03d}": v for p, v in zip(QPROBS, r["q"])}))
                if keep_samples:
                    samples[(nm, h, o)] = s[:, j].astype(np.float32)
    df = pd.DataFrame(rows)
    df["err"] = df["y"] - df["median"]
    return df, samples


def add_stacking(df, samples, rng, members=ENS_MEMBERS, n=N_SAMPLES):
    """Log-score stacking weights from folds resolved (target date < origin) before each origin."""
    out_rows, weights_log = [], []
    dens = df[df.model.isin(members)].pivot_table(index=["h", "origin"], columns="model", values="dens")
    dens = dens[members]
    info = df[df.model == members[0]].set_index(["h", "origin"])
    for (h, o), _ in dens.iterrows():
        past = [(hh, oo) for (hh, oo) in dens.index if info.loc[(hh, oo), "target_date"] < o]
        if len(past) >= 4:
            P = np.clip(dens.loc[past].values, 1e-6, None)

            def nll(z):
                w = np.exp(z - z.max())
                w /= w.sum()
                return -np.log(P @ w).sum()

            res = optimize.minimize(nll, np.zeros(len(members)), method="Nelder-Mead",
                                    options=dict(maxiter=4000, xatol=1e-4, fatol=1e-6))
            w = np.exp(res.x - res.x.max())
            w /= w.sum()
        else:
            w = np.ones(len(members)) / len(members)
        weights_log.append(dict(h=h, origin=o, n_past=len(past), **dict(zip(members, w))))
        mix = Mixture([None] * len(members), w).sample(None, None, n, rng,
                                                       member_samples=[samples[(m, h, o)][:, None] for m in members])
        s = mix[:, 0]
        base = info.loc[(h, o)]
        r = score_row(s, base["y"])
        samples[("stack", h, o)] = s.astype(np.float32)
        out_rows.append(dict(model="stack", h=h, origin=o, target_date=base["target_date"], y=base["y"],
                             f0=base["f0"], n_known=base["n_known"], n_records=base["n_records"],
                             **{k: v for k, v in r.items() if k != "q"},
                             **{f"q{int(p * 1000):03d}": v for p, v in zip(QPROBS, r["q"])}))
    st = pd.DataFrame(out_rows)
    st["err"] = st["y"] - st["median"]
    return pd.concat([df, st], ignore_index=True), pd.DataFrame(weights_log)


# ----------------------------------------------------------------------------------------
# summaries


def summarize(df, models=None):
    rows = []
    for (m, h), g in df.groupby(["model", "h"]):
        if models and m not in models:
            continue
        rows.append(dict(model=m, h=h, n=len(g), distinct_targets=g.y.round(2).nunique(),
                         rmse=float(np.sqrt((g.err ** 2).mean())), mae=float(g.err.abs().mean()),
                         bias=float(g.err.mean()), crps=float(g.crps.mean()),
                         logscore=float(np.log(np.clip(g.dens, 1e-6, None)).mean()),
                         cov50=float(g.cov50.mean()), cov80=float(g.cov80.mean()), cov95=float(g.cov95.mean()),
                         width80=float(g.width80.mean())))
    s = pd.DataFrame(rows)
    return s


def primary_metric(summary: pd.DataFrame) -> pd.Series:
    """Mean CRPS averaged over horizons with equal weight per horizon."""
    return summary.groupby("model").crps.mean()


def block_indices(n, L, rng):
    nb = int(np.ceil(n / L))
    starts = rng.integers(0, max(n - L + 1, 1), nb)
    idx = (starts[:, None] + np.arange(L)[None, :]).ravel()[:n]
    return np.minimum(idx, n - 1)


def paired_bootstrap(df, a, b, rng, B=2000, horizons=HORIZONS_M):
    """CRPS(a) - CRPS(b): per-horizon means and the horizon-averaged mean, with 90% intervals
    from a moving-block bootstrap over origins (block = max(3, h) months; pooled uses 3...12 by horizon)."""
    out = {}
    piv = df[df.model.isin([a, b])].pivot_table(index=["h", "origin"], columns="model", values="crps")
    allo = sorted({o for (_, o) in piv.index})
    pos = {o: i for i, o in enumerate(allo)}
    per_h = {}
    for h in horizons:
        if h not in piv.index.get_level_values(0):
            continue
        g = piv.loc[h].dropna()
        d = (g[a] - g[b]).values
        per_h[h] = (np.array([pos[o] for o in g.index]), d)
    reps_pooled = []
    reps = {h: [] for h in per_h}
    for _ in range(B):
        idx_all = block_indices(len(allo), 6, rng)
        means = []
        for h, (pidx, d) in per_h.items():
            L = max(3, min(h, len(d) // 3))   # v3: a 12-month block on 14 folds left 3 start points
            ii = block_indices(len(d), L, rng)
            reps[h].append(d[ii].mean())
            # pooled: resample origins jointly across horizons
            sel = np.concatenate([np.where(pidx == k)[0] for k in idx_all])
            means.append(d[sel].mean() if len(sel) else d.mean())
        reps_pooled.append(np.mean(means))
    for h, (pidx, d) in per_h.items():
        r = np.array(reps[h])
        out[h] = dict(mean=float(d.mean()), lo90=float(np.quantile(r, 0.05)), hi90=float(np.quantile(r, 0.95)),
                      n=len(d), share_a_better=float((d < 0).mean()))
    r = np.array(reps_pooled)
    out["pooled"] = dict(mean=float(np.mean([v[1].mean() for v in per_h.values()])),
                         lo90=float(np.quantile(r, 0.05)), hi90=float(np.quantile(r, 0.95)))
    return out


def select(summary, df, rng, default="ens", margin=0.10, exclude=("stack", "logistic_cap")):
    """Pre-registered rule: a candidate replaces the default only if its primary metric is at
    least `margin` lower AND the 90% pooled paired-bootstrap interval lies below zero."""
    pm = primary_metric(summary)
    log = []
    qualifiers = []
    for m in pm.index:
        if m == default or m in exclude:
            continue
        rel = pm[m] / pm[default] - 1
        pb = paired_bootstrap(df, m, default, rng, B=1000)
        ok = rel <= -margin and pb["pooled"]["hi90"] < 0
        log.append(dict(model=m, primary=float(pm[m]), rel_to_default=float(rel),
                        pooled_diff=pb["pooled"]["mean"], lo90=pb["pooled"]["lo90"], hi90=pb["pooled"]["hi90"],
                        qualifies=bool(ok)))
        if ok:
            qualifiers.append((pm[m], m))
    chosen = min(qualifiers)[1] if qualifiers else default
    return chosen, pd.DataFrame(log).sort_values("primary"), float(pm[default])


# ----------------------------------------------------------------------------------------
# calibration


def coverage_scaled(g, k, level):
    lo_p, hi_p = {50: ("q250", "q750"), 80: ("q100", "q900"), 95: ("q025", "q975")}[level]
    lo = g["median"] + k * (g[lo_p] - g["median"])
    hi = g["median"] + k * (g[hi_p] - g["median"])
    # floor: the frontier cannot fall below the current value
    lo = np.maximum(lo, g["f0"])
    return float(((g.y >= lo - 1e-9) & (g.y <= hi + 1e-9)).mean())


def fit_k(g, level=80, target=0.80):
    ks = np.round(np.arange(0.5, 4.001, 0.01), 2)
    covs = np.array([coverage_scaled(g, k, level) for k in ks])
    ok = np.where(covs >= target - 1e-9)[0]
    return float(ks[ok[0]]) if len(ok) else float(ks[-1])


K_GRID = np.round(np.arange(1.0, 4.001, 0.05), 2)


def _crps_k(g, samples, model, h, k):
    v = []
    for _, r in g.iterrows():
        s = samples[(model, h, r["origin"])].astype(float)
        s = np.maximum(np.median(s) + k * (s - np.median(s)), r["f0"])
        v.append(crps_sample(s, r["y"]))
    return float(np.mean(v))


def fit_k_crps(g, samples, model, h):
    c = [_crps_k(g, samples, model, h, k) for k in K_GRID]
    return float(K_GRID[int(np.argmin(c))]), c


def calibration(df, model, horizons=HORIZONS_M, samples=None):
    """Per-horizon widening factor for `model`, the rule that decides whether to apply it, and
    split-half checks.

    Trigger (pre-registered): 80% coverage below 0.70 or above 0.92.
    Factor: v1 used the coverage-target k (pre-registered); v2 uses the k in [1, 4] that
    minimises mean CRPS over the horizon's folds (METHODS section 9: the coverage-target k
    made the pre-registered primary metric worse). Both are reported."""
    rows = []
    for h in horizons:
        g = df[(df.model == model) & (df.h == h)].sort_values("origin")
        if g.empty:
            continue
        c80 = float(g.cov80.mean())
        k_cov = fit_k(g)
        half = len(g) // 2
        first, second = g.iloc[:half], g.iloc[half:]
        row = dict(model=model, h=h, n=len(g), cov80_raw=c80, k_coverage=k_cov,
                   apply=bool(c80 < 0.70 or c80 > 0.92),
                   k_coverage_first_half=fit_k(first) if half >= 3 else np.nan,
                   cov80_second_half_raw=float(second.cov80.mean()),
                   cov80_second_half_with_k_first=coverage_scaled(second, fit_k(first), 80) if half >= 3 else np.nan)
        if samples is not None:
            k_c, curve = fit_k_crps(g, samples, model, h)
            row.update(k_crps=k_c, crps_raw=curve[0], crps_with_k_crps=min(curve),
                       crps_with_k_coverage=_crps_k(g, samples, model, h, k_cov),
                       cov80_with_k_crps=coverage_scaled(g, k_c, 80))
            if half >= 3:
                k1, _ = fit_k_crps(first, samples, model, h)
                row.update(k_crps_first_half=k1, crps_second_half_raw=_crps_k(second, samples, model, h, 1.0),
                           crps_second_half_with_k_first=_crps_k(second, samples, model, h, k1))
            row["k_fit"] = k_c
        else:
            row["k_fit"] = k_cov
        rows.append(row)
    return pd.DataFrame(rows)


def widen(samples, k, f0=None):
    med = np.median(samples, axis=0)
    out = med + k * (samples - med)
    if f0 is not None:
        out = np.maximum(out, f0)
    return out
