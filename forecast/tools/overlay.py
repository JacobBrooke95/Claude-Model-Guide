"""Judgement overlays: a labelled second line next to the model's, never a change to it.

    python3 tools/overlay.py --selftest          # checks (no files written)
    python3 tools/overlay.py --check DATE        # lift/review conditions for a run date; prints flags
    python3 tools/overlay.py --show ORIGIN       # overlay numbers for a frozen snapshot, beside the model's
    python3 tools/overlay.py --log-frozen ORIGIN # append overlay_log.csv rows for a frozen snapshot that has
                                                 # no overlay block (used once, for 2026-12-01; never by a daily run)

Overlays are defined as data in data/overlays.json (see DAILY_RUNBOOK.md, "Judgement overlays").
live.py computes the model exactly as before, then calls apply_all() on the finished forecast and
stores the result under the separate key "overlays"; the model's own keys are not touched (live.py
checks that they serialise byte for byte the same with and without the overlay block). Rows go to
the append-only overlay_log.csv. tools/scorecard.py grades them on their own.

Form supported: "hazard_multiplier". The model's daily hazard h(d) = pmf(d) / P(no release before d)
is multiplied by m(d): m from `start` through `hold_end`, then a straight line back to 1 over
`decay_days`, then 1. Survival S'(t) = S(t) * R(t), R(t) = prod_{d<=t} (1 - m(d) h(d)) / (1 - h(d)).
With m = 1 everywhere R = 1 and the overlay is the model. After the decay the daily hazard is the
model's again and R stays constant, so the cumulative curve stays below the model's by that ratio.
"""
from __future__ import annotations

import copy
import csv
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                  # forecast/
DEFS = os.path.join(ROOT, "data", "overlays.json")
LOG = os.path.join(ROOT, "overlay_log.csv")
LOG_COLS = ["as_of", "overlay_id", "family", "checkpoint", "p_overlay", "p_model", "median", "q10", "q90", "created_at"]


def _d(s):
    return date.fromisoformat(str(s)[:10])


def load(path=DEFS):
    if not os.path.exists(path):
        return []
    return json.load(open(path)).get("overlays", [])


def releases(path=None):
    """[(family, date, model)] from the release table; standard library only."""
    path = path or os.path.join(ROOT, "data", "anthropic_releases.csv")
    return [(r["family"], _d(r["date"]), r["model"]) for r in csv.DictReader(open(path))]


def multiplier(ov, day):
    """m(day) for a hazard_multiplier overlay."""
    f = ov["form"]
    if f["type"] != "hazard_multiplier":
        raise ValueError(f"overlay {ov['id']}: unknown form {f['type']}")
    m, start, hold_end, n = float(f["multiplier"]), _d(f["start"]), _d(f["hold_end"]), int(f["decay_days"])
    if day < start:
        return 1.0
    if day <= hold_end:
        return m
    k = (day - hold_end).days
    if k < n:
        return m + (1.0 - m) * k / n
    return 1.0


def multipliers(ov, as_of, n=180):
    a = _d(as_of)
    return np.array([multiplier(ov, a + timedelta(days=i)) for i in range(n)])


def resolving_release(ov, as_of, rel=None):
    """A release of the overlay's family dated on or after its creation and before this origin
    (lift condition a): the question the overlay adjusts has resolved for this origin."""
    rel = releases() if rel is None else rel
    hits = [(d, m) for f, d, m in rel if f == ov["family"] and _d(ov["created"]) <= d < _d(as_of)]
    return min(hits) if hits else None


def applicable(ov, as_of, rel=None):
    return (ov.get("status") == "active" and _d(as_of) >= _d(ov["created"])
            and resolving_release(ov, as_of, rel) is None)


def _quantile(cdf, p, as_of):
    i = int(np.searchsorted(cdf, p))
    a = _d(as_of)
    return str(a + timedelta(days=i)) if i < len(cdf) else f">{a + timedelta(days=len(cdf))}"


