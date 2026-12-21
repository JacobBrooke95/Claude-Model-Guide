#!/usr/bin/env python3
"""Regenerate the data blocks in claude-models.html and the forecast's release
table from the JSON files under data/.

    python3 scripts/build-site-data.py            # rewrite whatever is stale
    python3 scripts/build-site-data.py --check    # exit 1 if anything is stale
    python3 scripts/build-site-data.py --list     # show the generated regions

Sources (see data/README.md):
    data/models.json        families, every release, price fields
    data/benchmarks.json    every benchmark chart's rows, with provenance
    data/board-checks.json  third-party boards and per-(model, board) checks
    capability/aeci/output/aeci_forecast.json
                            the AECI forecast model's output (aeci-v3.2); only the
                            fan, headline, next-release cases and display rules the
                            charts need are copied, never the whole 200 KB file

Outputs:
    claude-models.html                    the regions between
                                          "// >>> generated:NAME" and
                                          "// <<< generated:NAME"
    capability-forecast.html              the same, for the aeci-v3.2 forecast (the only
                                          page that draws it)
    forecast/data/anthropic_releases.csv  the whole file

The data stays inline in the page on purpose: scripts/predict-releases.js lifts
the release-data block out of the HTML and runs it, and forecast/engine/
backtest.py shells out to that script. A runtime fetch would break both.

Python rather than Node because the two other build steps (build-system-cards.py
and the pre-commit hook that calls this with --check) are Python, and the CSV
half needs no JS. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "claude-models.html"
CAP_PAGE = ROOT / "capability-forecast.html"
AECI_FORECAST = ROOT / "capability" / "aeci" / "output" / "aeci_forecast.json"
AECI_FORECAST_SRC = "capability/aeci/output/aeci_forecast.json"
CSV = ROOT / "forecast" / "data" / "anthropic_releases.csv"
DATA = ROOT / "data"

CSV_COLUMNS = ["release_id", "date", "family", "model", "version", "generation", "access",
               "price_in", "price_out", "colaunch_group", "source_url", "note"]

# Provenance fields. They live in the JSON and are never written into the page.
META_KEYS = {"source", "source_url", "as_of", "note", "caveats", "derivation"}

# region name -> (benchmarks.json chart id, key inside the chart, JS const name)
CHART_REGIONS = [
    ("osworld",          "osworld",            "series", "benchmarkData"),
    ("vending-bench-2",  "vending_bench_2",    "series", "earningsData"),
    ("vending-arena",    "vending_bench_arena", "rounds", "rounds"),
    ("gdpval",           "gdpval_aa",          "series", "gdpvalData"),
    ("arc-agi-2",        "arc_agi_2",          "series", "arcData"),
    ("arc-agi-3",        "arc_agi_3",          "series", "arc3Data"),
    ("arc-agi-3-adapter", "arc_agi_3",         "adapter", "arc3Adapter"),
    ("hle",              "hle",                "series", "hleData"),
    ("forecastbench",    "forecastbench",      "series", "fbData"),
    ("forecastbench-ref", "forecastbench",     "reference", "fbRef"),
    ("aeci-dec4",        "aeci",               "released_dec4_post", "aeciDec4"),
    ("aeci-drift",       "aeci",               "drift",  "aeciDrift"),
    ("aeci-internal",    "aeci",               "internal_models", "aeciInternal"),
    ("aeci-openai",      "aeci",               "post_openai", "aeciOpenAI"),
    ("radar-axes",       "capability_profile", "axes",   "axes"),
    ("radar-models",     "capability_profile", "models", "models"),
    ("rli",              "rli",                "series", "rliData"),
    ("swe-bench-pro",    "swe_bench_pro",      "series", "sweData"),
    ("terminal-bench",   "terminal_bench_2_1", "series", "tbData"),
]

STATUSES = {"listed", "pending", "not_applicable", "uncheckable"}


class DataError(Exception):
    pass


def load(name: str):
    path = DATA / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise DataError(f"{path.relative_to(ROOT)}: {e}") from e


def check_date(value, where: str) -> str:
    try:
        if not isinstance(value, str) or datetime.date.fromisoformat(value).isoformat() != value:
            raise ValueError
    except ValueError:
        raise DataError(f"{where}: {value!r} is not a YYYY-MM-DD date") from None
    return value


def short(model: str) -> str:
    """'Claude Opus 5.5' -> 'Opus 5.5', the label the charts use."""
    return model[len("Claude "):] if model.startswith("Claude ") else model


# ---------------------------------------------------------------- JS output

IDENT = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")


def js_scalar(v) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return "'" + v.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"
    raise DataError(f"cannot write {type(v).__name__} as JS")


def js_inline(v) -> str:
    if isinstance(v, dict):
        if not v:
            return "{}"
        return "{ " + ", ".join(f"{js_key(k)}: {js_inline(x)}" for k, x in v.items()) + " }"
    if isinstance(v, list):
        return "[" + ", ".join(js_inline(x) for x in v) + "]"
    return js_scalar(v)


def js_key(k: str) -> str:
    return k if IDENT.match(k) else js_scalar(k)


def holds_rows(v) -> bool:
    """True when v contains a list of objects, which always gets one row per line."""
    if isinstance(v, list):
        return any(isinstance(x, (dict, list)) for x in v) or any(holds_rows(x) for x in v)
    if isinstance(v, dict):
        return any(holds_rows(x) for x in v.values())
    return False


def js(v, indent: str, width: int = 110) -> str:
    """Pretty-print v as a JS literal: leaf rows on one line, containers expanded."""
    if not isinstance(v, (dict, list)) or not v:
        return js_inline(v)
    one = js_inline(v)
    if not holds_rows(v) and (isinstance(v, dict) or len(indent) + len(one) <= width):
        return one  # a leaf row is one line however long; only containers expand
    inner = indent + "    "
    if isinstance(v, dict):
        body = ",\n".join(f"{inner}{js_key(k)}: {js(x, inner, width)}" for k, x in v.items())
        return "{\n" + body + "\n" + indent + "}"
    body = ",\n".join(f"{inner}{js(x, inner, width)}" for x in v)
    return "[\n" + body + "\n" + indent + "]"


def strip_meta(v):
    if isinstance(v, dict):
        return {k: strip_meta(x) for k, x in v.items() if k not in META_KEYS}
    if isinstance(v, list):
        return [strip_meta(x) for x in v]
    return v


# ------------------------------------------------------------------ releases

def validate_models(models) -> dict:
    fams = {f["key"] for f in models["families"]}
    by_id = {}
    for r in models["releases"]:
        where = f"models.json release {r.get('id')!r}"
        for k in ("id", "date", "family", "model", "version", "generation", "access", "url"):
            if k not in r:
                raise DataError(f"{where}: missing {k!r}")
        if r["id"] in by_id:
            raise DataError(f"{where}: duplicate id")
        check_date(r["date"], where)
        if r["family"] not in fams and r["family"] != "legacy":
            raise DataError(f"{where}: unknown family {r['family']!r}")
        if r["access"] not in ("ga", "restricted"):
            raise DataError(f"{where}: access must be 'ga' or 'restricted'")
        if (r.get("price_in") is None) != (r.get("price_out") is None):
            raise DataError(f"{where}: price_in and price_out must both be set or both null")
        by_id[r["id"]] = r
    dates = [r["date"] for r in models["releases"]]
    if dates != sorted(dates):
        raise DataError("models.json: releases must be in date order (the CSV is written in file order)")
    return by_id


def model_data(models) -> dict:
    """The page's modelData: one entry per family, releases in date order."""
    out = {}
    for fam in models["families"]:
        rows = []
        for r in models["releases"]:
            if r["family"] != fam["key"]:
                continue
            row = {"version": r.get("site_label", r["model"]), "date": r["date"]}
            flag = r.get("site_flag", "restricted" if r["access"] == "restricted" else None)
            if flag not in (None, "restricted", "notReleased"):
                raise DataError(f"models.json release {r['id']!r}: bad site_flag {flag!r}")
            if flag:
                row[flag] = True
            row["url"] = r["url"]
            rows.append(row)
        if not rows:
            raise DataError(f"models.json: family {fam['key']!r} has no releases")
        out[fam["key"]] = {"name": fam["name"], "tier": fam["tier"],
                           "headerClass": fam["headerClass"], "releases": rows}
    return out


