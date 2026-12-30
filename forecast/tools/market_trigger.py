"""Cadence trigger 4, smoothed: has a market moved 10+ points since the last snapshot?

Compares the 24-hour time-weighted average price now with the 24-hour average ending at
the last snapshot (12:00 UTC on its as-of date), for each family's nearest open rung and
its Dec 31 rung on Polymarket. Single readings of these thin markets swing 10-20 points
within hours (12-01..12-08 the Opus Dec 31 rung ranged 58-85% around ~70%), so a single
snapshot can cross the line on noise. Owner's decision, 2026-12-08: use a 24-hour average.

    python3 tools/market_trigger.py                 # compare with the newest snapshot in history/
    python3 tools/market_trigger.py 2026-12-07      # compare with a given snapshot date

A 10+ move counts only if the rung has $1,000 traded in total and $100 since the last snapshot
(snapshot volume: data/raw/markets_<date>.csv). Otherwise it is printed as "not counted".

    python3 tools/market_trigger.py --selftest

Read-only: writes nothing. Prints one line per rung and a final TRIGGER / NO TRIGGER line.
Kalshi is not used here (its public API often returns markets without prices); the daily
note reports Kalshi as context only.
"""
import csv
import datetime as dt
import glob
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
THRESHOLD = 10.0
# Owner's decision, 2026-12-30: a move counts only with real trading behind it. An untraded rung's price is
# the midpoint of whatever quotes are resting (12-30: Opus 5.7+ by Jan 31 "moved" +9.0 with no trade ever made).
MIN_VOLUME = 1000        # dollars traded on the rung in total
MIN_NEW_VOLUME = 100     # dollars traded on it since the last snapshot
WINDOW_H = 24
# Polymarket words the families differently: "Next Claude Opus (5.6+) ..." but "Next Fable Model (5.3+) ...".
# Until 2026-12-14 this pattern required "Claude", so Fable and Mythos were never checked.
RUNG = re.compile(r"^Next (?:Claude )?(Opus|Sonnet|Fable|Haiku|Mythos)(?: Model)? \(5\.\d\+\) released by (\w+ \d{1,2}), (\d{4})\?$")
QUERIES = ["Claude Opus", "Claude Sonnet", "Claude Fable", "Claude Haiku", "Claude Mythos", "Fable Model", "Mythos Model"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "claude-model-guide-forecast"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def rungs(now):
    """{family: [(end_date, question, yes_token, volume)]} for open 'released by <date>' rungs."""
    out, seen = {}, set()
    for q in QUERIES:
        j = get("https://gamma-api.polymarket.com/public-search?limit_per_type=50&events_status=active&q=" + urllib.parse.quote(q))
        for ev in j.get("events") or []:
            for m in ev.get("markets") or []:
                qn = (m.get("question") or "").strip()
                mm = RUNG.match(qn)
                if not mm or m.get("closed") or qn in seen:
                    continue
                try:
                    end = dt.datetime.strptime(f"{mm.group(2)} {mm.group(3)}", "%B %d %Y").date()
                    tok = json.loads(m["clobTokenIds"])[0]
                except Exception:
                    continue
                if end < now.date():
                    continue
                seen.add(qn)
                out.setdefault(mm.group(1), []).append((end, qn, tok, float(m.get("volume") or 0)))
    return out


def twap(token, end_ts):
    """Time-weighted average YES price (0-100) over the WINDOW_H hours ending at end_ts."""
    start = end_ts - WINDOW_H * 3600
    # clob.polymarket.com/prices-history was retired (HTTP 410, seen 2026-12-11); its
    # replacement takes token_id/start/end/bucket_seconds and pages through a cursor.
    base = (f"https://data-api.polymarket.com/v2/prices-history?token_id={token}"
            f"&start={start}&end={end_ts}&bucket_seconds=600&limit=500")
    h, cursor = [], None
    for _ in range(20):
        j = get(base + (f"&cursor={urllib.parse.quote(cursor)}" if cursor else ""))
        h += j.get("data") or []
        pg = j.get("pagination") or {}
        cursor = pg.get("next_cursor")
        if not (pg.get("has_more") and cursor):
            break
    pts = sorted((p["timestamp"], float(p["price"])) for p in h if start <= p["timestamp"] <= end_ts)
    if not pts:
        return None, 0
    total, acc = 0.0, 0.0
    for (t0, p0), (t1, _) in zip(pts, pts[1:] + [(end_ts, None)]):
        w = max(t1 - t0, 0)
        acc += p0 * w
        total += w
    avg = acc / total if total else pts[-1][1]
    return 100 * avg, len(pts)


def last_snapshot(arg):
    if arg:
        return arg
    files = sorted(glob.glob(os.path.join(HERE, "..", "history", "forecast_2*.json")))
    return os.path.basename(files[-1])[len("forecast_"):-len(".json")]


def snapshot_volumes(snap):
    """{question: volume} from the snapshot's markets file, or None if there is no such file."""
    p = os.path.join(HERE, "..", "data", "raw", f"markets_{snap}.csv")
    if not os.path.exists(p):
        return None
    return {r["question"]: float(r["volume"] or 0) for r in csv.DictReader(open(p)) if r["platform"] == "Polymarket"}


def traded(vol, before):
    """(counts?, why not). `before` is the rung's volume at the snapshot; None = unknown, so only the total is tested."""
    if vol < MIN_VOLUME:
        return False, f"only ${vol:,.0f} traded in total"
    if before is not None and vol - before < MIN_NEW_VOLUME:
        return False, f"only ${max(vol - before, 0):,.0f} traded since the snapshot"
    return True, ""


def selftest():
    assert not traded(0, 0)[0] and not traded(198, 189)[0]          # never traded; Mythos Jan 31, early December
    assert not traded(3609, 3609)[0]                                # busy once, no trade since the snapshot
    assert traded(2237, 1184)[0]                                    # Mythos Jan 31, 12-27 to 12-28: a real, traded move
    assert traded(5000, None)[0] and not traded(500, None)[0]
    print("market_trigger selftest passed")


def main(argv):
    if argv == ["--selftest"]:
        selftest()
        return 0
    snap = last_snapshot(argv[0] if argv else None)
    now = dt.datetime.now(dt.timezone.utc)
    base_ts = int(dt.datetime.fromisoformat(snap + "T12:00:00+00:00").timestamp())
    now_ts = int(now.timestamp())
    fired = []
    print(f"24h average now vs 24h average ending {snap} 12:00 UTC (threshold {THRESHOLD:.0f} points)")
    vols, found = snapshot_volumes(snap), rungs(now)
    if vols is None:
        print(f"  no markets file for {snap}: testing total volume only")
    blind = bool(found) and not any(r[3] for rs in found.values() for r in rs)
    if blind:
        print("  WARNING: Polymarket returned no volume for any rung (API change?): the trading test is off, every move counts")
    for fam, rs in sorted(found.items()):
        rs.sort()
        # "Nearest" rung: the first one at least a week out (daily rungs a day or two away sit near 0)
        near = [r for r in rs if (r[0] - now.date()).days >= 7] or rs
        picks = {near[0][1]: near[0]}
        for r in rs:
            if r[0].month == 12 and r[0].day == 31:
                picks[r[1]] = r
        for end, qn, tok, vol in picks.values():
            a, na = twap(tok, now_ts)
            b, nb = twap(tok, base_ts)
            if a is None or b is None:
                print(f"  {fam:7s} {end}  unreadable (points now {na}, at snapshot {nb})")
                continue
            d = a - b
            big = abs(d) >= THRESHOLD
            ok, why = (True, "") if blind else traded(vol, None if vols is None else vols.get(qn, 0.0))
            flag = "" if not big else "  <-- 10+" if ok else f"  10+ but not counted: {why}"
            print(f"  {fam:7s} {end}  {b:5.1f} -> {a:5.1f}  ({d:+.1f})  ${vol:,.0f} traded{flag}")
            if big and ok:
                fired.append(f"{fam} {end}")
    print("TRIGGER: " + ", ".join(fired) if fired else "NO TRIGGER")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
