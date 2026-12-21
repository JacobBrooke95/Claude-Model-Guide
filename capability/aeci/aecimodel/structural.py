"""The structural coupling: internal frontier path -> internal-to-public lag -> family offset
-> release value; released frontier = running maximum of release values.

A release at public date D in family F has
    V = I(D - L) - O_F + e,
where I is the internal-frontier path (known history before the origin, simulated after),
L the internal-to-public lag (resampled from observed lags), O_F >= 0 the family's offset
below the internal frontier at the release's internal date (resampled from observed offsets,
each with its mapping sd), and e ~ N(0, VALUE_SD) the value noise (rounding, refits).
A released model is an internal model, so V never exceeds I(D - L) (v2: v1 let the noise
push it above, giving negative gaps).

For the first post-pause release of Opus, Fable and Sonnet a share P_FREEZE_BY_FAMILY of paths
(0 for every family since v3.2) evaluate I at min(D - L, PAUSE_DATE): the release is a checkpoint frozen when the general
release of frontier models was paused (the 11-30 essay), not a later one. (v2 adds Sonnet: a
Sonnet above the released frontier would itself be a new frontier model.)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import backtest as bt
from .candidates import ENS_MEMBERS, Mixture, Obs, all_candidates
from .common import DATA_CUTOFF, HORIZONS_M, add_months, to_date, yr

VALUE_SD = 1.0
P_FREEZE = 0.5
# v3.2 (judgement, METHODS section 9 item 20): case (a), 'the Nov 2026 internal model ships', has weight 0 for
# every family. That model is Model 7, and Anthropic's Dec 10 risk update says "we have not publicly deployed this
# model and do not plan to"; for Opus and Sonnet the first post-pause release has also already happened. The v3.1
# weights are kept for the overlay test and the Fable sensitivity.
P_FREEZE_V31 = {"opus": 0.5, "fable": 0.5, "sonnet": 0.10}
P_FREEZE_BY_FAMILY = {"opus": 0.0, "fable": 0.0, "sonnet": 0.0}
PAUSE_DATE = "2026-11-30"
FRONTIER_FAMS = ("opus", "fable")
FREEZE_FAMS = ("opus", "fable", "sonnet")
CADENCE_SIGMA = 0.418   # the release forecaster's shared lognormal gap sigma on 2026-12-05; backtests only, kept
                        # so their numbers do not move (the live simulation reads the current value)


def release_value(I_at, O, rng):
    """V = I - O + e, never above I (a released model is one of the internal models)."""
    return np.minimum(I_at - O + rng.standard_normal(len(I_at)) * VALUE_SD, I_at)


# ----------------------------------------------------------------------------------------
# internal-frontier paths


def k_of_h(h_years, kmap):
    """Calibration factor by horizon (years), interpolated linearly between tested horizons,
    held at the longest tested horizon's value beyond it, 1 before the shortest."""
    hs = np.array(sorted(kmap)) / 12.0
    ks = np.array([kmap[h] for h in sorted(kmap)])
    hs = np.concatenate([[0.0], hs])
    ks = np.concatenate([[1.0], ks])
    return np.interp(h_years, hs, ks)


def internal_paths(obs: Obs, grid, n, rng, kmap=None, model=None):
    """Joint paths of I on `grid` (decimal years, >= origin). kmap: {h_months: k} widening."""
    cands = all_candidates()
    if model is None or model == "ens":
        m = Mixture([cands[k] for k in ENS_MEMBERS], name="ens")
    else:
        m = cands[model]
    P = m.sample(obs, np.asarray(grid, float), n, rng)
    if kmap:
        k = k_of_h(np.asarray(grid) - obs.origin, kmap)
        med = np.median(P, axis=0)
        P = med + k[None, :] * (P - med)
        P = np.maximum.accumulate(np.maximum(P, obs.frontier), axis=1)
    return P


