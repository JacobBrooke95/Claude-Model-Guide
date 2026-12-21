"""2027 outlook from the CURRENT live model (v3e), extended past the first release by simulation.

    cd forecast && python3 research/2027/data_crunch/outlook_2027.py [--origin 2026-12-21] [--paths 20000]

Writes only into research/2027/data_crunch/ (outlook_results.json, outlook_tables.md).
Never writes output/, history/, forecast_log.csv or overlay_log.csv; never edits engine code.

What is the model and what is the simulation
--------------------------------------------
MODEL (unchanged, imported): `engine.forecast.forecast` with the exact live.py configuration
(stage-1b cadence weibull|changepoint|w0.0|hl0.75, signals on, absence off, sig_recent, same_day,
30% EWMA pool for Opus/Sonnet/Haiku, 4 MCMC chains). It gives, per family, the daily pmf of the
NEXT release over 400 days from the origin (to 2028-01-24), which covers all of calendar 2027.

SIMULATION (mine, documented here and in outlook.md):
 1. First release per family: drawn from the model's full pmf (cadence + day modifiers + signals + EWMA).
    Mass beyond 400 days = "no release before 2028-01-25".
 2. Parameter coupling: each path then picks one cadence posterior draw theta_i (mu_f, beta, sigma from the
    4 chains the model fitted at the origin) with probability proportional to p_i(T1), the cadence-only
    conditional pmf of that draw (with the same weekday/holiday modifiers) at the drawn first date. This is
    Bayes' rule: a path whose first release came late is more likely to live in a slow-cadence draw.
 3. Later releases: gaps from that draw's Weibull renewal, log-scale m = mu_f + beta*z with z = 0 (the
    change-point trend is flat after 2025-06-01, as in the model), shape 1/sigma, simulated day by day with
    the model's weekday profile and holiday/Thanksgiving/election factors (0.25) as proportional-hazard
    multipliers -- the same day modifiers the model applies to the first release. No signals, no EWMA and no
    learning beyond step 2 for the second and later releases (the model has nothing to say about them).
 4. Families are independent clocks (the model's per-family numbers). Fable and Mythos have co-launched
    three times out of three GA releases, so totals are also given under a "shared Fable/Mythos clock"
    variant: Mythos is given Fable's simulated dates (the engine's own aggregate convention).
 5. Generation 6: `engine.params.generation_clock` (the model's parameter layer; log-t on 4 generation gaps).
    For labelling simulated releases a gen-6 debut date is drawn from that clock independently of the
    family clocks (an assumption), and a release on/after it counts as 6.x.
 7. Scenario S3 (mine): later gaps shrink at -0.31 log-units a year from the origin (the pooled post-2025-06 slope in
    diagnostics D7, 80% interval -0.61 to -0.16), instead of the model's flat post-change-point level.
 6. Overlay: `opus-pause-2026-12` from data/overlays.json applied with tools/overlay.py's own m(d) to the
    Opus first-release pmf (400 days, not 180). Scenario S1 (mine, not approved anywhere) applies the same
    multiplier to Fable and Mythos; S2 (mine) holds x0.66 on all three frontier families to 2027-02-28.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import replace
from datetime import date, timedelta

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FC = os.path.abspath(os.path.join(HERE, "..", "..", ".."))       # forecast/
sys.path.insert(0, FC)
sys.path.insert(0, os.path.join(FC, "tools"))

from engine.cadence import _sf, _trend_z                         # noqa: E402
from engine.data import FAMILIES, d, family_history, load_competitors, load_releases, load_signals  # noqa: E402
from engine.forecast import Config, FitCache, forecast, H        # noqa: E402
from engine.modifiers import day_multipliers                     # noqa: E402
from engine import params as P                                   # noqa: E402
import overlay as OV                                             # noqa: E402

YEAR_START, YEAR_END = pd.Timestamp("2027-01-01"), pd.Timestamp("2027-12-31")
QUARTERS = [("Q1", "2027-01-01", "2027-03-31"), ("Q2", "2027-04-01", "2027-06-30"),
            ("Q3", "2027-07-01", "2027-09-30"), ("Q4", "2027-10-01", "2027-12-31")]
SIM_DAYS = 900   # day grid for later gaps (origin + 900 > 2029-06): every 2027 release is inside it


def live_config():
    best = pd.read_csv(os.path.join(FC, "output", "tuning_v2_ranking.csv")).config.iloc[0]
    err, trend, w, hl = best.split("|")
    base = Config(err=err, trend=trend, w_wave=float(w[1:]), half_life=None if hl == "hlNone" else float(hl[2:]))
    return best, replace(base, signals=True, absence=False, w_ewma=0.3, n_seeds=4, sig_recent=True, same_day=True)


def per_draw_pmf(post, fam, asof, n, mult):
    """Cadence-only conditional pmf of the next release for every posterior draw (rows), with day modifiers."""
    k = post.cd.families.index(fam)
    last = post.cd.last[fam]
    c = (post.cd.asof - last).days
    zc = _trend_z(last, post.cd.asof, post.cd.trend)
    m = post.mu[:, k] + post.beta * zc
    s = post.sigma_f[:, k]
    ages = c + np.arange(n + 1)
    lx = (np.log(np.maximum(ages, 0.5))[None, :] - m[:, None]) / s[:, None]
    S = _sf(lx, post.err)
    S = S / np.maximum(S[:, :1], 1e-300)
    h = np.clip((S[:, :-1] - S[:, 1:]) / np.maximum(S[:, :-1], 1e-300), 0, 1)
    h2 = 1 - (1 - h) ** mult[None, :n]
    surv = np.cumprod(1 - h2, axis=1)
    prev = np.concatenate([np.ones((len(m), 1)), surv[:, :-1]], axis=1)
    return prev * h2, m, s     # m at z = zc; zc is 0 for every family (all last releases are after 2025-06-01)


def sim_next(rng, start_idx, m, s, mult_long, chunk=2000, accel=0.0):
    """accel (log-units per year, scenario S3 only): the log-scale of a later gap moves by accel x (years from the
    origin to the start of that gap); 0 = the model's flat post-2025 trend."""
    m = m + accel * start_idx / 365.25
    out = np.empty(len(start_idx), dtype=np.int64)
    for a in range(0, len(start_idx), chunk):
        out[a:a + chunk] = _sim_next(rng, start_idx[a:a + chunk], m[a:a + chunk], s[a:a + chunk], mult_long)
    return out