def curve(target, as_of, ov):
    """The overlay curve for one model target block (targets.<family>.with_signals). Pure: the input is not modified."""
    pmf = np.asarray(target["pmf180"], float)
    cdf = np.asarray(target["cdf180"], float)
    n = len(pmf)
    m = multipliers(ov, as_of, n)
    S_prev = 1.0 - np.concatenate([[0.0], np.cumsum(pmf)[:-1]])
    h = np.clip(np.where(S_prev > 1e-12, pmf / np.maximum(S_prev, 1e-12), 0.0), 0.0, 1 - 1e-9)
    R = np.cumprod((1.0 - m * h) / (1.0 - h))
    oc = 1.0 - (1.0 - cdf) * R
    a = _d(as_of)
    tail_ok = bool(m[-1] == 1.0)              # beyond the 180 days the ratio is constant only if m is back to 1
    by = {}
    for cp, pv in (target.get("by") or {}).items():
        if pv is None:
            by[cp] = None
            continue
        j = (_d(cp) - a).days
        r = R[j] if j < n else (R[-1] if tail_ok else None)
        by[cp] = None if r is None else float(1.0 - (1.0 - pv) * r)
    return dict(cdf180=[round(float(x), 4) for x in oc], by=by,
                p7=float(oc[6]), p14=float(oc[13]), p30=float(oc[29]),
                q10=_quantile(oc, .1, as_of), q25=_quantile(oc, .25, as_of), median=_quantile(oc, .5, as_of),
                q75=_quantile(oc, .75, as_of), q90=_quantile(oc, .9, as_of),
                survival_ratio_end=float(R[-1]), multiplier_today=float(m[0]))


def apply_all(forecast, overlays=None, rel=None):
    """{overlay_id: block} for every active overlay that applies to this forecast's origin. The forecast is
    not modified; the caller stores the result under forecast["overlays"]."""
    overlays = load() if overlays is None else overlays
    out = {}
    for ov in overlays:
        if not applicable(ov, forecast["as_of"], rel):
            continue
        t = forecast["targets"].get(ov["family"], {}).get("with_signals")
        if not t:
            continue
        f = ov["form"]
        out[ov["id"]] = dict(
            id=ov["id"], family=ov["family"], kind=ov["kind"], label=ov.get("label", ov["id"]), author=ov["author"],
            created=ov["created"], status=ov["status"], reason=ov["reason"], source_title=ov.get("source_title"),
            source_url=ov["source_url"], form=f, review_date=ov.get("review_date"),
            lift_conditions=[dict(id=c["id"], condition=c["condition"]) for c in ov.get("lift_conditions", [])],
            scope=ov.get("scope"), curve=curve(t, forecast["as_of"], ov))
    return out


def log_rows(forecast, block, created_at):
    rows = []
    for oid, o in block.items():
        t = forecast["targets"][o["family"]]["with_signals"]
        c = o["curve"]
        for cp, pv in t["by"].items():
            if pv is None or c["by"].get(cp) is None:
                continue
            rows.append([forecast["as_of"], oid, o["family"], cp, round(c["by"][cp], 4), round(pv, 4),
                         c["median"], c["q10"], c["q90"], created_at])
    return rows


def append_log(forecast, block, created_at=None, path=LOG):
    """Append rows for (as_of, overlay_id) pairs not already logged. Returns the number of rows added."""
    created_at = created_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    have = set()
    if os.path.exists(path):
        have = {(r["as_of"], r["overlay_id"]) for r in csv.DictReader(open(path))}
    rows = [r for r in log_rows(forecast, block, created_at) if (r[0], r[1]) not in have]
    if not rows:
        return 0
    new = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(LOG_COLS)
        w.writerows(rows)
    return len(rows)


