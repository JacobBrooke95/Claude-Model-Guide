"""Cadence trigger 4, smoothed: has a market moved 10+ points since the last snapshot?

Compares the 24-hour time-weighted average price now with the 24-hour average ending at
the last snapshot (12:00 UTC on its as-of date), for each family's nearest open rung and
its Dec 31 rung on Polymarket. Single readings of these thin markets swing 10-20 points
within hours (12-01..12-08 the Opus Dec 31 rung ranged 58-85% around ~70%), so a single
snapshot can cross the line on noise. Owner's decision, 2026-12-08: use a 24-hour average.

    python3 tools/market_trigger.py                 # compare with the newest snapshot in history/
    python3 tools/market_trigger.py 2026-12-07      # compare with a given snapshot date

Read-only: writes nothing. Prints one line per rung and a final TRIGGER / NO TRIGGER line.
Kalshi is not used here (its public API often returns markets without prices); the daily
note reports Kalshi as context only.
"""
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
    """{family: [(end_date, question, yes_token)]} for open 'released by <date>' rungs."""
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
                out.setdefault(mm.group(1), []).append((end, qn, tok))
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


def main(argv):
    snap = last_snapshot(argv[0] if argv else None)
    now = dt.datetime.now(dt.timezone.utc)
    base_ts = int(dt.datetime.fromisoformat(snap + "T12:00:00+00:00").timestamp())
    now_ts = int(now.timestamp())
    fired = []
    print(f"24h average now vs 24h average ending {snap} 12:00 UTC (threshold {THRESHOLD:.0f} points)")
    for fam, rs in sorted(rungs(now).items()):
        rs.sort()
        # "Nearest" rung: the first one at least a week out (daily rungs a day or two away sit near 0)
        near = [r for r in rs if (r[0] - now.date()).days >= 7] or rs
        picks = {near[0][1]: near[0]}
        for r in rs:
            if r[0].month == 12 and r[0].day == 31:
                picks[r[1]] = r
        for end, qn, tok in picks.values():
            a, na = twap(tok, now_ts)
            b, nb = twap(tok, base_ts)
            if a is None or b is None:
                print(f"  {fam:7s} {end}  unreadable (points now {na}, at snapshot {nb})")
                continue
            d = a - b
            flag = "  <-- 10+" if abs(d) >= THRESHOLD else ""
            print(f"  {fam:7s} {end}  {b:5.1f} -> {a:5.1f}  ({d:+.1f}){flag}")
            if flag:
                fired.append(f"{fam} {end}")
    print("TRIGGER: " + ", ".join(fired) if fired else "NO TRIGGER")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