def pricing_rows(models) -> list:
    """The pricing chart, derived from the release list.

    Per family: the bars are the newest generally available release's price; `prev`
    is the price the family carried before its most recent change, named after the
    last model that had it and dated to the first release at today's price.
    """
    rows = []
    for fam in models["pricing_chart"]["families"]:
        rel = [r for r in models["releases"]
               if r["family"] == fam and r["access"] == "ga" and r.get("price_in") is not None]
        if not rel:
            raise DataError(f"models.json pricing_chart: no priced GA release for {fam!r}")
        cur = rel[-1]
        price = (cur["price_in"], cur["price_out"])
        row = {"name": short(cur["model"]), "family": fam, "input": price[0], "output": price[1]}
        if cur.get("price_long"):
            row["long"] = cur["price_long"]
        i = len(rel) - 1
        while i > 0 and (rel[i - 1]["price_in"], rel[i - 1]["price_out"]) == price:
            i -= 1
        if i > 0:
            old = rel[i - 1]
            row["prev"] = {"model": short(old["model"]), "input": old["price_in"],
                           "output": old["price_out"], "until": rel[i]["date"]}
        rows.append(row)
    return rows


def csv_text(models) -> str:
    def cell(v, where):
        s = "" if v is None else (v if isinstance(v, str) else repr(v))
        # The file is written unquoted, as it always has been (pandas reads a quote in
        # mid-field literally). That only works while no field needs quoting.
        if "," in s or "\n" in s or "\r" in s or s.startswith('"'):
            raise DataError(f"{where}: {s!r} has a comma, newline or leading quote, "
                            "which the unquoted CSV cannot carry")
        return s

    lines = [",".join(CSV_COLUMNS)]
    for r in models["releases"]:
        where = f"models.json release {r['id']!r}"
        lines.append(",".join(cell(v, where) for v in (
            r["id"], r["date"], r["family"], r["model"], r["version"], r["generation"], r["access"],
            r.get("price_in"), r.get("price_out"), r.get("colaunch_group"), r["url"], r.get("note"))))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- benchmarks