class PathLookup:
    """I(t) per row: the known frontier step function before the origin, the path after."""

    def __init__(self, obs: Obs, grid, paths):
        self.obs, self.grid, self.paths = obs, np.asarray(grid, float), paths
        self.g0 = np.concatenate([[obs.origin], self.grid])

    def at(self, t):
        """t: array (n,) of times, one per row."""
        t = np.asarray(t, float)
        n = self.paths.shape[0]
        out = np.empty(n)
        before = t <= self.obs.origin
        if before.any():
            ti = t[before]
            idx = np.searchsorted(self.obs.rec_t, ti, side="right") - 1
            out[before] = np.where(idx >= 0, self.obs.rec_y[np.maximum(idx, 0)], self.obs.rec_y[0])
        after = ~before
        if after.any():
            rows = np.where(after)[0]
            full = np.c_[np.full(n, self.obs.frontier), self.paths]
            pos = np.clip(np.searchsorted(self.g0, t[after]) , 1, len(self.g0) - 1)
            t0, t1 = self.g0[pos - 1], self.g0[pos]
            w = np.clip((t[after] - t0) / np.maximum(t1 - t0, 1e-9), 0, 1)
            out[after] = full[rows, pos - 1] * (1 - w) + full[rows, pos] * w
        return out


# ----------------------------------------------------------------------------------------
# offsets and lags


DISCLOSED_FROM = 2026.58   # 2026-08-01: from here on the post shows unreleased internal models
SMALL_N_SD = {"opus": 1.5, "fable": 1.5, "sonnet": 2.0, "haiku": 3.0}
RHO = 0.5                  # release-date correlation between families (judgement; sensitivity 0 / 0.5 / 1)


def offset_pool(fam_points: pd.DataFrame, family, before_t=None, eci_extra_sd=0.0):
    """(offsets, sds) for a family group, from models public before `before_t` (decimal year).

    v3 (independent review, blocker 1):
      Opus/Fable: before Aug 2026 the internal frontier IS the released models, so a record
        release has offset 0 by construction. Those structural zeros are dropped; kept are
        offsets measured while internal models are disclosed (internal date from Aug 2026) and
        the deliberately sub-frontier releases (offset > 0, e.g. Opus 4.7, 4.8).
      Sonnet: releases from 2026 only (in 2024-25 Sonnet was the flagship).
      Haiku: all (two models).
    The no-thinking configuration is never used. Each offset's sd includes its mapping sd and,
    for models without a post internal date, the spread over the observed lags."""
    d = fam_points[~fam_points.name.str.contains("no thinking")].copy()
    if before_t is not None:
        d = d[[yr(p) < before_t for p in d.public_date]]
    if family in FRONTIER_FAMS:
        d = d[d.family.isin(FRONTIER_FAMS) & (d.t_internal >= 2025.0)
              & ((d.t_internal >= DISCLOSED_FROM) | (d.offset > 1e-9))]
    elif family == "sonnet":
        d = d[(d.family == "sonnet") & (d.t_internal >= 2026.0)]
    else:
        d = d[d.family == family]
    sd = d.sd.values.astype(float)
    sd = np.where(d.source.str.startswith("public ECI").values, np.sqrt(sd ** 2 + eci_extra_sd ** 2), sd)
    lag_sd = d["offset_lag_sd"].fillna(0).values.astype(float) if "offset_lag_sd" in d else 0.0
    return d.offset.values.astype(float), np.sqrt(sd ** 2 + lag_sd ** 2)


def sample_offsets(offs, sds, n, rng, small_n_sd=0.0):
    if len(offs) == 0:
        return np.maximum(rng.standard_normal(n) * max(small_n_sd, 2.0), 0.0)
    i = rng.integers(0, len(offs), n)
    o = offs[i] + rng.standard_normal(n) * np.sqrt(sds[i] ** 2 + small_n_sd ** 2)
    return np.maximum(o, 0.0)


