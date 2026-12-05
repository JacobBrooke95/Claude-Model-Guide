# Adversarial review of aeci-v2 (round 2), 2026-12-05

Same caveat as round 1: a scripted audit by the worker that built the model
(`review-scripts/review_v2_checks.py`), not an independent reviewer. Round 1 had a blocker, so
a second round was run on v2.

## Round-1 findings

| Finding | v2 change | Check |
|---|---|---|
| B1 calibration factor worsens CRPS | k chosen to minimise CRPS (grid 1-4) when the pre-registered coverage trigger fires | 12-month k 2.35 (coverage-target k would be 3.75); CRPS raw 7.67, coverage k 7.42, CRPS k 7.17; k refitted on the first half (1.15) improves the second half 11.38 -> 11.12. End-2027 95% upper bound 276.5 (v1 315.7) |
| M1 negative gap | V capped at I(D - L) | gap 95% lower bound >= 0.0 everywhere |
| M2 no-thinking row in offsets | excluded from both offset pools (kept in the data) | Opus/Fable pool: eight 0s, 1.2, 3.6, 6.9 |
| M3 Sonnet freeze | freeze share applies to the first post-pause Sonnet too | next Sonnet median 185.8 (v1 186.9), below Opus 186.2 |
| M4 saturation untested | diagnostic `logistic_cap` (ceiling within 30 of the record), outside the ensemble and selection | primary CRPS 6.53 vs 5.02 free logistic, 4.55 ens: forced saturation loses clearly |
| M5 no released-only comparison | `fan.released_statistical` added | end-2027 median 208.0 (structural 215.7) |
| Minors | documented in METHODS section 9 | - |

## New checks on v2

- Reproducibility: `run.py --check --rerun` re-runs everything and matches the committed JSON
  to 1e-6 (OK).
- Monte Carlo noise of the central path: medians at mid/end-2027 with three other seeds 204.5-204.8
  and 220.0-220.4, against published 204.6 and 220.5.
- v1 predictions are marked superseded (never graded); v2 frozen and identical to the output.
- Released frontier: cadence variant pooled paired CRPS vs released-only ensemble +0.85
  [0.23, 1.58] (worse); dates-given variant +0.17 [-0.27, 0.57] (tie). Both stated in the
  headline notes and METHODS.
- Next release (lead 1 / 3 months): structural RMSE 2.91 / 3.20 against two-line 3.76 / 5.53;
  paired mean |error| difference -0.37 [-1.53, 0.68] at lead 1 (tie), -2.10 [-3.65, -0.61]
  at lead 3; 80% coverage 0.85 / 0.75.

## Remaining (accepted, documented as limitations)

- The 12-month factor still rests on one episode; it is in-sample by construction.
- The central path is effectively "hold the post-break slope" (~33/yr on this scale); nothing in
  the backtests can distinguish hold from the regime mixture.
- Released-frontier fan uses a model that lost to the released-only ensemble on the cadence
  variant at 6-12 months; it is kept because only it can use the internal models and the
  forecaster's dates (pre-registered), with the comparison fan published next to it.

No blockers. Verdict: publishable with the stated caveats, after an independent review.