def _sim_next(rng, start_idx, m, s, mult_long):
    """One more release per path: age counts from the previous release (day index start_idx); returns day index
    of the next release (>= start_idx + 1), or a large number if beyond the grid."""
    npath = len(start_idx)
    out = np.full(npath, 10 ** 6)
    ages = np.arange(1, SIM_DAYS + 1)                                   # age in days 1..SIM_DAYS
    # Weibull hazard per age for each path's draw
    lx_prev = (np.log(np.maximum(ages - 1, 0.5))[None, :] - m[:, None]) / s[:, None]
    lx_now = (np.log(ages)[None, :] - m[:, None]) / s[:, None]
    Sp, Sn = _sf(lx_prev, "weibull"), _sf(lx_now, "weibull")
    Sp[:, 0] = 1.0                                                      # survival at age 0 is 1
    h = np.clip((Sp - Sn) / np.maximum(Sp, 1e-300), 0, 1)              # P(release at age a | none before)
    # calendar multiplier for age a = day index start_idx + a
    idx = start_idx[:, None] + ages[None, :]
    ok = idx < len(mult_long)
    mm = np.where(ok, mult_long[np.minimum(idx, len(mult_long) - 1)], 1.0)
    h2 = 1 - (1 - h) ** mm
    u = rng.random((npath, 1))
    surv = np.cumprod(1 - h2, axis=1)
    hit = surv < (1 - u)                                               # first age where cumulative prob > u
    any_hit = hit.any(axis=1)
    first = np.argmax(hit, axis=1)
    out[any_hit] = start_idx[any_hit] + ages[first[any_hit]]
    return out


def apply_overlay(pmf, tail, asof, ov):
    m = np.array([OV.multiplier(ov, (asof + pd.Timedelta(days=i)).date()) for i in range(len(pmf))])
    S_prev = 1.0 - np.concatenate([[0.0], np.cumsum(pmf)[:-1]])
    h = np.clip(np.where(S_prev > 1e-12, pmf / np.maximum(S_prev, 1e-12), 0.0), 0.0, 1 - 1e-12)
    h2 = m * h
    surv = np.cumprod(1 - h2)
    prev = np.concatenate([[1.0], surv[:-1]])
    new = prev * h2
    return new, float(surv[-1])


