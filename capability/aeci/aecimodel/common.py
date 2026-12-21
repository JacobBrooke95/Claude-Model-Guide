"""Shared constants and helpers for the AECI forecast model (aeci-v*)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np

MODEL_VERSION = "aeci-v3.2"
AS_OF = "2026-12-21"          # date of the run (the day Opus 5.6 and Sonnet 5.6 shipped); the post's data are as of 2026-12-04
DATA_CUTOFF = "2026-12-21"    # nothing dated after this is used anywhere
SEED = 20261205

HERE = Path(__file__).resolve().parents[1]          # capability/aeci
REPO = HERE.parents[1]                              # repository root
DATA = HERE / "data"
RAW = DATA / "raw"
OUT = HERE / "output"
HIST = HERE / "history"

SCALE = ("Anthropic's post of 2026-12-04 (Jared Kaplan, 'Measuring model capabilities for pacing "
         "the frontier'), Figure 2: one AECI fit for 18 released Claude models and 3 internal models")

FAMILIES = ["opus", "sonnet", "fable", "haiku"]   # fable = Fable/Mythos (one underlying model)
HORIZONS_M = [3, 6, 12]


def to_date(s) -> dt.date:
    if isinstance(s, dt.date):
        return s
    return dt.date.fromisoformat(str(s)[:10])


def dec_to_date(x: float) -> dt.date:
    """The post's x coordinate convention: year + (day offset from Jan 1) / 365."""
    y = int(np.floor(x))
    return dt.date(y, 1, 1) + dt.timedelta(days=int(round((x - y) * 365)))


def yr(d) -> float:
    """Decimal year, using the post's convention (day offset / 365)."""
    d = to_date(d)
    return d.year + (d - dt.date(d.year, 1, 1)).days / 365.0


def add_months(d, m: int) -> dt.date:
    d = to_date(d)
    y, mo = divmod(d.month - 1 + m, 12)
    y += d.year
    mo += 1
    import calendar
    day = min(d.day, calendar.monthrange(y, mo)[1])
    return dt.date(y, mo, day)


def month_ends(start, end):
    """Last day of each month from start's month to end's month inclusive."""
    import calendar
    s, e = to_date(start), to_date(end)
    out = []
    y, m = s.year, s.month
    while (y, m) <= (e.year, e.month):
        out.append(dt.date(y, m, calendar.monthrange(y, m)[1]))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def load_json(p):
    return json.loads(Path(p).read_text())


def qsummary(x, probs=(0.025, 0.1, 0.25, 0.5, 0.75, 0.9, 0.975)) -> dict:
    q = np.quantile(np.asarray(x, float), probs)
    names = {0.025: "lo95", 0.1: "lo80", 0.25: "lo50", 0.5: "median", 0.75: "hi50", 0.9: "hi80", 0.975: "hi95"}
    return {names[p]: round(float(v), 2) for p, v in zip(probs, q)}


def rng(offset: int = 0) -> np.random.Generator:
    return np.random.default_rng(SEED + offset)