def lag_pool(models: pd.DataFrame, before_t=None):
    r = models[(models.kind == "released") & (models.release_id != "claude2")]
    if before_t is not None:
        r = r[r.t_public < before_t]
    lags = r.lag_days.values.astype(float)
    return lags if len(lags) else np.array([7.0])


# ----------------------------------------------------------------------------------------
# live simulation


def simulate_releases(look: PathLookup, rel_model, fam_points, models, n, rng, horizon_end,
                      variant="model", rho=RHO, eci_extra_sd=0.0, p_freeze=None):
    """Successive releases per family up to horizon_end: dict fam -> list of (D, V, te).

    The first release dates of the four families are drawn jointly (Gaussian copula, one
    common factor, correlation `rho`), each margin the release forecaster's own distribution:
    variant 'model' = the model line; 'pause' = the 11-30 pause applied to Opus, Fable and
    Sonnet together (the Opus judgement overlay's hazard form; for Opus it reproduces the
    published overlay curve). p_freeze = share of first Opus/Fable/Sonnet releases that are the
    checkpoint frozen at the pause (case a); the rest are case b (a later checkpoint)."""
    from .releases import build_pause_cdfs, sample_joint
    t0 = rel_model.t_as_of()
    lags = lag_pool(models)
    pause = yr(PAUSE_DATE)
    if variant == "pause" and "opus_pause" not in rel_model.cdf:
        if rel_model.overlay is None:
            raise ValueError("no active pause overlay in the release forecast: there is no pause variant to simulate")
        rel_model.cdf.update(build_pause_cdfs(rel_model))
    keys = {f: (f + "_pause" if variant == "pause" and f != "haiku" else f) for f in ("opus", "sonnet", "fable", "haiku")}
    first = sample_joint(rel_model, keys, n, rng, rho)
    out = {}
    for fam in ("opus", "sonnet", "fable", "haiku"):
        offs, sds = offset_pool(fam_points, fam, eci_extra_sd=eci_extra_sd)
        D = t0 + first[fam] / 365.0
        seq = []
        k = 0
        alive = np.ones(n, bool)
        while alive.any() and k < 12:
            L = rng.choice(lags, n) / 365.0
            te = D - L
            if k == 0 and fam in FREEZE_FAMS:
                pf = P_FREEZE_BY_FAMILY.get(fam, P_FREEZE) if p_freeze is None else (
                    p_freeze.get(fam, P_FREEZE) if isinstance(p_freeze, dict) else p_freeze)
                frz = rng.random(n) < pf
                te = np.where(frz, np.minimum(te, pause), te)
            O = sample_offsets(offs, sds, n, rng, SMALL_N_SD.get(fam, 0.0))
            I_te = look.at(te)
            V = release_value(I_te, O, rng)
            if k == 0 and fam in FREEZE_FAMS:
                V = np.where(frz, I_te, V)    # case a: the internal model frozen at the pause ships as is
            seq.append((D.copy(), V, te))
            D = D + rel_model.sample_gaps(fam, n, rng) / 365.0
            alive = D <= horizon_end
            k += 1
        out[fam] = seq
    return out


def released_frontier_paths(rel_sims, r0, grid):
    n = rel_sims["opus"][0][0].shape[0]
    R = np.full((n, len(grid)), r0, float)
    for fam, seq in rel_sims.items():
        for D, V, _ in seq:
            for j, T in enumerate(grid):
                m = D <= T
                R[m, j] = np.maximum(R[m, j], V[m])
    return R


# ----------------------------------------------------------------------------------------
# backtests


def _fit_paths(models, cutoff_t, grid, n, rng):
    ob = bt.obs_at(models.t_internal.values, models.aeci.values, models.loss.values, cutoff_t)
    if len(ob.rec_t) < 4:
        return None, None
    P = internal_paths(ob, grid, n, rng)
    return ob, PathLookup(ob, grid, P)