def scenario_overlay(base_ov, families, hold_end=None):
    ov = json.loads(json.dumps(base_ov))
    if hold_end:
        ov["form"]["hold_end"] = hold_end
    return {f: ov for f in families}


def run(origin, n_paths, seed=12345):
    asof = d(origin)
    rel, comp, sig = load_releases(), load_competitors(), load_signals()
    best, cfg = live_config()
    cache = FitCache()
    fc, info = forecast(rel, comp, sig, asof, cfg, cache, explain=True)
    posts = [cache.cadence(rel, asof, replace(cfg, seed=cfg.seed + k)) for k in range(cfg.n_seeds)]
    mult = day_multipliers(rel, asof, H)
    mult_long = day_multipliers(rel, asof, H + SIM_DAYS + 10)
    days = pd.date_range(asof, periods=H + SIM_DAYS + 10, freq="D")
    y0, y1 = (YEAR_START - asof).days, (YEAR_END - asof).days

    gen_by, gen_info = P.generation_clock(asof, ["2026-12-31", "2027-03-31", "2027-06-30", "2027-09-30", "2027-12-31",
                                                 "2028-06-30"])
    # generation-6 debut date per path, sampled from the clock's conditional cdf (daily grid)
    gdates = pd.date_range(asof, periods=H + SIM_DAYS, freq="D")
    gcdf, _ = P.generation_clock(asof, [str(x.date()) for x in gdates[::7]])
    gcdf = np.array(list(gcdf.values()))

    ovs = {o["id"]: o for o in OV.load()}
    pause = ovs["opus-pause-2026-12"]
    scenarios = {
        "model": {},
        "overlay": {"opus": pause},
        "S1_frontier_overlay": scenario_overlay(pause, ["opus", "fable", "mythos"]),
        "S2_frontier_hold_to_Feb28": scenario_overlay(pause, ["opus", "fable", "mythos"], hold_end="2027-02-28"),
        "S3_gap_trend_continues": {"_accel": -0.31},
    }

    # per-draw cadence pmfs (shared by all scenarios)
    draws = {}
    for f in FAMILIES:
        ps, ms, ss = [], [], []
        for post in posts:
            p, m, s = per_draw_pmf(post, f, asof, H, mult)
            ps.append(p); ms.append(m); ss.append(s)
        draws[f] = (np.vstack(ps), np.concatenate(ms), np.concatenate(ss))

    results = {"origin": str(asof.date()), "config": best, "n_paths": n_paths, "model_version": "v3e (live.py config)",
               "generation_clock": dict(prob_by=gen_by, **gen_info), "cadence_params": info.get("cadence"),
               "first_release_model": {}, "scenarios": {}}
    for f in FAMILIES + ["frontier", "any"]:
        p, t = fc[f]
        cdf = np.cumsum(p)
        results["first_release_model"][f] = dict(
            p_by_2026_12_31=float(cdf[(pd.Timestamp("2026-12-31") - asof).days]),
            p_by_2027_12_31=float(cdf[y1]), tail_beyond_400d=t,
            median=str((asof + pd.Timedelta(days=int(np.searchsorted(cdf, .5)))).date()))

    for sname, ovmap in scenarios.items():
        rng = np.random.default_rng(seed)       # common random numbers across scenarios
        sim = {}
        accel = ovmap.pop("_accel", 0.0) if isinstance(ovmap, dict) else 0.0
        for f in FAMILIES:
            p, t = fc[f]
            if f in ovmap:
                p, t = apply_overlay(p, t, asof, ovmap[f])
            probs = np.concatenate([p, [max(t, 0.0)]])
            probs = probs / probs.sum()
            first = rng.choice(len(probs), size=n_paths, p=probs)            # index H = beyond horizon
            dp, m_all, s_all = draws[f]
            # posterior draw | first date (Bayes weights); beyond-horizon paths weight by survival
            surv_end = 1 - dp.sum(axis=1)
            W = np.clip(np.concatenate([dp, surv_end[:, None]], axis=1), 0, None)   # (ndraw, H+1)
            pick = np.empty(n_paths, dtype=int)
            for j in np.unique(first):
                sel = np.where(first == j)[0]
                w = W[:, j]
                w = w / w.sum() if w.sum() > 0 else np.full(len(w), 1 / len(w))
                pick[sel] = rng.choice(len(w), size=len(sel), p=w)
            m, s = m_all[pick], s_all[pick]
            rel_days = [np.where(first < H, first, 10 ** 6)]
            cur = rel_days[0].copy()
            for _ in range(8):                                               # up to 9 releases per family
                alive = cur <= y1
                nxt = np.full(n_paths, 10 ** 6)
                if alive.any():
                    nxt[alive] = sim_next(rng, cur[alive], m[alive], s[alive], mult_long, accel=accel)
                rel_days.append(nxt)
                cur = nxt
            sim[f] = np.vstack(rel_days).T                                   # (paths, 9) day indices
        # gen-6 debut per path
        ug = rng.random(n_paths)
        gidx = np.searchsorted(gcdf, ug) * 7                                  # weekly grid, day index
        gidx = np.where(ug > gcdf[-1], 10 ** 6, gidx)
        results["scenarios"][sname] = summarize(sim, y0, y1, asof, gidx, days)
    return results


