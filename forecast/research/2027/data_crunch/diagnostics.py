"""Diagnostics the project has not run yet. Read-only on the repo; writes only diagnostics_tables.md and
diagnostics_results.json next to this file.

    cd forecast && python3 research/2027/data_crunch/diagnostics.py

Sections
  D1 forward-log calibration by horizon (forecast_log.csv; resolved rows only, as of TODAY)
  D2 how forecasts evolved before releases: forward snapshots (Fable/Mythos 5.2), the open Opus cycle vs market,
     and the backtest event view (output/final_events.pkl) and window questions (final_tune/final_lock.pkl)
  D3 signal lead times per signal code, grade and source domain (data/signals.csv), first-signal per release,
     ages of the open UNRELEASED sightings against the historical lead distribution
  D4 version-number steps and generation gaps (data/anthropic_releases.csv)
  D5 co-launch patterns
  D6 weekday and month-of-year effects with intervals
  D7 inter-release gap trend per family and pooled (bootstrap intervals)
  D8 which constraint binds in the signal layer (cap, false-alarm floor, tempering) at chosen origins
"""
from __future__ import annotations

import glob
import json
import os
import pickle
import sys
from collections import Counter
from dataclasses import replace
from urllib.parse import urlparse

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
FC = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, FC)
from engine.data import FAMILIES, d, load_releases, load_signals, load_competitors, family_history  # noqa: E402

TODAY = pd.Timestamp("2026-12-21")
OUT, RES = [], {}


def md(s=""):
    OUT.append(s)


def table(df, floatfmt=3):
    cols = list(df.columns)
    md("| " + " | ".join(map(str, cols)) + " |")
    md("|" + "---|" * len(cols))
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, float):
                cells.append("" if np.isnan(v) else f"{v:.{floatfmt}f}")
            else:
                cells.append(str(v))
        md("| " + " | ".join(cells) + " |")
    md()


rel = load_releases()
relf = rel[rel.family.isin(FAMILIES)].copy()
sig = load_signals()


# ------------------------------------------------------------------ D1
def d1():
    md("## D1. Forward log: calibration by horizon (resolved rows only)\n")
    lg = pd.read_csv(os.path.join(FC, "forecast_log.csv"), parse_dates=["as_of", "checkpoint"])
    lg = lg[lg.target.isin(FAMILIES)].copy()

    def outcome(r):
        ds = relf[(relf.family == r.target) & (relf.date >= r.as_of) & (relf.date <= r.checkpoint)]
        return 1 if len(ds) else (0 if r.checkpoint < TODAY else np.nan)

    lg["y"] = lg.apply(outcome, axis=1)
    lg = lg.dropna(subset=["y"])
    lg["h"] = (lg.checkpoint - lg.as_of).dt.days

    def block(r):
        fam = "fable+mythos" if r.target in ("fable", "mythos") else r.target
        prev = relf[(relf.family == r.target) & (relf.date < r.as_of)].date.max()
        return f"{fam} after {prev.date()}"

    lg["block"] = lg.apply(block, axis=1)
    bins = [(0, 7), (8, 14), (15, 30), (31, 60), (61, 92), (93, 400)]
    rows = []
    for a, b in bins:
        s = lg[(lg.h >= a) & (lg.h <= b)]
        if s.empty:
            continue
        bm = s.groupby("block").apply(lambda g: ((g.p_model - g.y) ** 2).mean())
        mk = s.dropna(subset=["p_market"])
        rows.append(dict(horizon=f"{a}-{b} d", rows=len(s), blocks=s.block.nunique(), mean_p=s.p_model.mean(),
                         freq=s.y.mean(), brier_rows=((s.p_model - s.y) ** 2).mean(), brier_blocks=bm.mean(),
                         market_rows=len(mk), brier_model_on_mkt=((mk.p_model - mk.y) ** 2).mean() if len(mk) else np.nan,
                         brier_market=((mk.p_market - mk.y) ** 2).mean() if len(mk) else np.nan))
    t = pd.DataFrame(rows)
    table(t)
    md("Outcome counts by block (rows): " + ", ".join(f"{k}: {int(v.sum())} of {len(v)} yes" for k, v in lg.groupby("block").y))
    md()
    # yes-rows only: what the model gave to events that happened, by horizon
    yes = lg[lg.y == 1]
    md("Rows that resolved YES (all are Fable/Mythos 5.2), model vs market:\n")
    t2 = yes.groupby(["target", "as_of"]).agg(h_min=("h", "min"), p_model_mean=("p_model", "mean"),
                                              p_market_mean=("p_market", "mean"), n=("y", "size")).reset_index()
    t2["as_of"] = t2.as_of.dt.date.astype(str)
    table(t2)
    RES["D1"] = t.to_dict("records")


