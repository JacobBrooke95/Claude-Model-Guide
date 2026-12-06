#!/usr/bin/env python3
"""Grade open predictions whose release has shipped.

Reads every snapshot in capability/history/predictions_*.json (snapshots marked
"withdrawn" are kept for the record and never graded). Two kinds of prediction:

  next release           the first release of the family after the snapshot date in
                         data/models.json; the realised value is looked up in the data.
  Anthropic frontier     (cap-v2.3, quantity anthropic_frontier_eci) the larger of the record
                         frozen in the prediction and the first public ECI of every Claude
                         release dated after the issue date and on or before the target date.
                         Resolvable only after the target date, and only once every such release
                         Epoch can score has a value (restricted-access releases, such as the
                         Mythos twins of a scored Fable, are skipped). Internal models never count.

  first published value  The first time a value is seen for (quantity, model) it is written
                         to history/first_values.csv; grading always uses that stored
                         value, so later refits of ECI or AECI cannot move a grade.
  expiry                 A prediction with no resolvable value by its `expires` date is
                         recorded as expired (not dropped), so the scorecard is not
                         survivorship-selected.
  supersession           history/supersessions.json (append-only) names predictions that a
                         later model superseded. They are still graded under their original
                         rule; the scorecard row carries graded_as (the issuing version, with
                         the file's label: cap-v2.2's predictions were issued as cap-v2.1) and
                         superseded_by.

Appends one row per newly resolved or expired prediction to capability/scorecard.csv.
Safe to run daily.

    python3 capability/grade.py [--dry-run] [--today YYYY-MM-DD]
"""
from __future__ import annotations
import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))
from build_data import REPO_TO_EPOCH  # noqa: E402

FIELDS = ["id", "status", "graded_as", "superseded_by", "issued", "entity", "family", "quantity", "model", "release_date", "target_date",
          "median", "lo50", "hi50", "lo80", "hi80", "lo95", "hi95", "actual", "error", "in50", "in80", "in95", "value_first_seen", "graded_on", "source"]
FIRST = ROOT / "history" / "first_values.csv"
SUPERSESSIONS = ROOT / "history" / "supersessions.json"
GRACE_DAYS = 30            # frontier predictions resolve no earlier than this many days after their target date


def next_release(releases, family, issued):
    c = sorted((r for r in releases if r["family"] == family and r["date"] > issued), key=lambda r: r["date"])
    return c[0] if c else None


def lookup(quantity, family, rel):
    """Current value in the data -> (value, source) or (None, reason)."""
    name = REPO_TO_EPOCH.get(rel["model"], rel["model"])
    if quantity == "eci_public":
        with open(ROOT / "data/raw/eci_public.csv", newline="") as f:
            for r in csv.DictReader(f):
                if r["model"] == name:
                    return float(r["eci"]), "eci_public.csv"
        return None, "not in eci_public.csv yet"
    if quantity == "aeci_own_card":
        short = name.replace("Claude ", "")
        with open(ROOT / "data/raw/aeci_all.csv", newline="") as f:
            for r in csv.DictReader(f):
                if r["model"] == short and r["own_card"] == "1" and r["value_type"] == "printed":
                    return float(r["value"]), "aeci_all.csv (own card)"
        return None, "no own-card AECI row yet"
    charts = json.loads((REPO / "data/benchmarks.json").read_text())["charts"]
    if quantity in charts and "series" in charts[quantity]:
        norm = lambda x: "".join(ch for ch in str(x).lower().replace("claude", "") if ch.isalnum())
        want = norm(rel["model"])
        for p in charts[quantity]["series"].get(family, []):      # match on the model's name; the chart's date may differ by a day or two
            if p.get("score") is not None and (norm(p.get("model", "")) == want or norm(p.get("label", "")) == want):
                return float(p["score"]), f"data/benchmarks.json charts.{quantity}.series.{family}"
        return None, "no chart row yet"
    return None, "unknown quantity"


def load_first():
    out = {}
    if FIRST.exists():
        with open(FIRST, newline="") as f:
            for r in csv.DictReader(f):
                out[(r["quantity"], r["model"])] = (float(r["value"]), r["first_seen"], r["source"])
    return out


def load_supersessions():
    """-> (labels {file: graded_as}, superseded {prediction id: superseded_by}). Checks each record's file hash:
    a frozen file that has been edited is an error, never silently graded."""
    if not SUPERSESSIONS.exists():
        return {}, {}
    S = json.loads(SUPERSESSIONS.read_text())
    labels = {f: v["graded_as"] for f, v in S.get("labels", {}).items()}
    sup = {}
    for rec in S.get("records", []):
        path = ROOT / "history" / rec["file"]
        if rec.get("file_sha256") and hashlib.sha256(path.read_bytes()).hexdigest() != rec["file_sha256"]:
            raise SystemExit(f"grade.py: {rec['file']} no longer matches the hash in supersessions.json; frozen files are never edited")
        for pid in rec["prediction_ids"]:
            sup[pid] = rec["superseded_by"]
    return labels, sup


