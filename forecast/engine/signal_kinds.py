"""New signal kinds (owner ruling 5, 2026-12-21): rows in data/signal_kinds.csv, read only
when one of the Config flags sk_gate (E21), sk_hold (E22) or sk_preview (E23) is on. All three
are off in the live model; EXPERIMENTS.md holds their pre-registrations.

Every row is used only once it is public at the origin (event_date before the cut, which is the
origin itself in backtests). The rows were collected after the fact (2026-12-21); see the
EXPERIMENTS.md entries for what that does to the holdout.

  GATE_CLEARED (E21)  a first-party post that the safeguards gating a family's new model are
                      ready. Scope new_model only (a restoration of access to a model that has
                      shipped is not used). Hazard x GATE_MULT on forecast days 0-GATE_WINDOW
                      days after the post, while the family has not released since the post.
  HOLD (E22)          a first-party statement that a family's release or access is held.
                      Hazard x HOLD_MULT from the statement until the first GATE_CLEARED row for
                      the family after it (any scope), or HOLD_DEFAULT days if none is public,
                      then linearly back to 1 over HOLD_FADE days. Spent once the family
                      releases after the statement. A row naming no family does nothing.
  COMPETITOR_PREVIEW (E23)  a competitor's restricted or preview release; exposure and gamma
                      as the competitor term (engine/modifiers.py, rule preview21).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from .data import DATA

GATE_MULT, GATE_WINDOW = 5.0, 21                    # E21: the signal layer's cap; H2's 7-21 day lead
HOLD_MULT, HOLD_DEFAULT, HOLD_FADE = 0.66, 30, 30   # E22: the opus-pause-2026-12 overlay's form
_CACHE: dict = {}


def load(path=None) -> pd.DataFrame:
    path = path or os.path.join(DATA, "signal_kinds.csv")
    if path not in _CACHE:
        df = pd.read_csv(path, parse_dates=["event_date"], keep_default_na=False)
        df["fams"] = [set(x for x in str(v).split(";") if x) for v in df.families]
        _CACHE[path] = df
    return _CACHE[path]


def _days(asof, H):
    return pd.date_range(asof, periods=H, freq="D")


def gate_mult(rows, family, last, asof, cut, H):
    r = rows[(rows.kind == "GATE_CLEARED") & (rows.scope == "new_model") & (rows.event_date < cut)
             & (rows.event_date > last) & rows.fams.apply(lambda s: family in s)]
    m = np.ones(H)
    if r.empty:
        return m, []
    days = _days(asof, H)
    on = np.zeros(H, dtype=bool)
    for e in r.event_date:
        k = np.asarray((days - e).days)
        on |= (k >= 0) & (k <= GATE_WINDOW)
    m[on] = GATE_MULT
    return m, list(r.row_id)


def hold_mult(rows, family, last, asof, cut, H):
    fam = rows.fams.apply(lambda s: family in s)
    holds = rows[(rows.kind == "HOLD") & (rows.event_date < cut) & (rows.event_date > last) & fam]
    m = np.ones(H)
    if holds.empty:
        return m, []
    gates = rows[(rows.kind == "GATE_CLEARED") & (rows.event_date < cut) & fam]
    k_all = np.asarray((_days(asof, H) - asof).days)
    used = []
    for h in holds.itertuples():
        g = gates[gates.event_date > h.event_date].event_date
        end = g.min() if len(g) else h.event_date + pd.Timedelta(days=HOLD_DEFAULT)
        t = (asof - end).days + k_all          # days since the hold's end, per forecast day
        hm = np.where(t < 0, HOLD_MULT, np.where(t < HOLD_FADE, HOLD_MULT + (1 - HOLD_MULT) * t / HOLD_FADE, 1.0))
        m = np.minimum(m, hm)
        used.append(dict(row=h.row_id, end=str(end.date()), end_from="gate" if len(g) else "default"))
    return m, used


def preview_events(rows) -> pd.DataFrame:
    r = rows[rows.kind == "COMPETITOR_PREVIEW"]
    return pd.DataFrame({"date": r.event_date.values, "is_preview": 1})