# ------------------------------------------------------------------ D2
def d2():
    md("## D2. How forecasts evolved before releases\n")
    md("### D2a. Forward snapshots before Fable/Mythos 5.2 (2026-11-09)\n")
    rows = []
    for f in sorted(glob.glob(os.path.join(FC, "history", "forecast_2026-1*.json"))):
        j = json.load(open(f))
        a = d(j["as_of"])
        if a > d("2026-11-09"):
            continue
        for fam in ("fable", "mythos"):
            t = j["targets"][fam]["with_signals"]
            cdf = t["cdf180"]
            k = (d("2026-11-09") - a).days
            mk = {m["date"]: m["market"] for m in j.get("markets", {}).get(fam, [])}
            rows.append(dict(as_of=str(a.date()), family=fam, version=j.get("model_version"),
                             p_by_nov9=cdf[k] if k < len(cdf) else np.nan, p_by_nov30=t["by"].get("2026-11-30"),
                             market_nov30=mk.get("2026-11-30", np.nan), median=t["median"], q10=t["q10"]))
    table(pd.DataFrame(rows))

    md("### D2b. The open Opus cycle: model vs market vs overlay on 'next Opus by 2026-12-31', per origin\n")
    lg = pd.read_csv(os.path.join(FC, "forecast_log.csv"))
    ov = pd.read_csv(os.path.join(FC, "overlay_log.csv"))
    o = lg[(lg.target == "opus") & (lg.checkpoint == "2026-12-31")][["as_of", "p_model", "p_market", "median"]]
    o2 = ov[ov.checkpoint == "2026-12-31"][["as_of", "p_overlay"]]
    o = o.merge(o2, on="as_of", how="left")
    o["gap_market_minus_model"] = o.p_market - o.p_model
    table(o.iloc[::3].reset_index(drop=True))
    RES["D2b"] = o.to_dict("records")

    md("### D2c. Backtest event view (`output/final_events.pkl`, v3c-post-review backtest): the forecast made N days before each release\n")
    ev = pickle.load(open(os.path.join(FC, "output", "final_events.pkl"), "rb"))
    rows = []
    for kind, g in ev.groupby("kind"):
        rows.append(dict(kind=kind, n=len(g), final_mean_pit=g.final_pit.mean(), share_pit_below_0_25=(g.final_pit < .25).mean(),
                         share_pit_above_0_75=(g.final_pit > .75).mean(), final_median_err_days=g.final_mederr.median(),
                         final_in80=g.final_in80.mean(), ewma_median_err=g.ewma_mederr.median(), ewma_in80=g.ewma_in80.mean()))
    t = pd.DataFrame(rows)
    table(t)
    md("Caveat (README, Known weaknesses): rows made N days before a release condition on the outcome and flatter any model "
       "that says 'due now' (the EWMA when overdue). They are still informative about direction: a calibrated model would put about "
       "a quarter of PITs below 0.25 at every lead.\n")
    md("PIT = model CDF at the actual date. Uniform if calibrated. A PIT below 0.25 means the release came earlier than the model's lower quartile (the model was late). Median error = model median − actual (positive = model late).\n")
    RES["D2c"] = t.to_dict("records")

    md("### D2d. Backtest window questions: P(release within 30 d) the model gave, by days until the family's next release (v3c 'final' column; tuning + holdout, per-family targets)\n")
    bt = pd.concat([pickle.load(open(os.path.join(FC, "output", p), "rb")) for p in ("final_tune.pkl", "final_lock.pkl")])
    bt = bt[(bt.h == 30) & bt.target.isin(FAMILIES)].copy()

    def dtn(r):
        nx = relf[(relf.family == r.target) & (relf.date >= r.origin)].date.min()
        return (nx - r.origin).days if pd.notna(nx) else np.nan

    bt["days_to_next"] = bt.apply(dtn, axis=1)
    bt["period"] = np.where(bt.origin < d("2025-07-01"), "tune", "lock")
    rows = []
    for (a, b) in [(0, 6), (7, 13), (14, 29), (30, 59), (60, 400)]:
        for per in ("tune", "lock"):
            s = bt[(bt.days_to_next >= a) & (bt.days_to_next <= b) & (bt.period == per)]
            if s.empty:
                continue
            rows.append(dict(days_to_next=f"{a}-{b}", period=per, rows=len(s), y_rate=s.y.mean(), final=s.final.mean(),
                             cadence_base=s.base.mean(), signals=s.signals.mean(), ewma=s.ewma.mean(), clim=s.clim.mean()))
    t = pd.DataFrame(rows)
    table(t)
    md("Rows with days_to_next < 30 all resolved YES: the 'final' column is the probability the model gave to an event that was 0–29 days away.\n")
    RES["D2d"] = t.to_dict("records")