def validate_benchmarks(bench, models) -> None:
    release_date = {short(r["model"]): r["date"] for r in models["releases"]}
    release_date.update({r["site_label"]: r["date"] for r in models["releases"] if "site_label" in r})

    def rows_of(v):
        if isinstance(v, dict):
            if "model" in v and "date" in v:
                yield v
            for x in v.values():
                yield from rows_of(x)
        elif isinstance(v, list):
            for x in v:
                yield from rows_of(x)

    for cid, chart in bench["charts"].items():
        for row in rows_of(chart):
            where = f"benchmarks.json {cid} {row['model']!r}"
            check_date(row["date"], where)
            if "as_of" in row:
                check_date(row["as_of"], where + " as_of")
            want = release_date.get(row["model"])
            # A chart point sits at its model's release date. Arena rounds are dated by
            # round instead, so their entries carry no date and are not checked here.
            if want and want != row["date"]:
                raise DataError(f"{where}: date {row['date']} is not the release date {want} in models.json")

    validate_aeci_dec4(bench["charts"]["aeci"], models)
    validate_aeci_extra(bench["charts"]["aeci"], models)


def validate_aeci_dec4(aeci, models) -> None:
    """The main AECI chart's released series, from Anthropic's 2026-12-04 post.

    Each row names its models.json release, sits at that release's public date, and
    agrees with internal_models.same_figure (the capability forecast reads that copy).
    """
    by_id = {r["id"]: r for r in models["releases"]}
    rows = aeci["released_dec4_post"]["points"]
    same = {r["name"]: r for r in aeci["internal_models"]["same_figure"]}
    for row in rows:
        where = f"benchmarks.json aeci.released_dec4_post {row.get('post_label')!r}"
        for k in ("model", "post_label", "release_id", "fam", "series", "date", "internal_month",
                  "internal_date", "x_decimal_year", "score", "source"):
            if k not in row:
                raise DataError(f"{where}: missing {k!r}")
        rel = by_id.get(row["release_id"])
        if rel is None:
            raise DataError(f"{where}: no release {row['release_id']!r} in models.json")
        if row["date"] != rel["date"]:
            raise DataError(f"{where}: date {row['date']} is not the public release date {rel['date']}")
        if row["series"] not in ("top", "other"):
            raise DataError(f"{where}: series must be 'top' or 'other'")
        x = row["x_decimal_year"]
        day = datetime.date(int(x), 1, 1) + datetime.timedelta(days=round((x - int(x)) * 365))
        if check_date(row["internal_date"], where) != day.isoformat():
            raise DataError(f"{where}: internal_date should be {day} for x = {x}")
        ref = same.get(row["post_label"])
        if ref is None or ref["score"] != row["score"] or ref["x"] != x or ref.get("nov6") != row.get("nov6"):
            raise DataError(f"{where}: disagrees with internal_models.same_figure")
    if len(rows) != len(same):
        raise DataError("benchmarks.json aeci: released_dec4_post and internal_models.same_figure list different models")
    # The working paper's extra internal models: read off a figure, so kept under their own
    # key (the forecasts read only internal_models.points) and always marked as read-offs
    im = aeci["internal_models"]
    for row in im.get("paper_points", []):
        where = f"benchmarks.json aeci.internal_models.paper_points {row.get('model')!r}"
        for k in ("model", "paper_name", "short", "chart_label", "date", "score", "on_frontier", "value_type", "source"):
            if k not in row:
                raise DataError(f"{where}: missing {k!r}")
        check_date(row["date"], where)
        if row["value_type"] != "read_off_vector":
            raise DataError(f"{where}: value_type must be 'read_off_vector'")
    for row in im["points"]:
        if row.get("value_type") != "exact":
            raise DataError(f"benchmarks.json aeci.internal_models.points {row.get('model')!r}: only published values belong here "
                            "(the forecasts read this list); put read-offs in paper_points")
    shorts = [r.get("short") for r in im["points"] + im.get("paper_points", [])]
    if len(set(shorts)) != len(shorts):
        raise DataError("benchmarks.json aeci.internal_models: short labels must be unique")


