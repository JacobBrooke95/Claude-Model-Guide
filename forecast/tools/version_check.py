"""Same-day comparison of the live model (v3g on) with what it would have said without E19 (v3f).

Owner's ruling, 2026-12-30: v3g is kept or reversed on what both versions said on the SAME days,
for Fable and Mythos only (the only families E19 changes), after two further Fable/Mythos launches.
It is reversed if its Brier score over those launches is worse. This replaces, for v3g, the rule-4
comparison of each version's own days in the scorecard's by-version table.

    python3 tools/version_check.py record [ORIGIN]   # append both versions for a frozen snapshot (daily.py does this)
    python3 tools/version_check.py show              # current score; writes nothing
    python3 tools/version_check.py --selftest

record writes version_pairs.csv (append-only): `p_new` is the published number from the frozen
snapshot, `p_old` the same configuration, chains and inputs with `ewma_fm=False`, computed the same
day. Freezing p_old daily means no later signal mapping can leak into it. It refuses to write if the
recomputed new version does not match the snapshot.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from dataclasses import replace

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

LOG = os.path.join(ROOT, "version_pairs.csv")
COLS = ["as_of", "model_version", "target", "checkpoint", "p_new", "p_old"]
FM = ["fable", "mythos"]
START = "2026-12-29"        # first v3g forecast
LAUNCHES_NEEDED = 2
SAME_LAUNCH_DAYS = 14       # Fable and Mythos share a clock: releases this close together are one launch
MAX_LEAD = 92               # as the scorecard's primary set
TOL = 2e-3


def record(origin=None):
    from engine.data import load_competitors, load_releases, load_signals
    from engine.forecast import FitCache, forecast
    from experiment import live_config
    path = os.path.join(ROOT, "history", f"forecast_{origin}.json") if origin else os.path.join(ROOT, "output", "forecast.json")
    snap = json.load(open(path))
    origin = snap["as_of"]
    if origin < START:
        raise SystemExit(f"{origin} is before the first v3g forecast ({START})")
    if os.path.exists(LOG) and any(r["as_of"] == origin for r in csv.DictReader(open(LOG))):
        print(f"version_pairs.csv already has {origin} - not appending")
        return 0
    new = replace(live_config(), n_seeds=4, same_day=True)
    if not new.ewma_fm:
        print("E19 is not live (ewma_fm=False): nothing to compare")
        return 0
    args = load_releases(), load_competitors(), load_signals(), origin
    fc = {k: forecast(*args, cfg, FitCache())[0] for k, cfg in (("new", new), ("old", replace(new, ewma_fm=False)))}
    rows = []
    for f in FM:
        for cp, published in snap["targets"][f]["with_signals"]["by"].items():
            if published is None:
                continue
            j = (pd.Timestamp(cp) - pd.Timestamp(origin)).days + 1
            p = {k: float(np.sum(v[f][0][:j])) for k, v in fc.items()}
            if abs(p["new"] - published) > TOL:
                raise SystemExit(f"{f} by {cp}: recomputed {p['new']:.4f}, published {published:.4f}. Inputs changed since the snapshot; nothing written.")
            rows.append([origin, snap["model_version"], f, cp, round(published, 4), round(p["old"], 4)])
    fresh = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as fh:
        w = csv.writer(fh)
        if fresh:
            w.writerow(COLS)
        w.writerows(rows)
    print(f"version_pairs.csv: {len(rows)} row(s) added for {origin}")
    return len(rows)


def launches(rel):
    """First day of each Fable/Mythos launch since START."""
    out, last = [], None
    for x in sorted(set(rel[rel.family.isin(FM) & (rel.date >= pd.Timestamp(START))].date)):
        if last is None or (x - last).days > SAME_LAUNCH_DAYS:
            out.append(x)
        last = x
    return out


def compare(as_of, pairs=None, rel=None):
    import scorecard as sc
    if pairs is None:
        if not os.path.exists(LOG):
            return None
        pairs = pd.read_csv(LOG, parse_dates=["as_of", "checkpoint"])
    if rel is None:
        rel = pd.read_csv(os.path.join(ROOT, "data", "anthropic_releases.csv"), parse_dates=["date"])
    today = pd.Timestamp(as_of)
    rel = rel[rel.date <= today]
    ls = launches(rel)
    rows = []
    for q in pairs.itertuples():
        lead = (q.checkpoint - q.as_of).days
        if lead > MAX_LEAD or q.as_of > today:
            continue
        nxt = rel[(rel.family == q.target) & (rel.date >= q.as_of)].date
        y = 1 if (nxt <= q.checkpoint).any() else 0 if q.checkpoint < today else None
        k = sum(x < q.as_of for x in ls) + 1        # the launch this forecast was waiting for
        if y is None or k > len(ls):
            continue                                # unresolved, or that launch has not happened yet
        rows.append(dict(target=q.target, checkpoint=q.checkpoint, y=y, block=f"launch {k}, {ls[k - 1].date()}",
                         week=f"{q.as_of.isocalendar().year}-W{q.as_of.isocalendar().week:02d}", p_new=q.p_new, p_old=q.p_old))
    out = dict(change="E19 (v3g against v3f)", families=FM, since=START, days_recorded=int(pairs.as_of.nunique()),
               launches=len(ls), launches_needed=LAUNCHES_NEEDED, brier_new=None, brier_old=None, per_launch={}, verdict="waiting")
    if rows:
        d = pd.DataFrame(rows)
        n, nb = sc.clustered(d, "p_new")
        o, ob = sc.clustered(d, "p_old")
        out.update(brier_new=n, brier_old=o, n_rows=len(d), per_launch={k: dict(new=float(nb[k]), old=float(ob[k])) for k in nb.index})
        if len(nb) >= LAUNCHES_NEEDED:
            out["verdict"] = "reverse" if n > o else "keep"
    return out


def line(c):
    s = f"v3g against v3f, same days, Fable and Mythos: {c['launches']} of {c['launches_needed']} launches; {c['days_recorded']} day(s) recorded"
    if c["brier_new"] is not None:
        s += f"; Brier {c['brier_new']:.3f} vs {c['brier_old']:.3f}"
    return s + {"waiting": "; no verdict yet.", "keep": ". VERDICT: keep v3g.", "reverse": ". VERDICT: REVERSE v3g (runbook section 10)."}[c["verdict"]]


def selftest():
    ts = pd.Timestamp
    P = lambda *r: pd.DataFrame([dict(as_of=ts(a), target=t, checkpoint=ts(c), p_new=n, p_old=o) for a, t, c, n, o in r])
    R = lambda *r: pd.DataFrame([dict(family=f, date=ts(x)) for f, x in r])
    old = ("fable", "2026-11-09"), ("mythos", "2026-11-09")
    p = P(("2027-01-01", "fable", "2027-01-31", .6, .5), ("2027-01-01", "mythos", "2027-01-31", .6, .5),
          ("2027-03-01", "fable", "2027-03-31", .7, .4), ("2027-01-01", "fable", "2027-06-30", .0, 1.))   # last row: too long-dated
    assert compare("2027-02-15", p, R(*old))["brier_new"] is None                   # a missed month-end alone settles nothing
    one = compare("2027-02-15", p, R(*old, ("fable", "2027-01-20"), ("mythos", "2027-01-27")))
    assert one["launches"] == 1 and one["verdict"] == "waiting" and abs(one["brier_new"] - .16) < 1e-9 and abs(one["brier_old"] - .25) < 1e-9
    two = old + (("fable", "2027-01-20"), ("mythos", "2027-01-20"), ("fable", "2027-03-15"))
    c = compare("2027-04-02", p, R(*two))
    assert c["verdict"] == "keep" and c["launches"] == 2 and len(c["per_launch"]) == 2, c
    sw = p.rename(columns=dict(p_new="p_old", p_old="p_new"))
    assert compare("2027-04-02", sw, R(*two))["verdict"] == "reverse"
    assert compare("2027-04-02", p, R(*old, ("opus", "2027-01-20"), ("opus", "2027-03-15")))["launches"] == 0      # other families never count
    print("version_check selftest passed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        selftest()
    elif a and a[0] == "record" and len(a) <= 2:
        record(*a[1:])
    elif a == ["show"]:
        c = compare(str(pd.Timestamp.now().date()))
        print(line(c) if c else "nothing recorded yet")
    else:
        raise SystemExit(__doc__)