# ------------------------------------------------------------------ D3
def d3():
    md("## D3. Which signal codes led releases, and by how long\n")
    s = sig.copy()
    s = s[s.is_false == 0].dropna(subset=["lead_days"])
    s = s[s.family.isin(FAMILIES)]
    s = s.drop_duplicates(["signal_id", "release_id"])
    # count one row per (signal, release group): fable/mythos co-launch rows are one event
    # Fable and Mythos co-launched three times: one group per shared release day (Mythos Preview stays its own)
    s["grp"] = np.where(s.family.isin(["fable", "mythos"]) & s.release_id.str.match(r"^(fable|mythos)5"),
                        "fable+mythos " + s.release_id.str.replace("mythos", "", regex=False).str.replace("fable", "", regex=False),
                        s.release_id)
    s1 = s.drop_duplicates(["signal_id", "grp"])
    rows = []
    for code, g in s1.groupby("signal_code"):
        L = g.lead_days.values
        rows.append(dict(code=code, n=len(g), releases=g.grp.nunique(), median=np.median(L), q25=np.percentile(L, 25),
                         q75=np.percentile(L, 75), min=L.min(), max=L.max(), share_le7=(L <= 7).mean(),
                         share_le30=(L <= 30).mean(), gradeAB=(g.grade.isin(["A", "B"])).mean()))
    t = pd.DataFrame(rows).sort_values("median")
    table(t, 2)
    RES["D3_code"] = t.to_dict("records")

    md("By grade (all codes):\n")
    rows = []
    for gr, g in s1.groupby("grade"):
        L = g.lead_days.values
        rows.append(dict(grade=gr, n=len(g), median=np.median(L), q25=np.percentile(L, 25), q75=np.percentile(L, 75),
                         share_le7=(L <= 7).mean(), share_le30=(L <= 30).mean()))
    table(pd.DataFrame(rows), 2)

    md("By source domain (top domains by count):\n")
    s1 = s1.assign(domain=s1.source.astype(str).map(lambda u: urlparse(u).netloc.replace("www.", "") if u.startswith("http") else u.split(":")[0]))
    rows = []
    for dom, g in s1.groupby("domain"):
        L = g.lead_days.values
        rows.append(dict(domain=dom, n=len(g), median=np.median(L), min=L.min(), max=L.max()))
    t = pd.DataFrame(rows).sort_values("n", ascending=False).head(14)
    table(t, 1)

    md("### D3b. Per release: the earliest signal and the earliest grade A/B signal\n")
    rows = []
    for grp, g in s.drop_duplicates(["signal_id", "grp"]).groupby("grp"):
        g = g.sort_values("first_seen")
        ab = g[g.grade.isin(["A", "B"])]
        rows.append(dict(release=grp, date=str(g.release_date.iloc[0].date()), n_signals=len(g),
                         first_code=g.signal_code.iloc[0], first_lead=g.lead_days.iloc[0],
                         first_AB_code=ab.signal_code.iloc[0] if len(ab) else "", first_AB_lead=ab.lead_days.iloc[0] if len(ab) else np.nan,
                         last_AB_lead=ab.lead_days.iloc[-1] if len(ab) else np.nan))
    t = pd.DataFrame(rows).sort_values("date")
    table(t, 0)
    fab = t.first_AB_lead.dropna()
    md(f"First grade A/B signal lead over {len(fab)} releases: median {fab.median():.0f} d, IQR {fab.quantile(.25):.0f}–{fab.quantile(.75):.0f}, "
       f"share ≤ 30 d {(fab <= 30).mean():.0%}, share ≤ 75 d {(fab <= 75).mean():.0%}, max {fab.max():.0f}. "
       f"Releases with no logged signal at all: {sorted(set(relf.release_id) - set(s.release_id))}.\n")
    RES["D3b_firstAB"] = dict(n=len(fab), median=float(fab.median()), le30=float((fab <= 30).mean()), le75=float((fab <= 75).mean()))

    md("### D3c. Open UNRELEASED sightings at 2026-12-21: age vs the historical lead distribution of their code\n")
    op = sig[sig.release_id.astype(str).str.startswith("UNRELEASED")].copy()
    rows = []
    for _, r in op.iterrows():
        age = (TODAY - r.first_seen).days
        hist = s1[s1.signal_code == r.signal_code].lead_days.values
        allh = s1.lead_days.values
        # empirical P(lead > age) and P(lead <= age+30 | lead > age) within the code (pooled if < 5 cases)
        H = hist if len(hist) >= 5 else allh
        surv = (H > age).mean()
        cond30 = ((H > age) & (H <= age + 30)).sum() / max((H > age).sum(), 1)
        rows.append(dict(id=r.signal_id, target=r.release_id.replace("UNRELEASED ", ""), code=r.signal_code, grade=r.grade,
                         first_seen=str(r.first_seen.date()), age_days=age, n_hist=len(H),
                         share_hist_leads_longer=surv, of_those_within_next_30d=cond30))
    table(pd.DataFrame(rows), 2)
    md("Reading: 'share_hist_leads_longer' is the share of resolved true sightings of that code whose lead exceeded this "
       "sighting's current age (pooled over all codes when the code has fewer than 5 cases). Values near 0 mean this sighting is "
       "already older than almost every resolved true sighting of its kind: either the release is unusually late or the sighting "
       "is a false alarm. These are hindsight-collected leads (README, Known weaknesses).\n")