def check(run_date, overlays=None, rel=None):
    """Lift and review conditions for a run date. Returns a list of flags (dicts with id, cond, level, text).
    Never edits anything: the owner acts on the flags."""
    overlays = load() if overlays is None else overlays
    rel = releases() if rel is None else rel
    rd = _d(run_date)
    flags = []
    sig_path = os.path.join(ROOT, "data", "signals.csv")
    nv_path = os.path.join(ROOT, "data", "named_versions.json")
    for ov in overlays:
        if ov.get("status") != "active":
            continue
        oid, fam, created = ov["id"], ov["family"], _d(ov["created"])
        r = resolving_release(ov, str(rd + timedelta(days=1)), rel)     # a release dated on or before the run date
        if r:
            flags.append(dict(id=oid, cond="a", level="FLAG", text=f"{oid}: lift condition (a) fired: {r[1]} released {r[0]}. "
                              "The overlay no longer applies to later origins. Owner to mark it retired in data/overlays.json."))
        if os.path.exists(sig_path):
            hits = sorted({(x["signal_id"], x["first_seen"], x["signal_code"]) for x in csv.DictReader(open(sig_path))
                           if x["family"] == fam and x["grade"] == "A" and x["first_seen"] and _d(x["first_seen"]) >= created})
            if hits:
                flags.append(dict(id=oid, cond="c", level="FLAG", text=f"{oid}: possible lift condition (c): grade A {fam} signal row(s) since {created}: "
                                  + ", ".join(f"{a} {c} first seen {b}" for a, b, c in hits) + ". Do not edit the overlay; owner to review."))
        if os.path.exists(nv_path):
            nv = json.load(open(nv_path)).get(fam)
            if nv:
                flags.append(dict(id=oid, cond="c", level="FLAG", text=f"{oid}: possible lift condition (c): data/named_versions.json names {nv!r} for {fam}. "
                                  "Do not edit the overlay; owner to review."))
        if ov.get("review_date") and rd >= _d(ov["review_date"]):
            flags.append(dict(id=oid, cond="d", level="FLAG", text=f"{oid}: review date {ov['review_date']} reached. The overlay runs out as defined "
                              f"(back to the model's hazard by {ov['form'].get('decay_end')}); it needs the owner's decision: retire it or approve a replacement."))
        if not r:
            flags.append(dict(id=oid, cond="-", level="info", text=f"{oid}: active; multiplier on {rd} is {multiplier(ov, rd):.2f}. "
                              "Conditions (b) and (c) also need the day's sweep read by hand: a first-party lift of the pause, or any first-party/build artifact naming the next model."))
    return flags


def _snapshot(origin):
    return json.load(open(os.path.join(ROOT, "history", f"forecast_{origin}.json")))


def show(origin):
    F = _snapshot(origin)
    blk = F.get("overlays") or apply_all(F)
    for oid, o in blk.items():
        t = F["targets"][o["family"]]["with_signals"]
        c = o["curve"]
        a = _d(origin)
        print(f"{oid} on the {origin} snapshot ({'frozen in the snapshot' if 'overlays' in F else 'computed now from the frozen model curve'}); multiplier {o['form']['multiplier']}")
        for lab, j in (("by Dec 15", (date(2026, 12, 15) - a).days), ):
            if 0 <= j < 180:
                print(f"  {lab:12s} model {t['cdf180'][j]:.3f}  overlay {c['cdf180'][j]:.3f}")
        for cp in list(t["by"])[:3]:
            print(f"  by {cp}  model {t['by'][cp]:.4f}  overlay {c['by'][cp]:.4f}")
        print(f"  median      model {t['median']}  overlay {c['median']}")
        print(f"  80% window  model {t['q10']} - {t['q90']}  overlay {c['q10']} - {c['q90']}")


