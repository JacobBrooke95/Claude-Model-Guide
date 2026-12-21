"""Acceleration scenarios: the explicit regime prior, its sensitivity table, the pretraining
delay sensitivity, and the labelled long-range scenario paths."""
from __future__ import annotations

import numpy as np

from .candidates import REGIME_WEIGHTS, LossLeading, Regime
from .common import yr

WEIGHT_SETS = {
    "pre-registered (hold 0.40, revert 0.35, compound 0.25)": REGIME_WEIGHTS,
    "hold only": {"hold": 1.0, "revert": 0.0, "compound": 0.0},
    "revert only": {"hold": 0.0, "revert": 1.0, "compound": 0.0},
    "compound only": {"hold": 0.0, "revert": 0.0, "compound": 1.0},
    "equal thirds": {"hold": 1 / 3, "revert": 1 / 3, "compound": 1 / 3},
    "sceptical (hold 0.25, revert 0.60, compound 0.15)": {"hold": 0.25, "revert": 0.60, "compound": 0.15},
    "research-note worker (hold 0.35, revert 0.15, compound 0.50)": {"hold": 0.35, "revert": 0.15, "compound": 0.50},
}

GROUNDS = [
    "Hold: the post's own record series breaks around Oct 2025 (pre-break ~14.5/yr, post-break ~31-33/yr on this scale); "
    "the Fable 5.2 card's jump-versus-slope test flipped from 99/100 (Opus 5.5 card) to 0/100 refits once the internal "
    "model was added; METR's assessment puts the slope ratio at 1.9x [1.5-2.8]; the trailing-6-month slope (~39/yr) is "
    "not below the post-break slope.",
    "Revert: the public all-lab ECI frontier shows no Oct 2025 break and Anthropic's public-ECI series bends to ~22/yr; the "
    "AECI ratio falls to 1.1x under a cloglog link and to 1.4x across all labs; benchmarks in the index are saturating (the "
    "post says so); refits stretch the top of the scale (vintage test), so part of the measured post-break slope is scale "
    "drift; scenario-style forecasts have run hot (AI 2027 at ~60-75% of its pace).",
    "Compound: the S-1/A says the RSP AI R&D threshold is met 'based on what we expect from future models'; research note 3's "
    "takeoff sources put 30-50% on compounding; but those sources lean bullish (the orchestrator's note), so compound gets "
    "the smallest weight.",
    "The 11-30 essay (release pause; next pretraining run delayed from November to January) is evidence about release "
    "timing and pretraining, not a capability brake. Since Opus 5.6 and Sonnet 5.6 shipped (2026-12-21) the release "
    "forecast has no pause overlay and no freeze share applies; the essay enters only the pretraining-delay sensitivity "
    "below, not the regime weights.",
]


def regime_table(obs, targets, labels, n, rng):
    rows = []
    for name, w in WEIGHT_SETS.items():
        s = Regime(w).sample(obs, targets, n, rng)
        q = np.quantile(s, [0.1, 0.5, 0.9], axis=0)
        rows.append(dict(weights=name, **{f"{lab}_median": round(float(q[1, j]), 1) for j, lab in enumerate(labels)},
                         **{f"{lab}_lo80": round(float(q[0, j]), 1) for j, lab in enumerate(labels)},
                         **{f"{lab}_hi80": round(float(q[2, j]), 1) for j, lab in enumerate(labels)}))
    return rows


def regime_paths(obs, grid, n, rng):
    """Median and 80% band per regime on `grid` (used for the scenario paths)."""
    out = {}
    for reg in ("hold", "revert", "compound"):
        w = {k: float(k == reg) for k in ("hold", "revert", "compound")}
        s = Regime(w).sample(obs, grid, n, rng)
        q = np.quantile(s, [0.1, 0.5, 0.9], axis=0)
        out[reg] = dict(median=q[1], lo80=q[0], hi80=q[2])
    return out


def pretraining_delay(obs, targets, labels, n, rng, freeze_until="2027-04-01"):
    """Loss-leading model with and without the loss frontier frozen until `freeze_until`."""
    base = LossLeading().sample(obs, targets, n, rng)
    m = LossLeading()
    m.loss_freeze_until = yr(freeze_until)
    frz = m.sample(obs, targets, n, rng)
    rows = []
    for nm, s in (("loss model, loss trend continues", base),
                  (f"loss model, no new base model until {freeze_until}", frz)):
        q = np.quantile(s, [0.1, 0.5, 0.9], axis=0)
        rows.append(dict(variant=nm, **{f"{lab}_median": round(float(q[1, j]), 1) for j, lab in enumerate(labels)},
                         **{f"{lab}_lo80": round(float(q[0, j]), 1) for j, lab in enumerate(labels)},
                         **{f"{lab}_hi80": round(float(q[2, j]), 1) for j, lab in enumerate(labels)}))
    return rows