# ------------------------------------------------------------------ D4
def d4():
    md("## D4. Version-number steps and generation gaps\n")
    rows = []
    for f in FAMILIES:
        r = relf[relf.family == f].sort_values("date")
        v, dts = r.version.values, r.date.values
        for a, b, da, db in zip(v[:-1], v[1:], dts[:-1], dts[1:]):
            st = round(b - a, 2)
            kind = "new generation" if int(b) > int(a) else ("+0.1" if abs(st - 0.1) < 1e-6 else f"+{st:g}")
            rows.append(dict(family=f, step=f"{a:g}->{b:g}", kind=kind, gap_days=int((db - da) / np.timedelta64(1, "D")),
                             year=pd.Timestamp(db).year))
    t = pd.DataFrame(rows)
    table(t)
    md("Step kinds (all families, since Claude 3):\n")
    k = t.groupby("kind").agg(n=("gap_days", "size"), median_gap=("gap_days", "median")).reset_index()
    table(k, 0)
    k2 = t[t.year >= 2025].groupby("kind").agg(n=("gap_days", "size"), median_gap=("gap_days", "median")).reset_index()
    md("Since 2025 only:\n")
    table(k2, 0)
    RES["D4_steps"] = t.to_dict("records")
    gens = rel.groupby("generation").date.min()
    gg = [(int(a), int(b), (gens[b] - gens[a]).days) for a, b in zip(gens.index[:-1], gens.index[1:])]
    md("Generation debuts (first release of each generation number): " + ", ".join(f"{g}: {gens[g].date()}" for g in gens.index) + ".")
    md("Gaps: " + ", ".join(f"{a}->{b}: {x} d" for a, b, x in gg) + f". Elapsed since gen 5 debut at {TODAY.date()}: {(TODAY - gens[5]).days} d.")
    # how many minor versions inside a generation before the next major, per family
    md()
    md("Releases per family per generation (gen 3 onwards):\n")
    c = relf.pivot_table(index="family", columns="generation", values="release_id", aggfunc="count").fillna(0).astype(int)
    c = c.reset_index()
    c.columns = [str(x) for x in c.columns]
    table(c)
    # generation transitions: did every family move to the new generation within N days of the debut?
    rows = []
    for g in sorted(relf.generation.unique()):
        if g < 4:
            continue
        deb = gens[g]
        for f in FAMILIES:
            r = relf[(relf.family == f) & (relf.generation == g)]
            if len(r):
                rows.append(dict(generation=int(g), family=f, first_release=str(r.date.min().date()), days_after_debut=(r.date.min() - deb).days))
    md("Lag from a generation's debut to each family's first release in it:\n")
    table(pd.DataFrame(rows))