def _date(asof, i):
    return None if i >= 10 ** 5 else str((asof + pd.Timedelta(days=int(i))).date())


def summarize(sim, y0, y1, asof, gidx, days):
    out = {"families": {}, "totals": {}}
    in_year = {f: ((sim[f] >= y0) & (sim[f] <= y1)) for f in sim}
    counts = {f: in_year[f].sum(axis=1) for f in sim}
    for f in sim:
        c = counts[f]
        first, second = sim[f][:, 0], sim[f][:, 1]
        dist = {str(k): float(np.mean(c == k)) for k in range(0, 7)}
        q = {}
        for qn, a, b in QUARTERS:
            ia, ib = (pd.Timestamp(a) - asof).days, (pd.Timestamp(b) - asof).days
            q[qn] = float(np.mean(((sim[f] >= ia) & (sim[f] <= ib)).any(axis=1)))
        out["families"][f] = dict(
            mean=float(c.mean()), median=float(np.median(c)), p10=float(np.percentile(c, 10)),
            p90=float(np.percentile(c, 90)), dist=dist, p_ge1=float(np.mean(c >= 1)), p_ge2=float(np.mean(c >= 2)),
            p_ge3=float(np.mean(c >= 3)),
            next_median=_date(asof, np.median(first)), next_q10=_date(asof, np.percentile(first, 10)),
            next_q90=_date(asof, np.percentile(first, 90)),
            second_median=_date(asof, np.median(second)), second_q10=_date(asof, np.percentile(second, 10)),
            second_q90=_date(asof, np.percentile(second, 90)),
            p_next_in_2026=float(np.mean(first < y0)), quarters=q,
            p_any_6x_in_2027=float(np.mean((in_year[f] & (sim[f] >= gidx[:, None])).any(axis=1))))
    # totals: independent clocks, and shared Fable/Mythos clock (Mythos takes Fable's dates)
    for label, fams in (("independent", FAMILIES), ("shared_fable_mythos", FAMILIES)):
        if label == "independent":
            tot = sum(counts[f] for f in fams)
            alld = np.hstack([np.where(in_year[f], sim[f], -1) for f in fams])
        else:
            tot = sum(counts[f] for f in fams if f != "mythos") + counts["fable"]
            alld = np.hstack([np.where(in_year[f], sim[f], -1) for f in fams if f != "mythos"])
        nd = np.array([len(set(r[r >= 0].tolist())) for r in alld])             # distinct release days
        frontier = (sum(counts[f] for f in ("opus", "fable", "mythos")) if label == "independent"
                    else counts["opus"] + 2 * counts["fable"])
        q = {}
        for qn, a, b in QUARTERS:
            ia, ib = (pd.Timestamp(a) - asof).days, (pd.Timestamp(b) - asof).days
            q[qn] = float(np.mean(((alld >= ia) & (alld <= ib)).any(axis=1)))
        sixx = np.hstack([np.where(in_year[f] & (sim[f] >= gidx[:, None]), 1, 0) for f in fams
                          if not (label != "independent" and f == "mythos")])
        out["totals"][label] = dict(
            models_mean=float(tot.mean()), models_p10=float(np.percentile(tot, 10)), models_median=float(np.median(tot)),
            models_p90=float(np.percentile(tot, 90)),
            models_dist={str(k): float(np.mean(tot == k)) for k in range(0, 25)},
            release_days_mean=float(nd.mean()), release_days_p10=float(np.percentile(nd, 10)),
            release_days_median=float(np.median(nd)), release_days_p90=float(np.percentile(nd, 90)),
            frontier_models_mean=float(frontier.mean()), quarters_any=q,
            p_any_6x_release_in_2027=float(np.mean(sixx.sum(axis=1) > 0)))
    out["gen6_debut_in_2027_clock"] = float(np.mean((gidx >= y0) & (gidx <= y1)))
    return out