def nov6_mapping(aeci) -> tuple:
    """Least-squares fit of the post's values on the November 6 card fit, over every
    released_dec4_post row with `nov6` set: piecewise-linear, continuous, hinge fixed
    at converted_nov6.mapping.hinge. Returns (intercept, slope_below, slope_above,
    residuals by post_label, the mapping as a function)."""
    h = aeci["converted_nov6"]["mapping"]["hinge"]
    pairs = [(r["post_label"], r["nov6"], r["score"]) for r in aeci["released_dec4_post"]["points"]
             if r.get("nov6") is not None]
    rows = [[1.0, min(v - h, 0.0), max(v - h, 0.0)] for _, v, _ in pairs]
    ys = [y for _, _, y in pairs]
    # normal equations, 3x3, Gauss-Jordan with partial pivoting
    m = [[sum(r[i] * r[j] for r in rows) for j in range(3)] + [sum(r[i] * y for r, y in zip(rows, ys))]
         for i in range(3)]
    for c in range(3):
        piv = max(range(c, 3), key=lambda k: abs(m[k][c]))
        m[c], m[piv] = m[piv], m[c]
        for k in range(3):
            if k != c:
                f = m[k][c] / m[c][c]
                m[k] = [a - f * b for a, b in zip(m[k], m[c])]
    a, b1, b2 = (m[i][3] / m[i][i] for i in range(3))

    def fn(v):
        return a + b1 * min(v - h, 0.0) + b2 * max(v - h, 0.0)
    return a, b1, b2, {name: y - fn(v) for name, v, y in pairs}, fn