# ------------------------------------------------------------------ D5
def d5():
    md("## D5. Co-launch patterns\n")
    r = relf.copy()
    days = r.groupby("date").family.apply(lambda x: "+".join(sorted(set(x)))).reset_index()
    md(f"Distinct release days with a modelled family: {len(days)}; models: {len(r)}.\n")
    cnt = Counter(days.family)
    t = pd.DataFrame([dict(combo=k, days=v) for k, v in cnt.most_common()])
    table(t)
    md("Same-day co-launch share per family, and the share with another family within 7 and 14 days:\n")
    rows = []
    for f in FAMILIES:
        rf = r[r.family == f]
        same = w7 = w14 = 0
        partners = Counter()
        for _, x in rf.iterrows():
            others = r[(r.family != f)]
            dd = (others.date - x.date).dt.days.abs()
            if (dd == 0).any():
                same += 1
                partners.update(others[dd == 0].family)
            w7 += int((dd <= 7).any())
            w14 += int((dd <= 14).any())
        rows.append(dict(family=f, n=len(rf), same_day=same, within7=w7, within14=w14, same_day_partners=dict(partners)))
    table(pd.DataFrame(rows))
    # since 2026: cluster structure
    r26 = r[r.date >= "2026-01-01"].sort_values("date")
    md("2026 sequence (days since the previous release day of any family): " +
       ", ".join(f"{x.date.date()} {x.family}" for _, x in r26.iterrows()) + ".\n")
    dd = r26.date.drop_duplicates().diff().dt.days.dropna()
    md(f"Gaps between distinct release days in 2026: {dd.astype(int).tolist()} (median {dd.median():.0f}, mean {dd.mean():.1f}).\n")
    # sequence structure: after an Opus release, which family ships next?
    seq = r.sort_values("date")
    nxt = Counter()
    for i in range(len(seq) - 1):
        a, b = seq.iloc[i], seq.iloc[i + 1]
        if a.date == b.date:
            continue
        nxt[(a.family, b.family)] += 1
    md("Next family to ship after each family (transitions between distinct release days; same-day partners excluded):\n")
    t = pd.DataFrame([dict(after=a, next=b, n=n) for (a, b), n in sorted(nxt.items())])
    table(t)
    md("### D5b. Haiku and the preceding Sonnet\n")
    rows = []
    son = r[r.family == "sonnet"].sort_values("date")
    hai = r[r.family == "haiku"].sort_values("date")
    for _, x in son.iterrows():
        h = hai[(hai.date > x.date)]
        gap = (h.date.iloc[0] - x.date).days if len(h) else np.nan
        rows.append(dict(sonnet=x.model, date=str(x.date.date()), next_haiku_days=gap, haiku_within_21d=int(gap <= 21) if gap == gap else 0))
    t = pd.DataFrame(rows)
    table(t, 0)
    hh = []
    for _, x in hai.iterrows():
        p = son[son.date <= x.date]
        hh.append((x.model, (x.date - p.date.iloc[-1]).days if len(p) else None))
    md("Every Haiku release and the days since the latest Sonnet release: " + ", ".join(f"{m} {g} d" for m, g in hh) +
       f". Sonnet releases followed by a Haiku within 21 days: {int(t.haiku_within_21d.sum())} of {len(t)}. "
       f"For comparison, the share of all days 2024-03-04 → 2026-12-20 that had a Haiku release in the next 21 days: "
       f"{np.mean([((hai.date >= dd) & (hai.date < dd + pd.Timedelta(days=21))).any() for dd in pd.date_range('2024-03-04', '2026-11-29')]):.2f}.\n")