def tables(res):
    L = []
    o = res["origin"]
    L.append(f"Origin {o}; config {res['config']}; {res['n_paths']} paths per scenario.\n")
    L.append("### Model only: first (next) release per family, straight from the model pmf\n")
    L.append("| Family | P(next by 2026-12-31) | P(next by 2027-12-31) | Median of next | Mass beyond 400 d |")
    L.append("|---|---|---|---|---|")
    for f, v in res["first_release_model"].items():
        L.append(f"| {f} | {v['p_by_2026_12_31']:.1%} | {v['p_by_2027_12_31']:.1%} | {v['median']} | {v['tail_beyond_400d']:.2%} |")
    g = res["generation_clock"]["prob_by"]
    L.append(f"\nGeneration clock (model parameter layer): P(gen 6 by 2026-12-31) {g['2026-12-31']:.1%}, by 2027-06-30 "
             f"{g['2027-06-30']:.1%}, by 2027-12-31 {g['2027-12-31']:.1%}, by 2028-06-30 {g['2028-06-30']:.1%}; "
             f"P(debut inside 2027) = {g['2027-12-31'] - g['2026-12-31']:.1%}.\n")
    for sname, S in res["scenarios"].items():
        L.append(f"### Scenario `{sname}`: calendar 2027 (simulation)\n")
        L.append("| Family | Mean # in 2027 | 80% range | P(0) | P(≥1) | P(≥2) | P(≥3) | Next: median (80%) | Next-but-one: median (80%) | P(next lands in 2026) | Q1 | Q2 | Q3 | Q4 | P(a 6.x of this family in 2027) |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for f, v in S["families"].items():
            q = v["quarters"]
            L.append(f"| {f} | {v['mean']:.2f} | {v['p10']:.0f}–{v['p90']:.0f} | {v['dist']['0']:.1%} | {v['p_ge1']:.1%} | "
                     f"{v['p_ge2']:.1%} | {v['p_ge3']:.1%} | {v['next_median']} ({v['next_q10']} – {v['next_q90']}) | "
                     f"{v['second_median']} ({v['second_q10']} – {v['second_q90']}) | {v['p_next_in_2026']:.1%} | "
                     f"{q['Q1']:.0%} | {q['Q2']:.0%} | {q['Q3']:.0%} | {q['Q4']:.0%} | {v['p_any_6x_in_2027']:.1%} |")
        L.append("")
        L.append("| Totals | Models in 2027: mean | median (80%) | Distinct release days: mean | median (80%) | Frontier models (Opus+Fable+Mythos) mean | P(any release) Q1 | Q2 | Q3 | Q4 | P(any 6.x release in 2027) |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for lab, t in S["totals"].items():
            q = t["quarters_any"]
            L.append(f"| {lab} | {t['models_mean']:.1f} | {t['models_median']:.0f} ({t['models_p10']:.0f}–{t['models_p90']:.0f}) | "
                     f"{t['release_days_mean']:.1f} | {t['release_days_median']:.0f} ({t['release_days_p10']:.0f}–{t['release_days_p90']:.0f}) | "
                     f"{t['frontier_models_mean']:.1f} | {q['Q1']:.1%} | {q['Q2']:.1%} | {q['Q3']:.1%} | {q['Q4']:.1%} | {t['p_any_6x_release_in_2027']:.1%} |")
        L.append(f"\nGen-6 debut inside 2027 (clock draw used for labelling): {S['gen6_debut_in_2027_clock']:.1%}.\n")
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--origin", default="2026-12-21")
    ap.add_argument("--paths", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=12345)
    a = ap.parse_args()
    res = run(a.origin, a.paths, a.seed)
    tag = "" if a.seed == 12345 else f"_seed{a.seed}"
    json.dump(res, open(os.path.join(HERE, f"outlook_results{tag}.json"), "w"), indent=1, default=float)
    t = tables(res)
    open(os.path.join(HERE, f"outlook_tables{tag}.md"), "w").write(t)
    print(t)
