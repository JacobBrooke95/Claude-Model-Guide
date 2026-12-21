"""Structural-driver analysis for Anthropic's 2027 release cadence.

Run from anywhere:  python3 -I analysis.py
Reads: this folder's CSVs, the Epoch data-center snapshot copied here (2026-12-21),
and the repo's forecast/data/anthropic_releases.csv and competitor_releases.csv.
Writes: analysis_results.json and fig_*.png in this folder. Pure stdlib + numpy + matplotlib.
"""
import csv, json, os, datetime as dt, calendar
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "..", "data"))
TODAY = dt.date(2026, 12, 21)
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
S1, S2, S3, S4 = "#257de0", "#f47230", "#00b894", "#f2a600"   # validated default slots 1-4 (light)
RNG = np.random.default_rng(20261221)
OUT = {}

def d(s): return dt.date.fromisoformat(s)
def month_end(ym):
    y, m = map(int, ym.split("-")); return dt.date(y, m, calendar.monthrange(y, m)[1])
def months(a, b):
    out, y, m = [], a.year, a.month
    while (y, m) <= (b.year, b.month):
        out.append((y, m)); m += 1
        if m == 13: y, m = y + 1, 1
    return out
def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)

# ------------------------------------------------------------------ 1. cutoff -> release lag
rows = list(csv.DictReader(open(os.path.join(HERE, "training_timeline.csv"))))
cut = [r for r in rows if r["event"] == "reliable_knowledge_cutoff" and r["value"] and not r["value"].startswith("<")]
tdc = {r["model"]: r["value"] for r in rows if r["event"] == "training_data_cutoff" and not r["value"].startswith("<")}
lags = []
for r in cut:
    rel = d(r["release_date"]); ce = month_end(r["value"])
    td = tdc.get(r["model"]); tde = month_end(td) if td else ce
    lags.append(dict(model=r["model"], release=r["release_date"], cutoff=r["value"],
                     lag_days=(rel - ce).days, lag_days_training_data=(rel - tde).days))
lags.sort(key=lambda x: x["release"])
first = {}
for x in lags:                                     # first release on each distinct cutoff month
    first.setdefault(x["cutoff"], x)
firsts = sorted(first.values(), key=lambda x: x["release"])
def fit(xs):
    t = np.array([(d(x["release"]) - dt.date(2024, 1, 1)).days / 365.25 for x in xs])
    y = np.array([x["lag_days"] for x in xs], float)
    b, a = np.polyfit(t, y, 1); return a, b
a_all, b_all = fit(lags); a_f, b_f = fit(firsts)
L = np.array([x["lag_days"] for x in lags]); Lf = np.array([x["lag_days"] for x in firsts])
recent = [x for x in lags if x["release"] >= "2026-01-01"]
Lr = np.array([x["lag_days"] for x in recent])
OUT["lag"] = dict(
    n_models=len(lags), n_distinct_cutoffs=len(firsts),
    all_median=float(np.median(L)), all_p10=float(np.percentile(L, 10)), all_p90=float(np.percentile(L, 90)),
    first_on_cutoff=[(x["model"], x["cutoff"], x["release"], x["lag_days"]) for x in firsts],
    first_median=float(np.median(Lf)), first_min=int(Lf.min()), first_max=int(Lf.max()),
    trend_days_per_year_all=float(b_all), trend_days_per_year_first=float(b_f),
    since_2026_median=float(np.median(Lr)), since_2026_min=int(Lr.min()), since_2026_max=int(Lr.max()),
    table=lags)

# Projection for a model pretrained from January 2027 (assumptions stated in analysis.md)
start = dt.date(2027, 1, 15)
naive = {q: (month_end("2026-12") + dt.timedelta(days=float(np.percentile(Lf, q)))).isoformat() for q in (10, 50, 90)}
# structural Monte Carlo: pretrain duration, post-train/RL, eval+gating, extra slip of the start
N = 100000
slip = RNG.choice([0, 0, 0, 30, 60], N) + RNG.uniform(0, 14, N)       # 60% on time (mid-Jan), else 1-2 months more
pre = RNG.triangular(45, 75, 120, N)                                   # "weeks or months"
post = RNG.triangular(30, 60, 100, N)                                  # RL/post-train (Model 3: finish->release 45-100 d incl. eval)
gate = RNG.triangular(14, 35, 90, N)                                   # risk assessment before external deployment, evaluators, classifiers
rel = np.array([(start + dt.timedelta(days=float(s + p + q + g))) for s, p, q, g in zip(slip, pre, post, gate)])
ords = np.array([x.toordinal() for x in rel])
OUT["projection_jan2027_pretrain"] = dict(
    naive_cutoff_plus_firstlag=naive,
    structural_p10=dt.date.fromordinal(int(np.percentile(ords, 10))).isoformat(),
    structural_p50=dt.date.fromordinal(int(np.percentile(ords, 50))).isoformat(),
    structural_p90=dt.date.fromordinal(int(np.percentile(ords, 90))).isoformat(),
    p_by_2027_06_30=float((ords <= dt.date(2027, 6, 30).toordinal()).mean()),
    p_by_2027_09_30=float((ords <= dt.date(2027, 9, 30).toordinal()).mean()),
    p_by_2027_12_31=float((ords <= dt.date(2027, 12, 31).toordinal()).mean()))

fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150); style(ax)
xs = [d(x["release"]) for x in lags]; ys = [x["lag_days"] / 30.44 for x in lags]
ax.scatter(xs, ys, s=28, color=S1, edgecolor="white", lw=1.5, zorder=3, label="each Claude release")
ax.scatter([d(x["release"]) for x in firsts], [x["lag_days"] / 30.44 for x in firsts], s=70, facecolor="none",
           edgecolor=S2, lw=1.6, zorder=4, label="first release on a new cutoff month")
for x in firsts:
    ax.annotate(x["model"].replace("Claude ", ""), (d(x["release"]), x["lag_days"] / 30.44), xytext=(4, 5),
                textcoords="offset points", fontsize=6.5, color=INK2)
ax.set_ylabel("months from end of knowledge-cutoff month to release", fontsize=8, color=INK)
ax.set_title("Claude: knowledge cutoff to release lag (first-party cutoffs, n=%d)" % len(lags), fontsize=10, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7.5, loc="upper left"); ax.set_ylim(0, None)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig_cutoff_lag.png")); plt.close(fig)

# ------------------------------------------------------------------ 2. compute online vs releases
tl = list(csv.DictReader(open(os.path.join(HERE, "epoch_data_center_timelines_20261221.csv"), encoding="utf-8")))
ATTR = {  # data center -> lab, with (from, to) windows; confident/likely users only (see analysis.md)
    "Anthropic": [("Anthropic-Amazon New Carlisle", None, None), ("Anthropic Lake Mariner", None, None),
                  ("Anthropic Barber Lake", None, None), ("Anthropic Abernathy", None, None),
                  ("Anthropic River Bend", None, None), ("Colossus 1", "2026-06-01", None)],
    "xAI": [("Colossus 1", None, "2026-05-31"), ("Colossus 2", None, None), ("xAI QTS Atlanta", None, None)],
    "OpenAI": [("OpenAI Stargate Abilene", None, None), ("OpenAI Stargate UAE", None, None),
               ("Microsoft Fairwater Atlanta", None, None), ("Microsoft Fairwater Wisconsin", None, None),
               ("CoreWeave Denton TX", None, None), ("Microsoft Goodyear", None, None)],
}
SENS = {"Anthropic": [("Amazon Madison Mega Site", None, None), ("Amazon Ridgeland", None, None),
                      ("AWS Berwick", None, None), ("Colossus 2", "2026-06-01", None)]}
def series(dc):
    pts = sorted([(d(r["Date"]), float(r["H100 equivalents"] or 0)) for r in tl
                  if r["Data center"] == dc and r["H100 equivalents"] not in ("",)], key=lambda p: p[0])
    return [p for p in pts if p[0] <= TODAY]          # drop Epoch projections beyond today
def h100e_at(dc, day, lo, hi):
    if lo and day < d(lo): return 0.0
    if hi and day > d(hi): return 0.0
    v = 0.0
    for t, x in series(dc):
        if t <= day: v = x
    return v
MONTHS = months(dt.date(2024, 1, 1), dt.date(2026, 11, 30))
def lab_cap(lab, extra=False):
    spec = ATTR[lab] + (SENS.get(lab, []) if extra else [])
    return np.array([sum(h100e_at(dc, dt.date(y, m, calendar.monthrange(y, m)[1]), lo, hi) for dc, lo, hi in spec)
                     for y, m in MONTHS])
anth = list(csv.DictReader(open(os.path.join(DATA, "anthropic_releases.csv"))))
comp = list(csv.DictReader(open(os.path.join(DATA, "competitor_releases.csv"))))
def rel_counts(lab, major_only=False):
    if lab == "Anthropic":
        days = sorted({r["date"] for r in anth})            # distinct release days (co-launches count once)
    else:
        days = sorted({r["date"] for r in comp if r["lab"] == lab and (not major_only or r["is_major"] == "1")})
    c = np.zeros(len(MONTHS))
    for s in days:
        t = d(s)
        if (t.year, t.month) in MONTHS: c[MONTHS.index((t.year, t.month))] += 1
    return c