# ------------------------------------------------------------------ D6
def d6():
    md("## D6. Weekday and month-of-year effects\n")
    days = rel[rel.family != "legacy"].date.drop_duplicates()
    days_all = rel.date.drop_duplicates()
    for label, dd in (("modelled families, distinct days", days), ("incl. legacy Claude 1/2/2.1", days_all)):
        c = np.bincount(dd.dt.weekday, minlength=7)
        n = c.sum()
        # Dirichlet(1 on weekdays) posterior intervals for share; chi-square vs uniform over Mon–Fri
        alpha = c[:5] + 1
        post = np.random.default_rng(0).dirichlet(alpha, 20000)
        lo, hi = np.percentile(post, [10, 90], axis=0)
        chi = stats.chisquare(c[:5])
        md(f"**{label}** (n = {n}; weekend releases: {c[5:].sum()}). Chi-square vs uniform Mon–Fri: p = {chi.pvalue:.3f}.\n")
        t = pd.DataFrame(dict(weekday=["Mon", "Tue", "Wed", "Thu", "Fri"], n=c[:5], share=c[:5] / n,
                              post_mean=post.mean(0), lo80=lo, hi80=hi))
        table(t)
    # Tuesday share by year
    by = days.groupby(days.dt.year).apply(lambda x: f"{(x.dt.weekday == 1).sum()}/{len(x)} Tue, {(x.dt.weekday == 0).sum()} Mon")
    md("Tuesday share by year: " + "; ".join(f"{y}: {v}" for y, v in by.items()) + ".\n")

    md("Month of year (distinct release days, modelled families, 2024-03 → 2026-12; exposure = number of times the month was observed):\n")
    start, end = d("2024-03-01"), TODAY
    months = pd.period_range(start, end, freq="M")
    expo = Counter(p.month for p in months)
    dd = days[(days >= start)]
    cnt = Counter(dd.dt.month)
    rows = []
    for m in range(1, 13):
        k, e = cnt.get(m, 0), expo[m] - (0.33 if m == 12 else 0)   # Dec 2026 is 2/3 observed
        lo, hi = stats.gamma.ppf([0.1, 0.9], k + 0.5, scale=1 / e)
        rows.append(dict(month=m, release_days=k, months_observed=round(e, 2), rate_per_month=k / e, lo80=lo, hi80=hi))
    t = pd.DataFrame(rows)
    table(t, 2)
    tot = sum(cnt.values()) / sum(expo.values())
    # test: Poisson GOF across months
    obs = np.array([cnt.get(m, 0) for m in range(1, 13)])
    ex = np.array([expo[m] for m in range(1, 13)], float)
    ex = ex / ex.sum() * obs.sum()
    chi = stats.chisquare(obs, ex)
    md(f"Overall {tot:.2f} release days per month. Chi-square of month counts against exposure: p = {chi.pvalue:.2f} "
       f"(12 cells, {obs.sum()} events: no power to see a month effect smaller than about 2x).\n")
    # freeze window
    fz = []
    for y in (2023, 2024, 2025):
        a, b = d(f"{y}-12-20"), d(f"{y + 1}-01-04")
        fz.append(int(((rel.date >= a) & (rel.date <= b)).sum()))
    rate26 = len(rel[(rel.date >= "2025-12-21") & (rel.date < "2026-12-21")].date.drop_duplicates()) / 365
    md(f"Dec 20 – Jan 4 freeze windows 2023/24/25: releases {fz}. At the last-12-month rate of {rate26 * 365:.0f} distinct release "
       f"days a year, a 16-day window would expect {rate26 * 16:.2f} release days; seeing 0 in one such window has probability "
       f"{np.exp(-rate26 * 16):.2f}. Three empty windows at the older, slower rates are weak evidence for the freeze (factor 0.25 is a prior).\n")