def validate_aeci_extra(aeci, models) -> None:
    """The main AECI chart's added marks: the post's OpenAI series, and the Claude
    models the post does not plot, converted from the November 6 card fit.

    The mapping's stored parameters and fit statistics are refitted here from the
    pairs, and every converted value and +/- recomputed from them."""
    by_id = {r["id"]: r for r in models["releases"]}
    oai = aeci["post_openai"]["points"]
    for row in oai:
        where = f"benchmarks.json aeci.post_openai {row.get('model')!r}"
        for k in ("model", "date", "month", "x_decimal_year", "score", "labelled_by_anthropic"):
            if k not in row:
                raise DataError(f"{where}: missing {k!r}")
        x = row["x_decimal_year"]
        day = datetime.date(int(x), 1, 1) + datetime.timedelta(days=round((x - int(x)) * 365))
        if check_date(row["date"], where) != day.isoformat():
            raise DataError(f"{where}: date should be {day} for x = {x}")
    if [r["date"] for r in oai] != sorted(r["date"] for r in oai):
        raise DataError("benchmarks.json aeci.post_openai: points must be in date order")

    conv = aeci["converted_nov6"]
    mp = conv["mapping"]
    a, b1, b2, res, fn = nov6_mapping(aeci)
    rmse = (sum(r * r for r in res.values()) / len(res)) ** 0.5
    worst = max(res, key=lambda k: abs(res[k]))
    want = {"intercept": round(a, 3), "slope_below": round(b1, 4), "slope_above": round(b2, 4),
            "n": len(res), "rmse": round(rmse, 2), "max_residual": round(abs(res[worst]), 2),
            "max_residual_model": worst,
            "fitted_range": [min(r["nov6"] for r in aeci["released_dec4_post"]["points"] if r.get("nov6") is not None),
                             max(r["nov6"] for r in aeci["released_dec4_post"]["points"] if r.get("nov6") is not None)]}
    for k, v in want.items():
        if mp.get(k) != v:
            raise DataError(f"benchmarks.json aeci.converted_nov6.mapping.{k}: {mp.get(k)!r}, refit gives {v!r}")
    if {k: round(v, 2) for k, v in res.items()} != mp.get("residuals"):
        raise DataError("benchmarks.json aeci.converted_nov6.mapping.residuals: do not match the refit")
    on_post = {r["release_id"] for r in aeci["released_dec4_post"]["points"]}
    lo, hi = want["fitted_range"]
    for row in conv["points"]:
        where = f"benchmarks.json aeci.converted_nov6 {row.get('model')!r}"
        for k in ("model", "release_id", "fam", "date", "nov6", "nov6_pm", "score", "pm", "source"):
            if k not in row:
                raise DataError(f"{where}: missing {k!r}")
        rel = by_id.get(row["release_id"])
        if rel is None:
            raise DataError(f"{where}: no release {row['release_id']!r} in models.json")
        if row["date"] != rel["date"]:
            raise DataError(f"{where}: date {row['date']} is not the public release date {rel['date']}")
        if row["release_id"] in on_post:
            raise DataError(f"{where}: the post plots this model; use its value, not a conversion")
        if round(fn(row["nov6"]), 1) != row["score"]:
            raise DataError(f"{where}: score should be {round(fn(row['nov6']), 1)} (mapping of {row['nov6']})")
        if round((mp["rmse"] ** 2 + row["nov6_pm"] ** 2) ** 0.5, 1) != row["pm"]:
            raise DataError(f"{where}: pm should be sqrt(rmse^2 + nov6_pm^2)")
        if not (lo - 2 <= row["nov6"] <= hi + 2) and not row.get("extrapolated"):
            raise DataError(f"{where}: nov6 {row['nov6']} is outside the fitted range; flag it `extrapolated`")
    for row in conv["no_value"]:
        if row["release_id"] not in by_id:
            raise DataError(f"benchmarks.json aeci.converted_nov6.no_value {row['name']!r}: unknown release_id")


def aeci_converted_page(aeci) -> dict:
    """What the page needs of converted_nov6: the mapping's numbers and the rows."""
    mp = aeci["converted_nov6"]["mapping"]
    return {
        "mapping": {k: mp[k] for k in ("hinge", "intercept", "slope_below", "slope_above", "n", "rmse",
                                       "max_residual", "max_residual_model", "fitted_range")},
        "points": strip_meta(aeci["converted_nov6"]["points"]),
    }


# ------------------------------------------------------- AECI forecast (aeci-v3.2)

QUANTS = ("lo95", "lo80", "lo50", "median", "hi50", "hi80", "hi95")