def detrend(v):
    t = np.arange(len(v)); b, a = np.polyfit(t, v, 1); return v - (a + b * t)
def lagged_test(cap, rel, lag, win=3, nperm=5000, detr=False):
    add = np.diff(np.concatenate([[cap[0]], cap]))              # H100e added in month
    w = np.convolve(add, np.ones(win), "full")[:len(add)]       # added over trailing `win` months
    x = np.roll(w, lag); x[:lag] = np.nan
    ok = ~np.isnan(x) & (np.arange(len(x)) >= np.argmax(cap > 0))   # only after the lab's first observed capacity
    xv, yv = x[ok], rel[ok]
    if detr: xv, yv = detrend(xv), detrend(yv)
    if len(xv) < 6 or xv.std() == 0 or yv.std() == 0: return None
    rk = lambda v: np.argsort(np.argsort(v + RNG.uniform(0, 1e-9, len(v))))
    rho = np.corrcoef(rk(xv), rk(yv))[0, 1]
    null = [np.corrcoef(rk(xv), rk(np.roll(yv, s)))[0, 1] for s in RNG.integers(1, len(yv), nperm)]
    p = float((np.abs(null) >= abs(rho)).mean())
    return dict(rho=float(rho), p_circular=p, n_months=int(ok.sum()))
def step_event(cap, rel, thresh=0.25, after=3):
    """Release rate in the `after` months following a capacity step (>= thresh growth m/m) vs all other months."""
    ok = np.where(cap > 0)[0]
    if len(ok) == 0: return None
    i0 = ok[0]; steps = [i for i in range(i0 + 1, len(cap)) if cap[i - 1] > 0 and cap[i] / cap[i - 1] - 1 >= thresh]
    win = set(j for i in steps for j in range(i + 1, min(i + 1 + after, len(cap))))
    rest = [j for j in range(i0, len(cap)) if j not in win]
    if not win or not rest: return None
    a = rel[sorted(win)].mean(); b = rel[rest].mean()
    return dict(n_steps=len(steps), step_months=["%d-%02d" % MONTHS[i] for i in steps],
                releases_per_month_after_step=float(a), releases_per_month_otherwise=float(b),
                months_in_window=len(win), months_otherwise=len(rest))
res = {}
for lab in ("Anthropic", "OpenAI", "xAI"):
    cap = lab_cap(lab); rel = rel_counts(lab)
    res[lab] = dict(first_capacity_month="%d-%02d" % MONTHS[int(np.argmax(cap > 0))],
                    cap_nov2026_h100e=float(cap[-1]), releases_in_window=int(rel[np.argmax(cap > 0):].sum()),
                    lagged={str(k): lagged_test(cap, rel, k) for k in range(0, 7)},
                    lagged_detrended={str(k): lagged_test(cap, rel, k, detr=True) for k in range(0, 7)},
                    step=step_event(cap, rel))
    if lab in SENS:
        cap2 = lab_cap(lab, extra=True)
        res[lab]["sensitivity_with_speculative_sites"] = dict(
            cap_nov2026_h100e=float(cap2[-1]),
            lagged={str(k): lagged_test(cap2, rel, k) for k in range(0, 7)}, step=step_event(cap2, rel))
OUT["compute_vs_releases_epoch"] = res

# Anthropic SEC quarterly compute expense vs releases per quarter
fr = list(csv.DictReader(open(os.path.join(HERE, "funding_and_revenue.csv"))))
qx = [(r["date"], float(r["value"])) for r in fr if r["metric"] == "compute_infra_expense_quarter"]
qrel = []
for qe, v in qx:
    e = d(qe); s = dt.date(e.year, e.month - 2, 1)
    qrel.append(len({r["date"] for r in anth if s <= d(r["date"]) <= e}))
qv = np.array([v for _, v in qx]); qr = np.array(qrel, float)
g = np.diff(qv) / qv[:-1]
OUT["compute_expense_vs_releases_quarterly"] = dict(
    quarters=[q for q, _ in qx], compute_usd_m=qv.tolist(), release_days=qr.tolist(),
    qoq_growth=g.round(3).tolist(),
    corr_growth_vs_same_q_releases=float(np.corrcoef(g, qr[1:])[0, 1]),
    corr_growth_vs_next_q_releases=float(np.corrcoef(g[:-1], qr[2:])[0, 1]), n=len(g))

