"""Build the site page (../release-forecast.html) and the artifact body
(output/release-forecast.artifact.html) from the template plus the JSON outputs.

    python3 tools/build_page.py
"""
import json
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
F = json.load(open(os.path.join(ROOT, "output/forecast.json")))
B = json.load(open(os.path.join(ROOT, "output/backtest.json")))
R = json.load(open(os.path.join(ROOT, "data/input_registry.json")))
rel = pd.read_csv(os.path.join(ROOT, "data/anthropic_releases.csv"))
mk = pd.read_csv(os.path.join(ROOT, F.get("market_file", "data/raw/markets_2026-10-30.csv")))
TEXT = json.load(open(os.path.join(ROOT, "page_text.json")))

last = {}
for f in ["opus", "sonnet", "haiku", "fable", "mythos"]:
    r = rel[rel.family == f].sort_values("date").iloc[-1]
    last[f] = dict(model=r.model, date=r.date)


def q(platform, needle):
    m = mk[(mk.platform == platform) & mk.question.str.contains(needle, regex=False)]
    return float(m.prob.iloc[0]) if len(m) else None


claude6 = {
    "polymarket": {"2027-03-31": q("Polymarket", "Claude 6 released by March 31, 2027"),
                   "2027-06-30": q("Polymarket", "Claude 6 released by June 30, 2027"),
                   "2027-12-31": q("Polymarket", "Claude 6 released by December 31, 2027")},
    "manifold": {"2026-12-31": q("Manifold", "Claude 6 release date: Before January 2027"),
                 "2027-03-31": q("Manifold", "Claude 6 release date: Before April 2027")},
}

meta = dict(TEXT)
meta.update(last_release=last, claude6_markets=claude6,
            n_origins=sum(v[2] for k, v in B.get("periods", {}).items() if k != "all") or 126,
            repo="https://github.com/JacobBrooke95/Claude-Model-Guide/tree/main/forecast")
gp = os.path.join(ROOT, "output/grades.json")
G = json.load(open(gp)) if os.path.exists(gp) else None
# voice-model forecast (voice.py): optional, the page hides the section when the file is missing
vp = os.path.join(ROOT, "output/voice_forecast.json")
V = json.load(open(vp)) if os.path.exists(vp) else None
# The informational voice question (data/voice_tracking.json). A snapshot frozen before the question existed has
# no `tracking` list, so it is worked out here for the snapshot's own date; it is not part of the frozen forecast.
VT = None
if V is not None and "tracking" not in V:
    try:
        import sys
        sys.path.insert(0, ROOT)
        import voice                       # changes into forecast/; every path in this file is absolute
        VT = voice.tracking(V["as_of"])
    except Exception as e:                 # informational: never stop the page
        print(f"voice tracking question not shown: {type(e).__name__}: {e}")
# Judgement overlays (data/overlays.json, tools/overlay.py). A snapshot made after overlays existed carries its own
# block; one frozen before (2026-12-01) gets it computed here from its model curve, for display. The model's
# numbers are read from the snapshot either way and are never changed.
OVS, OV_SRC = F.get("overlays"), "snapshot"
if OVS is None:
    import sys
    sys.path.insert(0, HERE)
    try:
        import overlay
        OVS, OV_SRC = overlay.apply_all(F), "computed at page build from the frozen model curve"
    except Exception as e:                 # never stop the page
        print(f"judgement overlays not shown: {type(e).__name__}: {e}")
        OVS = {}
scp = os.path.join(ROOT, "output/scorecard.json")
OV_SCORES = (json.load(open(scp)).get("overlays") or {}) if os.path.exists(scp) else {}
# Interaction watch (data/interaction_watch.json; DAILY_RUNBOOK.md section 13): a no-probability tracker of what
# Claude models can take in and give out in real time, and of interaction-model rumors. Optional: hidden when missing.
iwp = os.path.join(ROOT, "data/interaction_watch.json")
try:
    IW = json.load(open(iwp)) if os.path.exists(iwp) else None
except Exception as e:                     # informational: never stop the page
    print(f"interaction watch not shown: {type(e).__name__}: {e}")
    IW = None
# 2027 outlook (output/outlook_2027.json): static research output, written by hand from research/2027/OUTLOOK.md and
# refreshed only by hand (WEEKLY_RUNBOOK.md). No run writes it. Optional: the card is hidden when the file is missing.
olp = os.path.join(ROOT, "output/outlook_2027.json")
try:
    OL = json.load(open(olp)) if os.path.exists(olp) else None
except Exception as e:                     # informational: never stop the page
    print(f"2027 outlook not shown: {type(e).__name__}: {e}")
    OL = None
data = dict(forecast=F, backtest=B, registry=R, meta=meta, grades=G, voice=V, voice_tracking=VT, interaction=IW, outlook=OL,
            overlays=OVS or {}, overlays_source=OV_SRC, overlay_scores=OV_SCORES)
blob = json.dumps(data, default=str, separators=(",", ":")).replace("</", "<\\/")
tpl = open(os.path.join(ROOT, "page_template.html")).read()
body = tpl.replace("/*__DATA__*/null", blob)

# The (i) info disclosure is the site's shared component: CSS in ../styles.css between the
# info-disclosure markers, behaviour in ../info.js. The site page loads both files; the
# artifact has no access to them, so it gets a copy of each inlined.
css = open(os.path.join(ROOT, "..", "styles.css")).read()
info_css = css[css.index("/* >>> info-disclosure */"):css.index("/* <<< info-disclosure */")]
info_js = open(os.path.join(ROOT, "..", "info.js")).read()

# artifact: body only (the artifact host adds the document skeleton)
open(os.path.join(ROOT, "output/release-forecast.artifact.html"), "w").write(
    body.replace("</style>", info_css + "</style>", 1) + "<script>\n" + info_js + "</script>\n")

# site page: full document with the site's navbar
title_end = body.index("</title>") + len("</title>")
head_bits, rest = body[:title_end], body[title_end:]
site = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
{head_bits}
<link rel="stylesheet" href="styles.css?v=8">
"""
style_end = rest.index("</style>") + len("</style>")
site += rest[:style_end] + """
<style>.navbar ul.nav-links { flex-wrap: wrap; } body { margin: 0; }</style>
</head>
<body>
    <nav class="navbar">
        <div class="container">
            <h1 class="logo">Jacob Brooke</h1>
            <ul class="nav-links">
                <li><a href="claude-models.html">Claude Guide</a></li>
                <li><a href="release-forecast.html" class="active">Release Forecast</a></li>
                <li><a href="capability-forecast.html">Capability Forecast</a></li>
                <li><a href="system-card-metrics.html">System Card Metrics</a></li>
                <li><a href="release-deltas.html">Release Deltas</a></li>
            </ul>
        </div>
    </nav>
""" + rest[style_end:] + '\n<script src="info.js?v=2" defer></script>\n</body>\n</html>\n'
open(os.path.join(ROOT, "..", "release-forecast.html"), "w").write(site)
print("built", len(site), "bytes")