def value_for(quantity, family, rel, first, new_first, today):
    """First published value for (quantity, model), stored on first sight."""
    key = (quantity, rel["model"])
    if key in first:
        v, seen, src = first[key]
        return v, seen, src
    v, src = lookup(quantity, family, rel)
    if v is None:
        return None, None, src
    seen = today.isoformat()
    first[key] = (v, seen, src)
    new_first.append(dict(quantity=key[0], model=key[1], value=v, first_seen=seen, source=src))
    return v, seen, src


def frontier_value(p, issued, releases, first, new_first, today):
    """cap-v2.3's Anthropic-frontier predictions -> (value, seen, source, n_releases) or (None, reason)."""
    target = p["target_date"]
    if today <= dt.date.fromisoformat(target) + dt.timedelta(days=GRACE_DAYS):
        return None, f"not before {GRACE_DAYS} days after the target date {target} (releases must be registered first)"
    window = [r for r in releases if issued < r["date"] <= target and r["family"] != "legacy" and r.get("access") != "restricted"]
    vals, seen = [float(p["prior_record"]["eci"])], issued
    for r in window:
        v, s, src = value_for("eci_public", r["family"], r, first, new_first, today)
        if v is None:
            return None, f"{r['model']} has no public ECI yet"
        vals.append(v)
        seen = max(seen, s)
    return (max(vals), seen, "max of the frozen record (%s %.2f) and %d release(s): eci_public.csv"
            % (p["prior_record"].get("model"), p["prior_record"]["eci"], len(window)), len(window))


def main(argv):
    dry = "--dry-run" in argv
    today = dt.date.fromisoformat(argv[argv.index("--today") + 1]) if "--today" in argv else dt.date.today()
    releases = json.loads((REPO / "data/models.json").read_text())["releases"]
    labels, sup = load_supersessions()
    card = ROOT / "scorecard.csv"
    done = set()
    if card.exists():
        with open(card, newline="") as f:
            done = {r["id"] for r in csv.DictReader(f)}
    first = load_first()
    new_first, new, pending, withdrawn = [], [], 0, 0
    for snap in sorted((ROOT / "history").glob("predictions_*.json")):
        S = json.loads(snap.read_text())
        if S.get("withdrawn"):
            withdrawn += len(S["open_predictions"])
            continue
        graded_as = labels.get(snap.name, S.get("model_version", ""))
        for p in S["open_predictions"]:
            if p["id"] in done:
                continue
            base = dict(id=p["id"], graded_as=graded_as, superseded_by=sup.get(p["id"], ""), issued=S["as_of"],
                        entity=p.get("entity", p["family"]), family=p["family"], quantity=p["quantity"],
                        **{k: p[k] for k in ("median", "lo50", "hi50", "lo80", "hi80", "lo95", "hi95")}, graded_on=today.isoformat())
            val = src = seen = None
            if p["quantity"] == "anthropic_frontier_eci":
                res = frontier_value(p, S["as_of"], releases, first, new_first, today)
                row = dict(base, model="Anthropic released frontier", release_date="", target_date=p["target_date"])
                if res[0] is not None:
                    val, seen, src = res[0], res[1], res[2]
            else:
                rel = next_release(releases, p["family"], S["as_of"])
                row = dict(base, model=rel["model"] if rel else "", release_date=rel["date"] if rel else "", target_date="")
                if rel is not None:
                    val, seen, src = value_for(p["quantity"], p["family"], rel, first, new_first, today)
            if val is not None:
                inside = lambda lo, hi: int(p[lo] <= val <= p[hi])
                new.append(dict(row, status="resolved", actual=val, error=round(val - p["median"], 3), in50=inside("lo50", "hi50"),
                                in80=inside("lo80", "hi80"), in95=inside("lo95", "hi95"), value_first_seen=seen, source=src))
            elif p.get("expires") and today.isoformat() > p["expires"]:
                new.append(dict(row, status="expired", source="no value published by " + p["expires"]))
            else:
                pending += 1
                continue
            done.add(p["id"])
    if not dry:
        if new_first:
            ex = FIRST.exists()
            with open(FIRST, "a", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["quantity", "model", "value", "first_seen", "source"])
                if not ex:
                    w.writeheader()
                w.writerows(new_first)
        ex = card.exists() and card.read_text().strip() != ""
        if ex:
            with open(card, newline="") as f:
                head = next(csv.reader(f), [])
            if head != FIELDS:
                raise SystemExit("grade.py: scorecard.csv has a different header; refusing to append mismatched columns")
        with open(card, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if not ex:
                w.writeheader()
            w.writerows(new)
    print(f"graded {sum(r['status'] == 'resolved' for r in new)}, expired {sum(r['status'] == 'expired' for r in new)}"
          f"{' (dry run)' if dry else ''}; {pending} still open; {withdrawn} withdrawn predictions on file, not graded"
          f"; {sum(1 for r in new if r['superseded_by'])} of the rows are superseded predictions, graded under their own rules")
    for r in new:
        if r["status"] == "resolved":
            print(f"  {r['id']} [{r['graded_as']}{', superseded by ' + r['superseded_by'] if r['superseded_by'] else ''}]: "
                  f"predicted {r['median']} [{r['lo80']}, {r['hi80']}], actual {r['actual']} ({r['model']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