fig, axes = plt.subplots(3, 1, figsize=(8, 6.4), dpi=150, sharex=True)
xm = [dt.date(y, m, 15) for y, m in MONTHS]
for ax, lab, col in zip(axes, ("Anthropic", "OpenAI", "xAI"), (S1, S2, S3)):
    style(ax); cap = lab_cap(lab) / 1e6
    ax.step(xm, cap, where="mid", color=col, lw=2)
    if lab in SENS: ax.step(xm, lab_cap(lab, True) / 1e6, where="mid", color=col, lw=1, ls="--")
    days = sorted({r["date"] for r in anth}) if lab == "Anthropic" else sorted({r["date"] for r in comp if r["lab"] == lab})
    for s in days:
        if d(s) >= dt.date(2024, 1, 1): ax.axvline(d(s), ymin=0, ymax=0.12, color=INK, lw=1)
    ax.set_ylabel("H100e (M)", fontsize=8, color=INK)
    ax.text(0.01, 0.85, lab + (" (dashed: + speculative AWS sites, Colossus 2)" if lab in SENS else ""),
            transform=ax.transAxes, fontsize=8, color=INK)
axes[0].set_title("Attributed data-center capacity (Epoch estimates, solid) and release days (ticks)", fontsize=10, color=INK, loc="left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig_compute_vs_releases.png")); plt.close(fig)

# ------------------------------------------------------------------ 3. business trajectory
rr = sorted([(r["as_of"].split(" ")[0], float(r["value"])) for r in fr if r["metric"] == "run_rate_revenue"])
pts = {"start": None}
rr_pts = [(dt.date(2025, 1, 1), 1.0), (dt.date(2025, 8, 31), 5.0), (dt.date(2025, 12, 31), 9.0), (dt.date(2026, 2, 12), 14.0),
          (dt.date(2026, 4, 6), 30.0), (dt.date(2026, 5, 15), 47.0), (dt.date(2026, 9, 30), 71.0), (dt.date(2026, 10, 31), 81.0)]
t = np.array([(p - dt.date(2025, 1, 1)).days for p, _ in rr_pts]); y = np.log(np.array([v for _, v in rr_pts]))
seg = []
for i in range(1, len(rr_pts)):
    days = (rr_pts[i][0] - rr_pts[i - 1][0]).days
    mult = rr_pts[i][1] / rr_pts[i - 1][1]
    seg.append(dict(frm=rr_pts[i - 1][0].isoformat(), to=rr_pts[i][0].isoformat(), multiple=round(mult, 2),
                    doubling_days=round(days * np.log(2) / np.log(mult), 1)))
OUT["run_rate_segments"] = seg
qrev = [float(r["value"]) for r in fr if r["metric"] == "gaap_revenue_quarter"]
OUT["gaap_qoq_growth"] = (np.diff(qrev) / np.array(qrev[:-1])).round(3).tolist()

fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150); style(ax)
ax.plot([p for p, _ in rr_pts], [v for _, v in rr_pts], color=S1, lw=2, marker="o", ms=5, mec="white", mew=1.5)
ax.set_yscale("log"); ax.set_ylabel("run-rate revenue, USD bn (log)", fontsize=8, color=INK)
for p, v in rr_pts[::2] + [rr_pts[-1]]:
    ax.annotate("$%gB" % v, (p, v), xytext=(4, -10), textcoords="offset points", fontsize=7, color=INK2)
for s in sorted({r["date"] for r in anth}):
    if d(s) >= dt.date(2025, 1, 1): ax.axvline(d(s), ymin=0, ymax=0.08, color=INK, lw=1)
ax.set_title("Anthropic stated run-rate revenue (first-party) and release days (ticks)", fontsize=10, color=INK, loc="left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig_run_rate.png")); plt.close(fig)

# competitor intensity: releases per lab per half-year
hy = {}
for r in comp:
    if r["date"] >= "2024-01-01":
        k = r["date"][:4] + ("H1" if r["date"][5:7] <= "06" else "H2")
        hy.setdefault(k, {}).setdefault(r["lab"], 0); hy[k][r["lab"]] += 1
for r in anth:
    if r["date"] >= "2024-01-01":
        k = r["date"][:4] + ("H1" if r["date"][5:7] <= "06" else "H2")
        hy.setdefault(k, {}).setdefault("Anthropic (rows)", 0); hy[k]["Anthropic (rows)"] += 1
OUT["releases_per_half_year"] = dict(sorted(hy.items()))
json.dump(OUT, open(os.path.join(HERE, "analysis_results.json"), "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in OUT.items() if k not in ("lag",)}, indent=1, default=str)[:6000])
print(json.dumps({k: v for k, v in OUT["lag"].items() if k != "table"}, indent=1, default=str))