def aeci_forecast_page() -> dict:
    """What capability-forecast.html needs of capability/aeci/output/aeci_forecast.json: the display rules,
    the fans up to display.main_chart_until, the headline, the end-2027 scenario and the
    next-release cases. The model itself is never re-run here."""
    where = AECI_FORECAST_SRC
    try:
        doc = json.loads(AECI_FORECAST.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise DataError(f"{where}: {e}") from None
    try:
        meta, disp, head, fan, nr = doc["metadata"], doc["display"], doc["headline"], doc["fan"], doc["next_release"]
    except KeyError as e:
        raise DataError(f"{where}: missing {e}") from None

    as_of = check_date(meta["as_of"], f"{where} metadata.as_of")
    until = check_date(disp["main_chart_until"], f"{where} display.main_chart_until")
    caveats = disp["caveats"]
    if not (isinstance(caveats, list) and len(caveats) == 5 and all(isinstance(c, str) and c for c in caveats)):
        raise DataError(f"{where}: display.caveats must be five sentences")
    cap = float(disp["cap"])

    def ordered(q, w):
        vals = [q[k] for k in QUANTS if k in q]
        if any(b < a for a, b in zip(vals, vals[1:])):
            raise DataError(f"{w}: quantiles out of order")
        return q

    def fan_rows(rows, name):
        out, last = [], as_of
        for r in rows:
            d = check_date(r["date"], f"{where} fan.{name}")
            if d <= last:
                raise DataError(f"{where} fan.{name} {d}: dates must rise and start after as_of")
            last = d
            if d > until:
                break
            out.append(ordered({"date": d, **{k: r[k] for k in QUANTS}}, f"{where} fan.{name} {d}"))
        if not out or out[-1]["date"] != until:
            raise DataError(f"{where} fan.{name}: no row at main_chart_until {until}")
        return out

    def q3(q):
        return {k: q[k] for k in ("median", "lo80", "hi80")}

    nowi, nowr = head["internal_frontier_now"], head["released_frontier_now"]
    live = doc["history"].get("live_released")   # an early version standing in for the released model
    next_rows = []
    for fam, label in (("opus", "Opus"), ("fable", "Fable / Mythos"), ("sonnet", "Sonnet")):
        r = nr[fam]
        row = {"family": fam, "label": label, "date": check_date(r["expected_date"]["median"], f"{where} {fam}"),
               "dateQ10": r["expected_date"]["q10"], "dateQ90": r["expected_date"]["q90"],
               "caseA": r["case_a"]["aeci"], "caseAWeight": r["mixture"]["case_a_weight"],
               "prev": r["predecessor"]["model"]
               + (", early version" if live and r["predecessor"]["model"] == live["name"] else ""), "prevAeci": r["predecessor"]["aeci"],
               "caseB": q3(ordered(r["case_b"]["aeci"], f"{where} {fam} case_b")),
               "headline": r["headline_number"], "lowConfidence": "low confidence" in r["headline_number"]}
        if fam == "opus" and "opus_overlay" in nr:   # only while the release forecast carries a pause overlay
            row["overlayDate"] = check_date(nr["opus_overlay"]["expected_date"]["median"], f"{where} opus_overlay")
        next_rows.append(row)
    hk = nr["haiku"]
    haiku = {"family": "haiku", "label": "Haiku", "date": check_date(hk["expected_date"]["median"], f"{where} haiku"),
             "offset": q3(ordered(hk["offset_below_internal_frontier"], f"{where} haiku offset")),
             "nObserved": len(hk["offsets_observed"])}
    sc = head["scenario_end_2027"]
    return {
        "version": meta["model_version"], "asOf": as_of, "dataCutoff": meta["data_cutoff"],
        "caveats": caveats, "until": until, "scenarioUntil": disp["scenario_until"],
        "cap": cap, "capNote": disp["cap_note"],
        "now": {
            "internal": {"value": nowi["value"], "model": nowi["model"], "date": nowi["internal_date"]},
            "released": {"value": nowr["value"], "model": nowr["model"], "date": nowr["public_date"]},
        },
        "fan": {"internal": fan_rows(fan["internal"], "internal"), "released": fan_rows(fan["released"], "released")},
        "headline": {
            "internal": {d: q3(v) for d, v in head["internal_frontier"].items()},
            "released": {d: q3(v) for d, v in head["released_frontier"].items()},
        },
        "scenario": {"date": disp["scenario_until"], "internal": q3(sc["internal"]), "released": q3(sc["released"])},
        "next": next_rows,
        "haiku": haiku,
    }


def aeci_history_page() -> list:
    """The post's points from aeci_forecast.json history.points, for capability-forecast.html's AECI view."""
    where = AECI_FORECAST_SRC
    doc = json.loads(AECI_FORECAST.read_text(encoding="utf-8"))
    out = []
    for p in doc["history"]["points"]:
        internal = p["kind"] == "internal"
        d = p["internal_date"] if internal else p["public_date"]
        check_date(d, f"{where} history.points {p['name']}")
        if not isinstance(p["aeci"], (int, float)):
            raise DataError(f"{where} history.points {p['name']}: no value")
        out.append({"name": p["name"], "family": p["family"], "kind": p["kind"], "series": p["series"], "date": d,
                    "internalDate": p["internal_date"], "aeci": p["aeci"]})
    # the live released frontier when the post does not plot it (aeci-v3.2: an early version of Opus 5.6)
    live = doc["history"].get("live_released")
    if live:
        for d in (live["public_date"], live["internal_date"]):
            check_date(d, f"{where} history.live_released")
        out.append({"name": live["name"], "family": live["family"], "kind": "released", "series": "live",
                    "date": live["public_date"], "internalDate": live["internal_date"], "aeci": live["aeci"],
                    "note": f"{live['label']}. Read off a figure in Anthropic's December 10, 2026 working paper ({live['accuracy']})"})
    return out


# ------------------------------------------------------------ board coverage

def board_coverage(checks_doc, models, by_id) -> dict:
    boards = checks_doc["boards"]
    board_ids = [b["id"] for b in boards]
    if len(set(board_ids)) != len(board_ids):
        raise DataError("board-checks.json: duplicate board id")
    for b in boards:
        for k in ("id", "name", "short", "url", "feeds", "tracked_since"):
            if k not in b:
                raise DataError(f"board-checks.json board {b.get('id')!r}: missing {k!r}")
        check_date(b["tracked_since"], f"board {b['id']} tracked_since")
        if b.get("last_checked"):
            check_date(b["last_checked"], f"board {b['id']} last_checked")
    board = {b["id"]: b for b in boards}

    explicit = {}
    for c in checks_doc["checks"]:
        where = f"board-checks.json check {c.get('model')!r} x {c.get('board')!r}"
        if c.get("model") not in by_id:
            raise DataError(f"{where}: no such release id in models.json")
        if c.get("board") not in board:
            raise DataError(f"{where}: no such board")
        if c.get("status") not in STATUSES:
            raise DataError(f"{where}: status must be one of {sorted(STATUSES)}")
        key = (c["model"], c["board"])
        if key in explicit:
            raise DataError(f"{where}: listed twice")
        released = by_id[c["model"]]["date"]
        for k in ("first_listed", "first_seen_by_site", "not_listed_as_of", "last_checked"):
            if c.get(k):
                check_date(c[k], f"{where} {k}")
        if c["status"] == "listed":
            if not (c.get("first_listed") or c.get("first_seen_by_site")):
                raise DataError(f"{where}: a listed row needs first_listed (a date the board or a "
                                "dated read establishes) or first_seen_by_site (an upper bound)")
            if c.get("first_listed") and not c.get("first_listed_basis"):
                raise DataError(f"{where}: first_listed needs first_listed_basis saying where the date comes from")
            if c.get("first_seen_by_site") and c["first_seen_by_site"] < released:
                raise DataError(f"{where}: first_seen_by_site is before the release date")
            if c.get("first_listed") and c.get("first_seen_by_site") and c["first_listed"] > c["first_seen_by_site"]:
                raise DataError(f"{where}: first_listed is after first_seen_by_site")
        elif c.get("first_listed") or c.get("first_seen_by_site") or c.get("value") is not None:
            raise DataError(f"{where}: only a listed row carries first_listed, first_seen_by_site or value")
        explicit[key] = c

    since = check_date(checks_doc["matrix"]["since"], "board-checks.json matrix.since")
    rows = []
    for r in models["releases"]:
        if r["family"] == "legacy":
            continue
        for b in boards:
            c = explicit.get((r["id"], b["id"]))
            if c is None:
                if r["date"] < b["tracked_since"]:
                    continue  # the site kept no record for this board that far back
                if r["access"] == "restricted":
                    c = {"status": "not_applicable",
                         "note": "Restricted access: third-party boards cannot run it."}
                else:
                    # A new release with no entry here yet: queued, never checked.
                    c = {"status": b.get("default_status", "pending"), "last_checked": None,
                         "note": "No check recorded yet."}
            status = c["status"]
            last = c["last_checked"] if "last_checked" in c else (
                b.get("last_checked") if status in ("pending", "listed") else None)
            if last and last < r["date"]:
                last = None  # a check made before the release says nothing about it
            rows.append({
                "model": r["id"], "board": b["id"], "status": status,
                "firstListed": c.get("first_listed"), "basis": c.get("first_listed_basis"),
                "firstSeen": c.get("first_seen_by_site"), "notListedAsOf": c.get("not_listed_as_of"),
                "lastChecked": last, "value": c.get("value"), "note": c.get("note"),
            })
    return {
        "matrixSince": since,
        "boards": [{"id": b["id"], "name": b["name"], "short": b["short"], "url": b["url"],
                    "feeds": b["feeds"], "lastChecked": b.get("last_checked")} for b in boards],
        "models": [{"id": r["id"], "label": short(r["model"]), "family": r["family"], "released": r["date"],
                    "restricted": r["access"] == "restricted"}
                   for r in models["releases"] if any(x["model"] == r["id"] for x in rows)],
        "rows": [{k: v for k, v in row.items() if v is not None or k == "lastChecked"} for row in rows],
    }


# ------------------------------------------------------------------- regions

def region_re(name: str) -> re.Pattern:
    return re.compile(
        r"^(?P<indent>[ \t]*)// >>> generated:" + re.escape(name) + r"(?=[ \n])[^\n]*\n"
        r"(?P<body>.*?)"
        r"^[ \t]*// <<< generated:" + re.escape(name) + r"[ \t]*\n",
        re.S | re.M)


def src_label(src: str) -> str:
    return src if src.startswith("capability/") else "data/" + src


def build_regions() -> tuple[dict, str]:
    """{page path: {region name: (source, const, value)}} and the releases CSV."""
    models = load("models.json")
    bench = load("benchmarks.json")
    checks = load("board-checks.json")
    by_id = validate_models(models)
    validate_benchmarks(bench, models)

    regions = {
        "model-data": ("models.json", "modelData", model_data(models)),
        "pricing": ("models.json", "pricing", pricing_rows(models)),
        "board-coverage": ("board-checks.json + models.json", "BOARD_COVERAGE",
                           board_coverage(checks, models, by_id)),
        "aeci-converted": ("benchmarks.json", "aeciConverted", aeci_converted_page(bench["charts"]["aeci"])),
    }
    for name, cid, key, const in CHART_REGIONS:
        try:
            value = bench["charts"][cid][key]
        except KeyError:
            raise DataError(f"benchmarks.json: charts.{cid}.{key} is missing") from None
        regions[name] = ("benchmarks.json", const, strip_meta(value))
    # The AECI forecast is drawn only on the capability page (the model guide's AECI chart shows
    # observed data only). Its AECI view also draws the post's own points (released at public dates,
    # internal at internal dates), so the region carries them too.
    cap_regions = {"aeci-forecast": (AECI_FORECAST_SRC, "aeciForecast", dict(aeci_forecast_page(), history=aeci_history_page()))}
    return {PAGE: regions, CAP_PAGE: cap_regions}, csv_text(models)


def render(page: str, regions: dict, page_name: str = PAGE.name) -> str:
    for name, (src, const, value) in regions.items():
        pat = region_re(name)
        found = pat.findall(page)
        if len(found) != 1:
            raise DataError(f"{page_name}: expected one generated:{name} region, found {len(found)}")

        def repl(m, name=name, src=src, const=const, value=value):
            ind = m.group("indent")
            return (f"{ind}// >>> generated:{name} from {src_label(src)} by scripts/build-site-data.py. Do not edit here.\n"
                    f"{ind}const {const} = {js(value, ind)};\n"
                    f"{ind}// <<< generated:{name}\n")
        page = pat.sub(repl, page)
    stray = set(re.findall(r"// >>> generated:([\w-]+)", page)) - set(regions)
    if stray:
        raise DataError(f"{page_name}: unknown generated region(s): {sorted(stray)}")
    return page


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if an output is stale")
    ap.add_argument("--list", action="store_true", help="list the generated regions and exit")
    args = ap.parse_args()

    try:
        pages, csv_new = build_regions()
        texts = {}
        for path, regions in pages.items():
            old = path.read_text(encoding="utf-8")
            texts[path] = (old, render(old, regions, path.name))
    except DataError as e:
        print(f"build-site-data: {e}", file=sys.stderr)
        return 2

    if args.list:
        for path, regions in pages.items():
            for name, (src, const, _) in regions.items():
                print(f"{path.name:24} {name:18} const {const:15} <- {src_label(src)}")
        print(f"{'(whole file)':24} {CSV.relative_to(ROOT)} <- data/models.json")
        return 0

    stale = []
    for path, (page_old, page_new) in texts.items():
        if page_new != page_old:
            regions = pages[path]
            old = {n: region_re(n).search(page_old).group(0) for n in regions}
            new = {n: region_re(n).search(page_new).group(0) for n in regions}
            stale.append(f"{path.name} ({', '.join(n for n in regions if old[n] != new[n])})")
    if not CSV.exists() or CSV.read_text(encoding="utf-8") != csv_new:
        stale.append(str(CSV.relative_to(ROOT)))

    if args.check:
        if stale:
            print("build-site-data: stale, generated from data/*.json but out of date:", file=sys.stderr)
            for s in stale:
                print(f"  {s}", file=sys.stderr)
            print("  run: python3 scripts/build-site-data.py", file=sys.stderr)
            return 1
        print("build-site-data: up to date")
        return 0

    for path, (page_old, page_new) in texts.items():
        if page_new != page_old:
            path.write_text(page_new, encoding="utf-8")
    if CSV in [ROOT / s for s in stale]:
        CSV.write_text(csv_new, encoding="utf-8")
    print("build-site-data: " + ("rewrote " + "; ".join(stale) if stale else "nothing to do"))
    return 0

if __name__ == "__main__":
    sys.exit(main())