def backtest_next_release(models, fam_points, rng, leads=(1, 3), n=2000):
    """Every released model in the post with a family predecessor in the post, at 1 and 3
    months before its public date (release date given). Information: models internally dated
    before the origin, never the target itself. (Lead 0 is not run: with insider information
    the target already exists internally on its release day; see METHODS section 9.)"""
    rel = models[models.kind == "released"].sort_values("t_public")
    rows = []
    for _, tgt in rel.iterrows():
        fam = tgt.family
        if fam not in ("opus", "sonnet", "fable"):
            continue
        for lead in leads:
            o = add_months(tgt.public_date, -lead)
            to = yr(o)
            prev = rel[(rel.family == fam) & (rel.t_public < to) & (rel.name != tgt["name"])]
            if prev.empty:
                continue
            prev = prev.iloc[-1]
            cutoff = to
            D = tgt.t_public
            grid = np.unique(np.r_[np.arange(cutoff + 7 / 365, D + 1e-9, 7 / 365), D])
            info = models[models.name != tgt["name"]]
            known = info[info.t_internal < cutoff]
            if len(known) < 4:
                continue
            ob, look = _fit_paths(info, cutoff, grid, n, rng)
            if ob is None:
                continue
            lags = lag_pool(models, before_t=to)
            L = rng.choice(lags, n) / 365.0
            offs, sds = offset_pool(fam_points, fam, before_t=to)
            O = sample_offsets(offs, sds, n, rng, SMALL_N_SD.get(fam, 0.0))
            V = release_value(look.at(D - L), O, rng)
            # released records (public dates) for the two-line baseline
            pub = rel[rel.t_public < to]
            prt, pry = bt.Obs(pub.t_public.values, pub.aeci.values, to).rec_t, bt.Obs(pub.t_public.values, pub.aeci.values, to).rec_y
            w = prt >= to - 1.0
            if w.sum() < 2:
                w[-2:] = True
            slope = np.polyfit(prt[w], pry[w], 1)[0] if w.sum() >= 2 else 0.0
            s = bt.score_row(V, tgt.aeci)
            rows.append(dict(target=tgt["name"], family=fam, lead_m=lead, origin=o, actual=tgt.aeci,
                             structural_median=s["median"], structural_crps=s["crps"], cov50=s["cov50"],
                             cov80=s["cov80"], cov95=s["cov95"], width80=s["width80"],
                             prev_family=prev.aeci, twoline=prev.aeci + slope * (D - prev.t_public),
                             released_frontier=float(pub.aeci.max()), internal_known=float(known.aeci.max()),
                             n_offsets=len(offs)))
    df = pd.DataFrame(rows)
    for c in ("structural_median", "prev_family", "twoline", "released_frontier", "internal_known"):
        df[f"err_{c}"] = df.actual - df[c]
    return df