def selftest():
    ok = True

    def t(cond, what):
        nonlocal ok
        print(("ok   " if cond else "FAIL ") + what)
        ok &= bool(cond)

    # The math checks run on the overlay as it stood while active (it was retired 2026-12-21,
    # after Opus 5.6 shipped); a separate check confirms a retired overlay is no longer applied.
    live_defs = load()
    t(not apply_all(_snapshot("2026-12-01"), [o for o in live_defs if o.get("status") != "active"]),
      "retired overlays are not applied")
    defs = [dict(o, status="active") if o["id"] == "opus-pause-2026-12" else o for o in live_defs]
    ov = next(o for o in defs if o["id"] == "opus-pause-2026-12")
    F = _snapshot("2026-12-01")
    before = json.dumps(F, indent=1)
    blk = apply_all(F, defs)
    t(json.dumps(F, indent=1) == before, "apply_all leaves the model forecast byte-identical (no mutation)")
    G = copy.deepcopy(F)
    G["overlays"] = blk
    t(json.dumps({k: v for k, v in G.items() if k != "overlays"}, indent=1) == before,
      "model keys serialise byte-identically with the overlay block added")
    t(list(blk) == ["opus-pause-2026-12"], "the active Opus overlay applies to the 2026-12-01 origin")
    c, mt = blk[ov["id"]]["curve"], F["targets"]["opus"]["with_signals"]
    oc, mc = np.array(c["cdf180"]), np.array(mt["cdf180"])
    t(np.all(np.diff(oc) >= -1e-12), "overlay curve is monotone (non-decreasing)")
    t(oc.min() >= 0 and oc.max() <= 1, "overlay curve is within [0, 1]")
    m = multipliers(ov, F["as_of"])
    t(np.all(oc <= mc + 1e-4) and np.all(oc[m < 1] < mc[m < 1]), "overlay <= model everywhere; strictly below from the first day with multiplier < 1")
    d31 = c["by"]["2026-12-31"]
    t(abs(d31 - 0.40) < 0.01, f"Opus by 2026-12-31 overlay {d31:.4f} is near the 0.40 judgement (model {mt['by']['2026-12-31']:.4f})")
    end = (_d(ov["form"]["decay_end"]) - _d(F["as_of"])).days
    t(np.all(m[end:] == 1.0) and m[end - 1] < 1.0, f"multiplier is back to exactly 1 from the decay end ({ov['form']['decay_end']}, day {end})")
    t(np.allclose(1 - oc[end:], (1 - mc[end:]) * c["survival_ratio_end"], atol=1.5e-4, rtol=0),
      "after the decay ends the overlay is the model's own curve times one constant survival ratio (cdf180 is rounded to 4 dp)")
    # exact form of the same check, on the unrounded ratio: R is constant after the decay
    pmf = np.array(mt["pmf180"])
    S_prev = 1 - np.concatenate([[0], np.cumsum(pmf)[:-1]])
    h = pmf / S_prev
    R = np.cumprod((1 - m * h) / (1 - h))
    t(np.all(R[end:] == R[end - 1]), "survival ratio overlay/model is exactly constant after the decay (hazards equal)")
    one = copy.deepcopy(ov)
    one["form"]["multiplier"] = 1.0
    c1 = curve(mt, F["as_of"], one)
    t(c1["cdf180"] == mt["cdf180"] and all(abs(c1["by"][k] - v) < 1e-15 for k, v in mt["by"].items()) and c1["median"] == mt["median"],
      "multiplier 1 reproduces the model exactly")
    ret = copy.deepcopy(defs)
    for o in ret:
        o["status"] = "retired"
    t(apply_all(F, ret) == {}, "retired overlays are ignored")
    t(apply_all(_snapshot("2026-11-30"), defs) == {}, "origins before the overlay's creation are not adjusted")
    fake = releases() + [("opus", date(2026, 12, 10), "Claude Opus 5.6 (test)")]
    G2 = copy.deepcopy(F)
    G2["as_of"] = "2026-12-11"
    t(apply_all(G2, defs, fake) == {}, "after the family ships (lift condition a) the overlay is not applied")
    t(any(f["cond"] == "a" for f in check("2026-12-11", defs, fake)), "check() flags condition (a) when the family has shipped")
    t(any(f["cond"] == "d" for f in check("2026-12-31", defs)) and not any(f["cond"] == "d" for f in check("2026-12-30", defs)),
      "check() flags the review date from 2026-12-31 on")
    rows = log_rows(F, blk, "2026-12-01T00:00:00Z")
    t(len(rows) == sum(v is not None for v in mt["by"].values()) and all(r[4] <= r[5] for r in rows),
      f"log rows: one per model checkpoint ({len(rows)}), overlay <= model on each")
    js = json.dumps(blk, allow_nan=False)
    t(bool(js), "overlay block is strict JSON (no NaN)")
    print("selftest", "passed" if ok else "FAILED")
    return 0 if ok else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--check" in argv:
        d = argv[argv.index("--check") + 1]
        for f in check(d):
            print(f"[{f['level']}] ({f['cond']}) {f['text']}")
        return 0
    if "--show" in argv:
        show(argv[argv.index("--show") + 1])
        return 0
    if "--log-frozen" in argv:
        origin = argv[argv.index("--log-frozen") + 1]
        F = _snapshot(origin)
        if "overlays" in F:
            print("the snapshot carries its own overlay block; live.py logged it")
            return 0
        n = append_log(F, apply_all(F))
        print(f"overlay_log.csv: {n} row(s) added for {origin}")
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