# ------------------------------------------------------------------ D7
def d7():
    md("## D7. Trend in inter-release gaps, 2023 → 2026\n")
    rows, data = [], []
    for f in FAMILIES:
        h = relf[relf.family == f].date.drop_duplicates().sort_values().tolist()
        for a, b in zip(h[:-1], h[1:]):
            data.append(dict(family=f, start=a, end=b, gap=(b - a).days, t=(b - d("2026-01-01")).days / 365.25))
    g = pd.DataFrame(data)
    g["lg"] = np.log(g.gap)
    for f, s in g.groupby("family"):
        if len(s) >= 3:
            res = stats.linregress(s.t, s.lg)
            tcrit = stats.t.ppf(0.9, len(s) - 2)
            rows.append(dict(family=f, n_gaps=len(s), gaps=s.gap.tolist(), slope_log_per_yr=res.slope,
                             lo80=res.slope - tcrit * res.stderr, hi80=res.slope + tcrit * res.stderr,
                             gap_mult_per_yr=np.exp(res.slope)))
        else:
            rows.append(dict(family=f, n_gaps=len(s), gaps=s.gap.tolist(), slope_log_per_yr=np.nan, lo80=np.nan, hi80=np.nan,
                             gap_mult_per_yr=np.nan))
    table(pd.DataFrame(rows))
    # pooled with family fixed effects, block bootstrap over gaps; Mythos duplicates Fable dates, so drop mythos
    gp = g[g.family != "mythos"].reset_index(drop=True)
    X = pd.get_dummies(gp.family).astype(float)
    X["t"] = gp.t
    beta = np.linalg.lstsq(X.values, gp.lg.values, rcond=None)[0][-1]
    rng = np.random.default_rng(1)
    bs = []
    for _ in range(4000):
        idx = rng.integers(0, len(gp), len(gp))
        Xb, yb = X.values[idx], gp.lg.values[idx]
        if np.linalg.matrix_rank(Xb) < Xb.shape[1]:
            continue
        bs.append(np.linalg.lstsq(Xb, yb, rcond=None)[0][-1])
    lo, hi = np.percentile(bs, [10, 90])
    md(f"Pooled (family fixed effects, Mythos dropped as a duplicate of Fable, {len(gp)} gaps): slope {beta:.2f} log-units/yr "
       f"(80% bootstrap {lo:.2f} to {hi:.2f}); gap multiplier per year {np.exp(beta):.2f} ({np.exp(lo):.2f}–{np.exp(hi):.2f}).\n")
    # only gaps ending 2025+ (post change-point era)
    gq = gp[gp.end >= d("2025-06-01")].reset_index(drop=True)
    X2 = pd.get_dummies(gq.family).astype(float)
    X2["t"] = gq.t
    b2 = np.linalg.lstsq(X2.values, gq.lg.values, rcond=None)[0][-1]
    bs2 = []
    for _ in range(4000):
        idx = rng.integers(0, len(gq), len(gq))
        Xb, yb = X2.values[idx], gq.lg.values[idx]
        if np.linalg.matrix_rank(Xb) < Xb.shape[1]:
            continue
        bs2.append(np.linalg.lstsq(Xb, yb, rcond=None)[0][-1])
    lo2, hi2 = np.percentile(bs2, [10, 90])
    md(f"Gaps ending on or after 2025-06-01 only (the model's flat era, {len(gq)} gaps): slope {b2:.2f} log-units/yr "
       f"(80% bootstrap {lo2:.2f} to {hi2:.2f}); multiplier {np.exp(b2):.2f} ({np.exp(lo2):.2f}–{np.exp(hi2):.2f}).\n")
    RES["D7"] = dict(pooled=[float(beta), float(lo), float(hi)], post2025=[float(b2), float(lo2), float(hi2)])
    # company-level: distinct release days per year, and median gap between release days
    days = relf.date.drop_duplicates().sort_values()
    rows = []
    for y in range(2024, 2027):
        dy = days[days.dt.year == y]
        gaps = dy.diff().dt.days.dropna()
        rows.append(dict(year=y, release_days=len(dy), models=int((relf.date.dt.year == y).sum()),
                         median_gap_between_days=gaps.median() if len(gaps) else np.nan,
                         max_gap=gaps.max() if len(gaps) else np.nan))
    md("Company level (modelled families):\n")
    table(pd.DataFrame(rows), 0)
    # half-year view
    rows = []
    for (a, b) in [("2025-01-01", "2025-06-30"), ("2025-07-01", "2025-12-31"), ("2026-01-01", "2026-06-30"), ("2026-07-01", "2026-12-31")]:
        s = relf[(relf.date >= a) & (relf.date <= b)]
        rows.append(dict(half=a[:7], models=len(s), release_days=s.date.nunique(),
                         families=",".join(sorted(s.family.unique()))))
    table(pd.DataFrame(rows))
    md("Same-family gaps in calendar order (end date): " + "; ".join(
        f"{f}: " + ", ".join(f"{x.gap}" for _, x in s.sort_values('end').iterrows()) for f, s in g.groupby("family")) + ".\n")