def backtest_released(models, rng, n=2000):
    """Released frontier R(o+h) with insider information (models internally dated before o).
    Variant 'dates_given': the actual release dates are known; 'cadence': each family releases
    on a lognormal-gap renewal process (the release forecaster's cadence backbone), and
    internally known but unreleased models ship with the probability implied by the empirical
    lag distribution."""
    rel = models[models.kind == "released"].copy()
    fam_pts = None
    rows = []
    cutoff = yr(DATA_CUTOFF)
    for o in bt.origins():
        to = yr(o)
        hs = [h for h in HORIZONS_M if yr(add_months(o, h)) <= cutoff + 1e-9]
        if not hs:
            continue
        Ts = np.array([yr(add_months(o, h)) for h in hs])
        grid = np.unique(np.r_[np.arange(to + 7 / 365, Ts.max() + 1e-9, 7 / 365), Ts])
        ob, look = _fit_paths(models, to, grid, n, rng)
        if ob is None or len(bt.Obs(rel.t_public.values, rel.aeci.values, to).rec_t) < 4:
            continue
        pub = rel[rel.t_public < to]
        r0 = float(pub.aeci.max())
        lags = lag_pool(models, before_t=to)
        # offsets from models public before o, internal frontier measured from the post
        if fam_pts is None:
            fam_pts = _offsets_from_post(models)
        offs_all = fam_pts[fam_pts.t_public < to]
        known_unrel = rel[(rel.t_internal < to) & (rel.t_public >= to)]
        future = rel[(rel.t_public >= to)]
        for j, (h, T) in enumerate(zip(hs, Ts)):
            truth = float(rel[rel.t_public <= T + 1e-9].aeci.max())
            # dates given
            Rg = np.full(n, r0)
            for _, f in future[future.t_public <= T + 1e-9].iterrows():
                if f.t_internal < to:
                    V = np.full(n, f.aeci)
                else:
                    L = rng.choice(lags, n) / 365.0
                    oo = _pool(offs_all, f.family)
                    O = oo[rng.integers(0, len(oo), n)] if len(oo) else np.zeros(n)
                    V = release_value(look.at(f.t_public - L), O, rng)
                Rg = np.maximum(Rg, V)
            # cadence: per family, lognormal gaps (median of the family's last four gaps, the
            # release forecaster's shared sigma), the first one conditioned on the time elapsed
            Rc = np.full(n, r0)
            for fm in ("opus", "sonnet", "fable"):
                fr = pub[pub.family == fm].t_public.values
                if len(fr) == 0:
                    continue
                gaps = np.diff(fr)[-4:]
                med = float(np.median(gaps)) if len(gaps) else 0.33
                elapsed = to - fr[-1]
                # first gap: inverse-cdf draw from the lognormal truncated below at `elapsed`
                from scipy import stats as _st
                lo = _st.norm.cdf((np.log(max(elapsed, 1e-6)) - np.log(med)) / CADENCE_SIGMA)
                u = lo + rng.random(n) * (1 - lo)
                g = med * np.exp(CADENCE_SIGMA * _st.norm.ppf(np.clip(u, 1e-9, 1 - 1e-9)))
                D = fr[-1] + g
                oo = _pool(offs_all, fm)
                for _k in range(8):
                    m = D <= T + 1e-9
                    if not m.any():
                        break
                    L = rng.choice(lags, n) / 365.0
                    O = oo[rng.integers(0, len(oo), n)] if len(oo) else np.zeros(n)
                    V = release_value(look.at(np.maximum(D - L, to)), O, rng)
                    Rc = np.where(m, np.maximum(Rc, V), Rc)
                    D = D + med * np.exp(CADENCE_SIGMA * rng.standard_normal(n))
            for _, f in known_unrel.iterrows():
                age = (to - f.t_internal) * 365
                rem = lags[lags > age]
                p = float(((rem <= (T - f.t_internal) * 365).mean())) if len(rem) else 1.0
                ship = rng.random(n) < p
                Rc = np.where(ship, np.maximum(Rc, f.aeci), Rc)
            for var, R in (("structural_dates_given", Rg), ("structural_cadence", Rc)):
                s = bt.score_row(R, truth)
                rows.append(dict(model=var, h=h, origin=o, target_date=add_months(o, h), y=truth, f0=r0,
                                 **{k_: v for k_, v in s.items() if k_ != "q"},
                                 **{f"q{int(p_ * 1000):03d}": v for p_, v in zip(bt.QPROBS, s["q"])}))
    df = pd.DataFrame(rows)
    df["err"] = df.y - df["median"]
    return df


def _offsets_from_post(models):
    rel = models[(models.kind == "released") & ~models.name.str.contains("no thinking")]
    rows = []
    for _, r in rel.iterrows():
        I = float(models.aeci[models.t_internal <= r.t_internal + 1e-9].max())
        rows.append(dict(family=r.family, t_public=r.t_public, offset=I - r.aeci))
    return pd.DataFrame(rows)


def _pool(offs_df, fam):
    if fam in FRONTIER_FAMS:
        return offs_df[offs_df.family.isin(FRONTIER_FAMS)].offset.values
    v = offs_df[offs_df.family == fam].offset.values
    return v if len(v) else offs_df.offset.values
