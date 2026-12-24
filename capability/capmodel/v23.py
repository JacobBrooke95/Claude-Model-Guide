"""cap-v2.3's layer, unchanged in cap-v2.5: internal-model evidence in the public-ECI forecast, by consuming aeci-v3.2's published
next-release distributions through the pre-registered bridge (capmodel/prereg_v23.py).

Nothing of aeci-v3.2 is re-implemented here: its output JSON and its backtest CSV are read as inputs.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats

from .common import ROOT, AS_OF, load_json, yr, summarize, rng as mkrng
from .trend import crps_sample
from . import bridge as br

AECI_JSON = ROOT / "aeci" / "output" / "aeci_forecast.json"
AECI_BT = ROOT / "aeci" / "output" / "backtest_next_release.csv"
AECI_HISTORY = "capability/aeci/history/predictions_2026-12-21_aeci-v3.2.json"
ENT_TO_AECI = {"opus": "opus", "sonnet": "sonnet", "fable_mythos": "fable"}   # Haiku: aeci-v3.2 publishes no number
T_NOW = yr(AS_OF)
W_POOL = 0.5                                                                    # pre-registered: equal-weight linear pool
LEAD_OF_MONTHS = {1: round(1 / 12, 4), 3: 0.25}
QK = (("lo95", 0.025), ("lo80", 0.10), ("lo50", 0.25), ("median", 0.5), ("hi50", 0.75), ("hi80", 0.90), ("hi95", 0.975))


def load_aeci():
    return load_json(AECI_JSON)


# ------------------------------------------------------------------ sampling aeci-v3.2's published distributions
def sample_quantiles(q: dict, n: int, rng) -> np.ndarray:
    """Draws from a distribution given by its 2.5/10/25/50/75/90/97.5% quantiles: the quantile function is
    taken as piecewise linear in the normal score, extended linearly beyond the outer quantiles."""
    z = np.array([stats.norm.ppf(p) for _, p in QK])
    v = np.array([float(q[k]) for k, _ in QK])
    u = rng.uniform(0.001, 0.999, n)
    zu = stats.norm.ppf(u)
    out = np.interp(zu, z, v)
    lo, hi = zu < z[0], zu > z[-1]
    out[lo] = v[0] + (zu[lo] - z[0]) * (v[1] - v[0]) / (z[1] - z[0])
    out[hi] = v[-1] + (zu[hi] - z[-1]) * (v[-1] - v[-2]) / (z[-1] - z[-2])
    return out


def aeci_next_draws(entry: dict, n: int, rng, case_a_weight=None) -> np.ndarray:
    """aeci-v3.2's graded next-release mixture: case (a) the November internal model ships (a point at its
    value) with the published weight, else case (b) from its published quantiles."""
    w = entry["mixture"]["case_a_weight"] if case_a_weight is None else case_a_weight
    b = sample_quantiles(entry["case_b"]["aeci"], n, rng)
    return np.where(rng.random(n) < w, float(entry["case_a"]["aeci"]), b)


def pool(a, b, w_b, rng):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return np.where(rng.random(a.size) < w_b, b, a)


def condition_on_predecessor(y, prev_draws, meas_sd, rng):
    """cap-v2.5 (capmodel/prereg_v25.py, change 1): draws of the next model's published ECI, given that its true ability
    is above its predecessor's. The predecessor's ability is a draw from Epoch's posterior for it; the next model's is its
    published score plus measurement noise. Draws that break the order are replaced by draws that keep it. Returns
    (conditioned draws, share of the original draws that kept the order)."""
    y = np.asarray(y, float)
    ok = y + meas_sd * rng.standard_normal(y.size) > rng.choice(np.asarray(prev_draws, float), y.size)
    out = y.copy()
    out[~ok] = y[rng.choice(np.flatnonzero(ok), int((~ok).sum()))]
    return out, float(ok.mean())


# ------------------------------------------------------------------ the pre-registered selection backtest
def _stats(s, y):
    s = np.asarray(s, float)
    q = np.quantile(s, [0.5, 0.25, 0.75, 0.10, 0.90, 0.025, 0.975])
    return dict(median=float(q[0]), err=float(y - q[0]), crps=crps_sample(s[:1500], y), in50=int(q[1] <= y <= q[2]),
                in80=int(q[3] <= y <= q[4]), in95=int(q[5] <= y <= q[6]), lo80=float(q[3]), hi80=float(q[4]),
                lo50=float(q[1]), hi50=float(q[2]), lo95=float(q[5]), hi95=float(q[6]))


def _score(rows, key):
    g = [r[key] for r in rows if r.get(key)]
    if not g:
        return None
    e = np.array([x["err"] for x in g])
    out = dict(n=len(g), bias=round(float(e.mean()), 2), mae=round(float(np.abs(e).mean()), 2), rmse=round(float(np.sqrt((e ** 2).mean())), 2))
    if "crps" in g[0]:
        out.update(crps=round(float(np.mean([x["crps"] for x in g])), 3), cov50=round(float(np.mean([x["in50"] for x in g])), 2),
                   cov80=round(float(np.mean([x["in80"] for x in g])), 2), cov95=round(float(np.mean([x["in95"] for x in g])), 2))
    return out


def _paired(rows, a, b, rng, nboot=4000):
    """CRPS(a) - CRPS(b) over folds, bootstrap over target models (a model's folds resampled together)."""
    tg = sorted({r["target"] for r in rows})
    d = {t: [r[a]["crps"] - r[b]["crps"] for r in rows if r["target"] == t] for t in tg}
    allv = np.concatenate([np.asarray(d[t]) for t in tg])
    bs = []
    for _ in range(nboot):
        pick = rng.integers(0, len(tg), len(tg))
        bs.append(np.mean(np.concatenate([np.asarray(d[tg[i]]) for i in pick])))
    return dict(a=a, b=b, n_folds=int(len(allv)), n_targets=len(tg), diff=round(float(allv.mean()), 3),
                lo90=round(float(np.quantile(bs, 0.05)), 3), hi90=round(float(np.quantile(bs, 0.95)), 3),
                a_better_in=int((allv < 0).sum()))


def change_1(rows, summ, pairs):
    """cap-v2.5's pre-registered judgement of change 1: new (B, P) against old (B_old, P_old) on the same folds and draws."""
    r = mkrng("v25-paired")
    pp, pbb = _paired(rows, "P", "P_old", r), _paired(rows, "B", "B_old", r)
    verdict = "hurts" if pp["lo90"] > 0 else "helps" if pp["hi90"] < 0 else "no detectable difference"
    # diagnostic only: successive within-family residuals of the live bridge
    out = {}
    for lab, b in (("all history", br.Bridge(pairs, T_NOW, window=100.0)), ("last 24 months, the live bridge", br.Bridge(pairs, T_NOW))):
        g = b.sample.assign(res=b.res)
        e = [(p, q) for _, f in g.groupby("family") for p, q in zip(f.res[:-1], f.res[1:])]
        out[lab] = dict(n_pairs=len(e), correlation=None if len(e) < 3 else round(float(np.corrcoef(np.array(e).T)[0, 1]), 2))
    with_prev = [x for x in rows if x["prev_eci"] is not None]
    return dict(paired=[pp, pbb], verdict=verdict,
                summary={k: summ["pooled"][k] for k in ("A", "B_old", "B", "P_old", "P")},
                regressions=dict(n_folds=len(with_prev), observed=int(sum(x["y"] < x["prev_eci"] for x in with_prev)),
                                 expected={k: round(float(sum(x["p_below"][k] for x in with_prev)), 2) for k in ("A", "B_old", "B", "P_old", "P")}),
                residual_carry_over=out,
                rule="Pre-registered: 'hurts' if the 90% interval of CRPS(P) - CRPS(P_old) is entirely above zero, 'helps' if entirely below, "
                     "otherwise no detectable difference.")


def selection_backtest(keep: dict, rel: pd.DataFrame, pairs: pd.DataFrame, draws: pd.DataFrame, n_b=4000):
    """B is conditioned on the predecessor (cap-v2.5); B_old and P_old are cap-v2.4's, on the same draws.
    Pre-registration section 4. Folds = aeci-v3.2's next-release folds that cap-v2.2's method also has."""
    abt = pd.read_csv(AECI_BT)
    name_to_id = dict(zip(pairs.post_name, pairs.model_id))
    two = rel[rel.method == "prev_plus_slope"].set_index("fold")["median"]
    rows, skipped = [], []
    for f in abt.itertuples():
        mid = name_to_id.get(f.target)
        lead = LEAD_OF_MONTHS[int(f.lead_m)]
        why = None
        if mid is None:
            why = "no Epoch public ECI for the target"
        elif (mid, lead) not in keep:
            why = "cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history)"
        origin = yr(f.origin)
        bri = br.Bridge(pairs, origin) if why is None else None
        if why is None and not bri.ok:
            why = f"bridge undefined at the origin (only {bri.n} released models with both values in the 24 months before it)"
        if why:
            skipped.append(dict(target=f.target, lead_months=int(f.lead_m), origin=f.origin, reason=why))
            continue
        k = keep[(mid, lead)]
        y = float(pairs.set_index("model_id").eci[mid])
        r = mkrng(f"v23-sel-{mid}-{lead}")
        A = k["samples"][:n_b]
        sd_a = float(f.width80) / (2 * stats.norm.ppf(0.9))
        aeci_draws = f.structural_median + sd_a * r.standard_normal(A.size)
        B0 = bri.sample_eci(aeci_draws, r)
        from_b = r.random(A.size) < W_POOL                       # the pool's A/B choices, shared by the old and new pools
        B, kept = B0, 1.0
        if not k["first_of_family"]:
            B, kept = condition_on_predecessor(B0, draws.loc[k["prev_model_id"]].to_numpy(), k["meas_sd"], mkrng(f"v25-sel-{mid}-{lead}"))
        P0, P = np.where(from_b, B0, A), np.where(from_b, B, A)
        below = lambda s: None if k["first_of_family"] else round(float((s < k["prev_eci"]).mean()), 4)
        fid = f"{mid}|{lead}"
        rows.append(dict(target=f.target, model_id=mid, family=f.family, lead_months=int(f.lead_m), origin=f.origin, y=y,
                         aeci_actual=float(f.actual), aeci_structural_median=float(f.structural_median), aeci_width80=float(f.width80),
                         internal_known=float(f.internal_known), released_frontier=float(f.released_frontier),
                         internal_evidence=bool(f.internal_known > f.released_frontier + 1e-9),
                         bridge_n=bri.n, bridge_b=round(float(bri.coef[1]), 4),
                         prev_model=k["prev_model_id"], prev_eci=k["prev_eci"], share_keeping_order=round(kept, 3),
                         p_below=dict(A=below(A), B_old=below(B0), B=below(B), P_old=below(P0), P=below(P)),
                         A=_stats(A, y), B=_stats(B, y), P=_stats(P, y), B_old=_stats(B0, y), P_old=_stats(P0, y),
                         two_line=dict(median=float(two[fid]), err=float(y - two[fid])) if fid in two.index else None))
    rp = mkrng("v23-paired")
    summ = {}
    for lab, sub in (("pooled", rows), ("1 month", [r for r in rows if r["lead_months"] == 1]), ("3 months", [r for r in rows if r["lead_months"] == 3])):
        summ[lab] = {k: _score(sub, k) for k in ("A", "B", "P", "two_line", "B_old", "P_old")}
    pa = _paired(rows, "A", "P", rp)
    pb = _paired(rows, "B", "P", rp)
    change = change_1(rows, summ, pairs)
    qual = [x for x in (pa, pb) if x["hi90"] < 0]
    if not qual:
        chosen = "P"
        why = ("Neither A nor B beats the equal pool P with a 90%% interval below zero (A - P: %+.3f [%+.3f, %+.3f]; B - P: %+.3f [%+.3f, %+.3f]), "
               "so the pre-registered default, P, is kept." % (pa["diff"], pa["lo90"], pa["hi90"], pb["diff"], pb["lo90"], pb["hi90"]))
    else:
        best = min(qual, key=lambda x: summ["pooled"][x["a"]]["crps"])
        chosen = best["a"]
        why = "%s beats P with a 90%% interval below zero (%+.3f [%+.3f, %+.3f]); the rule selects it." % (chosen, best["diff"], best["lo90"], best["hi90"])
    ie = [r for r in rows if r["internal_evidence"]]
    cov = summ["pooled"]
    why += (" What this comparison does not test: fold-B used the post's after-the-fact scale and today's Epoch fit, and "
            "%d of the %d folds had an internal model above the released frontier. It checks aeci-v3.2's "
            "trend through the bridge, optimistically; it does not validate the internal-model evidence.") % (len(ie), len(rows))
    coverage_note = ("The intervals look too wide on these folds: 80%% coverage is %d/%d for A, %d/%d for B and %d/%d for P, and P's 50%% "
                     "coverage is %.2f (nominal 0.50)." % (round(cov["A"]["cov80"] * cov["A"]["n"]), cov["A"]["n"], round(cov["B"]["cov80"] * cov["B"]["n"]),
                                                          cov["B"]["n"], round(cov["P"]["cov80"] * cov["P"]["n"]), cov["P"]["n"], cov["P"]["cov50"]))
    return dict(coverage_note=coverage_note, not_tested="fold-B used after-the-fact scales: optimistic, and close to silent on the internal models",
        folds=[dict(target=r["target"], model_id=r["model_id"], lead_months=r["lead_months"], origin=r["origin"], y=r["y"],
                    internal_evidence=r["internal_evidence"], internal_known_aeci=r["internal_known"], released_frontier_aeci=r["released_frontier"],
                    bridge_n=r["bridge_n"], bridge_b=r["bridge_b"],
                    A=dict(median=round(r["A"]["median"], 2), err=round(r["A"]["err"], 2), crps=round(r["A"]["crps"], 3), in80=r["A"]["in80"]),
                    B=dict(median=round(r["B"]["median"], 2), err=round(r["B"]["err"], 2), crps=round(r["B"]["crps"], 3), in80=r["B"]["in80"]),
                    P=dict(median=round(r["P"]["median"], 2), err=round(r["P"]["err"], 2), crps=round(r["P"]["crps"], 3), in80=r["P"]["in80"]),
                    prev_model=r["prev_model"], prev_eci=r["prev_eci"], share_keeping_order=r["share_keeping_order"], p_below_predecessor=r["p_below"],
                    B_old=dict(median=round(r["B_old"]["median"], 2), err=round(r["B_old"]["err"], 2), crps=round(r["B_old"]["crps"], 3), in80=r["B_old"]["in80"]),
                    P_old=dict(median=round(r["P_old"]["median"], 2), err=round(r["P_old"]["err"], 2), crps=round(r["P_old"]["crps"], 3), in80=r["P_old"]["in80"]),
                    two_line=None if r["two_line"] is None else dict(median=round(r["two_line"]["median"], 2), err=round(r["two_line"]["err"], 2)))
               for r in rows],
        skipped=skipped, summary=summ, paired=[pa, pb], chosen=chosen, decision=why, change_1=change,
        internal_evidence_folds=dict(
            n=len(ie), targets=sorted({r["target"] + " (%d mo)" % r["lead_months"] for r in ie}),
            scores={k: _score(ie, k) for k in ("A", "B", "P", "two_line")},
            note="Folds whose origin already had an internal model above the released frontier (treating the post's values as known at "
                 "their internal dates; in real time none was known before 2026-12-04). Too few to test anything."),
        design="Pre-registration section 4. aeci-v3.2's next-release backtest folds (leads 1 and 3 months, release date given), matched "
               "to cap-v2.2's release folds at leads of 1/12 and 1/4 year (origins within three days of each other). B: a normal with "
               "aeci-v3.2's fold median and sd = width80 / 2.563 (aeci-v3.2 stores no fold draws), through a bridge refitted on released "
               "models in the 24 months before the origin. The folds have no case (a) (the November internal model ships); aeci-v3.2 gives "
               "that case weight 0 live too. Targets are on today's Epoch fit and the post's after-the-fact AECI scale, so the test is optimistic for B (aeci-v3.2's "
               "own caveat). Opus 4.1 is scored without thinking in the post and with it by Epoch, which handicaps B on those folds; they "
               "are kept.")


# ------------------------------------------------------------------ next-release table at 0/1/3/6/12 months
def release_table(rel: pd.DataFrame, rel_extra: pd.DataFrame, sel: dict):
    """cap-v2.2 vs the two-line rule vs cap-v2.5 on every cap-v2.2 release fold. cap-v2.5 differs from cap-v2.2 only on
    folds where the selection backtest has a bridged aeci-v3.2 distribution; there it takes the selected candidate."""
    allr = pd.concat([rel, rel_extra[~rel_extra.fold.isin(rel.fold)]], ignore_index=True)
    chosen = sel["chosen"]
    sub = {f"{f['model_id']}|{LEAD_OF_MONTHS[f['lead_months']]}": f for f in sel["folds"]}
    out = []
    for ld in sorted(allr.lead.unique()):
        g = allr[allr.lead == ld]
        m = g[g.method == "model"].set_index("fold")
        tl = g[g.method == "prev_plus_slope"].set_index("fold")
        v23 = []
        for fid, r in m.iterrows():
            key = fid if fid in sub else None
            if key is None:
                for k in sub:                                   # lead keys are rounded to 4 places in sub
                    mid, l2 = k.split("|")
                    if mid == r.model_id and abs(float(l2) - ld) < 1e-3:
                        key = k
            if key is not None and chosen != "A":
                v23.append(dict(err=sub[key][chosen]["err"], crps=sub[key][chosen]["crps"], in80=sub[key][chosen]["in80"], differs=True))
            else:
                v23.append(dict(err=float(r.err), crps=float(r.crps), in80=int(r.in80), differs=False))
        e2, e3, et = m.err.to_numpy(), np.array([x["err"] for x in v23]), tl.err.to_numpy()
        sc = lambda e: dict(n=int(len(e)), bias=round(float(np.mean(e)), 2), mae=round(float(np.mean(np.abs(e))), 2),
                            rmse=round(float(np.sqrt(np.mean(np.square(e)))), 2)) if len(e) else None
        out.append(dict(lead_years=round(float(ld), 4), lead_months=int(round(ld * 12)),
                        cap_v2_2=dict(sc(e2), crps=round(float(m.crps.mean()), 3), cov80=round(float(m.in80.mean()), 2)) if len(e2) else None,
                        two_line=sc(et),
                        cap_v2_3=dict(sc(e3), crps=round(float(np.mean([x["crps"] for x in v23])), 3), cov80=round(float(np.mean([x["in80"] for x in v23])), 2),
                                      n_folds_differing_from_v2_2=int(sum(x["differs"] for x in v23))) if len(e3) else None))
    return out


# ------------------------------------------------------------------ frontier backtest at 0/3/6/12 months
def frontier_backtest(d, mf, B=30, n=1500):
    """Anthropic frontier, running max of public ECI, h = 3/6/12 months, every monthly origin from 2025-01.
    cap-v2.2's published configuration (pooled correction learned only from earlier folds, trend scenarios) against the
    two-line rule for a frontier: current record + trailing-12-month record slope x h. h = 0 is the record itself."""
    from .level import LevelProcess, WEIGHTS, bias_shape, TREND_SCENARIOS
    from .backtest import rolling_beta, _records, _ols, T_NOW as T_BT
    e, _ = d.ability_table()
    pool_ = e[e.lab == "Anthropic"]
    rows = []
    for t0 in np.arange(2025.0, T_BT - 0.249, 1 / 12):
        r = mkrng(f"v23-fr-{t0:.3f}")
        lp = LevelProcess(d.series("anthropic"), t0, B, r)
        if not lp.ok:
            continue
        P = lp.paths(n, WEIGHTS["central"], t0 + 1.2)
        tmask = np.isin(P["scn"], TREND_SCENARIOS).astype(float)
        beta = rolling_beta(mf, t0)
        rt, ry = _records(d.series("anthropic"), t0)
        m12 = rt >= t0 - 1.0
        slope = _ols(rt[m12], ry[m12])[1] if m12.sum() >= 3 else _ols(rt[-4:], ry[-4:])[1]
        for h in (0.25, 0.5, 1.0):
            T = t0 + h
            if T > T_BT:
                continue
            y = float(pool_[pool_.t <= T].eci.max())
            s = lp.frontier_at(P, T) + beta * float(bias_shape(h)) * tmask
            st = _stats(s, y)
            tl = float(ry[-1] + slope * h)
            rows.append(dict(t0=round(float(t0), 4), h=h, y=y, cap=st, two_line=dict(median=tl, err=y - tl)))
    out = []
    for h in (0.25, 0.5, 1.0):
        g = [x for x in rows if x["h"] == h]
        if not g:
            continue
        ce, te = np.array([x["cap"]["err"] for x in g]), np.array([x["two_line"]["err"] for x in g])
        out.append(dict(horizon_months=int(round(h * 12)), n=len(g), n_distinct_outcomes=len({x["y"] for x in g}),
                        cap_v2_2=dict(bias=round(float(ce.mean()), 2), mae=round(float(np.abs(ce).mean()), 2), rmse=round(float(np.sqrt((ce ** 2).mean())), 2),
                                      crps=round(float(np.mean([x["cap"]["crps"] for x in g])), 3), cov80=round(float(np.mean([x["cap"]["in80"] for x in g])), 2)),
                        two_line=dict(bias=round(float(te.mean()), 2), mae=round(float(np.abs(te).mean()), 2), rmse=round(float(np.sqrt((te ** 2).mean())), 2)),
                        cap_v2_3_differs_on=0))
    return dict(
        table=out,
        zero_months="At 0 months the frontier is the standing record itself, observed; every method has zero error by construction.",
        coverage_note="80%% coverage is %s at 3/6/12 months: the frontier bands look too wide on these overlapping folds (while the medians ran low)."
                      % " / ".join("%.2f" % r["cap_v2_2"]["cov80"] for r in out),
        cap_v2_3_note="cap-v2.5's frontier path equals cap-v2.2 on every frontier fold: the internal models were published on 2026-12-04, after every origin, "
                      "and aeci-v3.2 publishes no forecasts made at past origins, so the near-term frontier with internal evidence has no "
                      "backtest at all.",
        design="Monthly origins from 2025-01, horizons 3, 6 and 12 months, scored on the running maximum of Anthropic's public ECI. The "
               "3-month horizon was new in cap-v2.3 (cap-v2.2's machine backtest started at 6 months); the 6- and 12-month rows are re-run "
               "here with the same code and seeds of their own. Folds overlap heavily.",
        per_fold=[dict(t0=x["t0"], h=x["h"], y=x["y"], cap_median=round(x["cap"]["median"], 2), cap_err=round(x["cap"]["err"], 2),
                       two_line=round(x["two_line"]["median"], 2), two_line_err=round(x["two_line"]["err"], 2)) for x in rows])


# ------------------------------------------------------------------ the AECI view (aeci-v3.2, by reference)
def _q(d, keys=("median", "lo50", "hi50", "lo80", "hi80", "lo95", "hi95")):
    return {k: d[k] for k in keys if k in d}


def aeci_view_entry(AJ, ent):
    """aeci-v3.2's own numbers for one family, copied as published (AECI on the post's fit)."""
    meta = AJ["metadata"]
    if ent == "haiku":
        h = AJ["next_release"]["haiku"]
        return dict(source="aeci-v3.2", version=meta["model_version"], as_of=meta["as_of"], number_published=False,
                    offset_below_internal_frontier=_q(h["offset_below_internal_frontier"]), expected_date=h["expected_date"]["median"],
                    note=h["note"])
    e = AJ["next_release"][ENT_TO_AECI[ent]]
    return dict(source="aeci-v3.2", version=meta["model_version"], as_of=meta["as_of"], number_published=True,
                case_a=e["case_a"]["aeci"], case_a_label=e["case_a"]["label"], case_a_weight=e["mixture"]["case_a_weight"],
                case_b=_q(e["case_b"]["aeci"]), mixture_graded=_q(e["mixture"]["aeci"]), headline_number=e["headline_number"],
                expected_date=e["expected_date"]["median"], graded_in=AECI_HISTORY)


def aeci_reference(AJ, n_models):
    m, h, disp = AJ["metadata"], AJ["headline"], AJ["display"]
    return dict(
        view="aeci-v3.2", note="cap-v2.5 does not forecast AECI. Its AECI view is aeci-v3.2 (capability/aeci/), read from "
                               "capability/aeci/output/aeci_forecast.json as an input and graded by capability/aeci/grade.py.",
        primary_scale="Public ECI is the modelling scale of cap-v2.5 (%d models, four years, posterior draws, refittable inputs). AECI "
                      "numbers are aeci-v3.2's, on the single fit in Anthropic's 4 December 2026 post; cap-v2.5 issues none." % n_models,
        source="capability/aeci/output/aeci_forecast.json", version=m["model_version"], as_of=m["as_of"], scale=m["scale"],
        internal_frontier_now=h["internal_frontier_now"], released_frontier_now=h["released_frontier_now"],
        internal_frontier=h["internal_frontier"], released_frontier=h["released_frontier"], scenario_end_2027=h["scenario_end_2027"],
        caveats=disp["caveats"], frozen_predictions=AECI_HISTORY,
        reviews=["capability/aeci/research/03-independent-review.md", "capability/aeci/research/05-independent-verification-v3.md"],
        supersedes=dict(what="cap-v2.2's own-card AECI layer and its Nov 6 mapping (capmodel/aeci.py, no longer run)",
                        record="capability/history/supersessions.json",
                        predictions="capability/history/predictions_2026-11-16_cap-v2.1.json (the aeci_own_card rows)",
                        archive="capability/history/capability_forecast_v2.2_superseded.json"))


# ------------------------------------------------------------------ reconciliation of the two models through the bridge
def reconcile(AJ, BR, nxt, series, n=40000):
    r = mkrng("v23-reconcile")
    rows = []
    for ent, fam in ENT_TO_AECI.items():
        e = AJ["next_release"][fam]
        mix = e["mixture"]["aeci"]
        v = nxt[ent]
        pub, B, A = v["eci"], v["eci_components"]["bridged_aeci_B_unconditioned"], v["eci_components"]["trend_A"]
        back = float(BR.inverse_mean(pub["median"]))
        a_in = bool(mix["lo80"] <= back <= mix["hi80"])
        b_in = bool(pub["lo80"] <= B["median"] <= pub["hi80"])
        ca = BR.summary_at(e["case_a"]["aeci"])
        rows.append(dict(
            entity=ent, aeci_mixture=_q(mix), aeci_case_a=e["case_a"]["aeci"], aeci_case_a_weight=e["mixture"]["case_a_weight"],
            case_a_bridged=dict(median=ca["eci_mean"], lo80=ca["lo80"], hi80=ca["hi80"]),
            bridged_B=_q(B), trend_A=_q(A), published=_q(pub),
            published_median_on_aeci_scale=round(back, 2), inside_aeci_v3_1_80=a_in, bridged_median_inside_published_80=b_in,
            consistent=a_in and b_in,
            reading=("Consistent: cap-v2.5's median maps back to AECI %.1f, inside aeci-v3.2's 80%% interval (%.1f to %.1f); the bridged "
                     "aeci-v3.2 median (%.1f public ECI) is inside cap-v2.5's 80%% interval." % (back, mix["lo80"], mix["hi80"], B["median"]))
            if (a_in and b_in) else
            ("Not fully consistent: cap-v2.5's median maps back to AECI %.1f against aeci-v3.2's 80%% interval %.1f to %.1f, and the bridged "
             "aeci-v3.2 median is %.1f against cap-v2.5's 80%% interval %.1f to %.1f. The gap comes from the trend component (A, median "
             "%.1f), which carries half the weight and knows nothing of the internal models."
             % (back, mix["lo80"], mix["hi80"], B["median"], pub["lo80"], pub["hi80"], A["median"]))))
    fr = []
    fan = {x["date"]: x for x in AJ["fan"]["released"]}
    ser = {x["date"]: x for x in series}
    for dte in ("2026-12-31", "2027-03-31", "2027-06-30"):
        if dte not in fan or dte not in ser:
            continue
        a = sample_quantiles(fan[dte], n, r)
        b = summarize(BR.sample_eci(a, r))
        c = ser[dte]
        fr.append(dict(date=dte, aeci_released_frontier=_q(fan[dte]), bridged=_q(b), cap_v2_3_anthropic_frontier=_q(c),
                       difference_of_medians=round(c["median"] - b["median"], 2),
                       bridged_median_inside_cap_80=bool(c["lo80"] <= b["median"] <= c["hi80"]),
                       extrapolation_above_bridge=round(max(0.0, fan[dte]["median"] - BR.x_range[1]), 1)))
    sc = AJ["headline"]["scenario_end_2027"]["released"]
    a = sample_quantiles(dict(sc, lo50=(sc["lo80"] + sc["median"]) / 2, hi50=(sc["hi80"] + sc["median"]) / 2), n, r)
    end27 = summarize(BR.sample_eci(a, r))
    c27 = ser.get("2027-12-31")
    now = BR.summary_at(AJ["headline"]["internal_frontier_now"]["value"])
    return dict(
        next_release=rows, released_frontier=fr,
        end_2027_scenario=dict(aeci_released_median=sc["median"], bridged=_q(end27), cap_v2_3=_q(c27) if c27 else None,
                               note="aeci-v3.2 labels end-2027 a scenario; bridging it extrapolates about %.0f AECI points above the "
                                    "bridge's highest model, so this row is shown, not relied on." % (sc["median"] - BR.x_range[1])),
        internal_frontier_now=dict(model=AJ["headline"]["internal_frontier_now"]["model"], aeci=AJ["headline"]["internal_frontier_now"]["value"],
                                   bridged=now),
        how="Every aeci-v3.2 number is pushed through the same bridge (with its error) and set beside cap-v2.5's public-ECI number for "
            "the same thing; cap-v2.5's medians are also mapped back to the post's AECI scale by the bridge's mean line. 'Consistent' "
            "means cap-v2.5's median, mapped back, is inside aeci-v3.2's 80% interval and the bridged aeci-v3.2 median is inside "
            "cap-v2.5's 80% interval. This check is partly circular: half of cap-v2.5's next-release draws are aeci-v3.2 through this "
            "same bridge, so 'consistent' is close to guaranteed; it shows the trend half does not pull the forecast outside aeci-v3.2's "
            "band, not that either model is right.")