# ------------------------------------------------------------------ D8
def d8():
    md("## D8. Which constraint binds in the signal layer\n")
    from engine.forecast import Config, FitCache, forecast
    from engine.signals import SignalModel
    best = pd.read_csv(os.path.join(FC, "output", "tuning_v2_ranking.csv")).config.iloc[0]
    err, trend, w, hl = best.split("|")
    base = Config(err=err, trend=trend, w_wave=float(w[1:]), half_life=float(hl[2:]))
    full = replace(base, signals=True, absence=False, w_ewma=0.3, n_seeds=1, sig_recent=True, same_day=True)
    comp = load_competitors()
    rows = []
    for origin, fams in (("2026-10-30", ["fable"]), ("2026-11-08", ["fable"]), ("2026-12-21", ["opus", "sonnet", "haiku", "fable"])):
        sm = SignalModel(sig, rel, origin, rho=full.rho, cap=full.cap, recent=True, same_day=True)
        cache = FitCache()
        cad_only, _ = forecast(rel, comp, sig, origin, replace(full, signals=False, w_ewma=0.0), cache)
        with_sig, _ = forecast(rel, comp, sig, origin, replace(full, w_ewma=0.0), cache)
        for f in fams:
            last = family_history(rel, f, origin)[-1]
            vis = sm.visible(f, last)
            for _, r in vis.iterrows():
                c = r.cls
                p = sm.par[c]
                s0 = (d(origin) - r.first_seen).days
                j = np.arange(0, 60)
                pdf = sm._lead_pdf(c, j + s0)
                raw = (p["q"] * pdf + p["lam"]) / (p["lam"] + p["q"] * sm._lead_pdf(c, 400 + s0))
                rows.append(dict(origin=origin, family=f, cls=c, code=r.signal_code, grade=r.grade, age=s0, q=p["q"],
                                 lead_median_d=np.expm1(p["mu"]), lead_sd=p["sd"], lam=p["lam"],
                                 max_q_pdf_next60=float((p["q"] * pdf).max()), raw_ratio_max=float(raw.max()),
                                 clipped=float(np.clip(raw, 1 / full.cap, full.cap).max()),
                                 tempered_mult=float(np.clip(raw, 1 / full.cap, full.cap).max() ** (1 - full.rho))))
            rows.append(dict(origin=origin, family=f, cls="(pmf)", code="cadence p30 -> +signals p30", grade="",
                             age=np.nan, q=float(np.cumsum(cad_only[f][0])[29]), lead_median_d=float(np.cumsum(with_sig[f][0])[29])))
    t = pd.DataFrame(rows)
    table(t, 3)
    md("Columns: q = detection rate; lam = false-alarm rate per family-day (floor 0.01); max_q_pdf_next60 = the largest "
       "q × lead density over the next 60 days; raw_ratio_max = (q·pdf + lam)/(far-future value) before the cap; "
       "tempered_mult = the most a class can multiply any day's probability by after the cap of 5 and the 1 − ρ = 0.5 power. "
       "In the '(pmf)' rows, q and lead_median_d hold the cadence-only and with-signals P(within 30 d) (EWMA left out).\n")
    RES["D8"] = t.to_dict("records")


if __name__ == "__main__":
    md(f"# Diagnostics tables (generated by diagnostics.py on {TODAY.date()} data; do not edit)\n")
    for fn in (d1, d2, d3, d4, d5, d6, d7, d8):
        try:
            fn()
        except Exception as e:  # keep going; report
            import traceback
            md(f"**{fn.__name__} failed: {type(e).__name__}: {e}**\n")
            traceback.print_exc()
    open(os.path.join(HERE, "diagnostics_tables.md"), "w").write("\n".join(OUT))
    json.dump(RES, open(os.path.join(HERE, "diagnostics_results.json"), "w"), indent=1, default=str)
    print("\n".join(OUT))
