# AECI forecast model: methods

## 0. Pre-registration (written and committed before any comparative backtest was run)

This section was committed before the backtest code existed. It is not edited afterwards;
anything changed later is listed in section 9 ("Changes after pre-registration") with the reason.

### 0.1 Scale and targets

Every number is on one scale: the AECI fit in Anthropic's post of 2026-12-04 (Jared Kaplan,
"Measuring model capabilities for pacing the frontier", Figure 2). Values from other fits
(system cards, Epoch's public ECI) enter only through a mapping that is tested and whose
error is carried into the forecast.

Targets:

1. **Internal frontier** I(t): the highest AECI among models in the post's figure whose
   internal date is on or before t (released models at their internal date, plus the three
   internal models). Before August 2026 the post shows no unreleased model, so historically
   I(t) is a lower bound on Anthropic's true internal frontier. Forecast monthly to
   2027-12-31; later dates only as labelled scenarios.
2. **Released frontier** R(t): the highest AECI among Claude models publicly released
   (general or restricted availability, so Mythos Preview counts) on or before t, by
   public release date.
3. **Next release per family** (Opus, Sonnet, Fable/Mythos, Haiku): AECI of the family's
   next public release, integrated over the release forecaster's date distribution
   (`forecast/output/forecast.json`, `with_signals`); Opus also with the judgement overlay.
4. **Gap** I(t) - R(t).

### 0.2 Candidate model families (fitted to I(t), and separately to R(t))

| id | Model |
|---|---|
| `naive` | last value of the frontier (baseline) |
| `twoline` | last frontier value + trailing-12-month record slope x time since the last record (the old review's rule; baseline) |
| `lin12` | OLS line through the records of the trailing 12 months (at least 3 records) |
| `pw` | continuous piecewise-linear (one changepoint, profile over a monthly grid) vs a single line, BIC-weighted; predicts with the last segment |
| `llt` | continuous-time local linear trend (Kalman filter), noise variances by maximum likelihood |
| `gp` | Gaussian process: linear mean (bias + linear kernel) + squared-exponential + white noise, hyperparameters by marginal likelihood |
| `logistic` | four-parameter logistic (saturating); expected to lose, reported anyway |
| `record` | running-maximum process: records arrive as a Poisson process, increments resampled from past increments (trailing 18 months) |
| `loss` | pretraining loss as a leading indicator: AECI = a + b ln(loss) + c t on records, with a log-linear loss-frontier trend |
| `regime` | `pw` with an explicit prior over the post-break slope's future: hold / revert to pre-break / compound |
| `ens` | equal-weight mixture of lin12, pw, llt, gp, logistic, record, loss (all non-baseline candidates except `regime`) |
| `stack` | the same members, weights by log-score stacking on folds already resolved at the origin |

All predictive samples are floored at the current frontier value and made monotone over
the forecast horizon (a running maximum cannot fall).

### 0.3 Backtests

- Rolling origins on the 1st of each month from 2024-11-01; horizons 3, 6, 12 months; the
  target date must be on or before 2026-12-04. Information at an origin: models dated
  strictly before it (internal dates for I, public dates for R). Every fold is reported.
- Metrics per candidate and horizon: n folds, distinct target values, RMSE, MAE, bias
  (actual - median), CRPS, 50/80/95% central-interval coverage.
- Paired differences: CRPS(candidate) - CRPS(reference) per fold, moving-block bootstrap
  over origins (block length = horizon in months, at least 3), 2,000 replicates, 90% interval.
- The OpenAI series in the same figure (public dates and settings) is a secondary test bed:
  the same candidates, the same folds rule; reported, not used for selection.
- Next-release backtest: every released Claude model in the post with a family predecessor
  in the post, at leads of 0, 1 and 3 months before its public date (release date given),
  with information = models internally dated before min(origin, the target's own internal
  date). Baselines: previous in family; previous in family + trailing-12-month released
  record slope x elapsed time; current released frontier.
- Scale-drift (vintage) test: every system-card fit with at least three models, compared
  with later fits on the models they share: stretch factor, within-fit increments, and
  one-step-ahead errors within each fit.

### 0.4 Selection rules

- **Primary metric**: mean CRPS, averaged over the three horizons with equal weight per
  horizon (each horizon's mean over its folds), on the internal-frontier series. The
  released frontier is selected the same way on its own series.
- **Default**: `ens` (equal weights). A single candidate replaces it only if (a) its primary
  metric is at least 10% lower than `ens`'s, and (b) the 90% block-bootstrap interval of the
  paired CRPS difference, pooled over the three horizons, lies entirely below zero.
  Ties and near-ties keep `ens`. If several candidates qualify, the one with the lowest
  primary metric wins.
- `stack` replaces `ens` only under the same two conditions.
- If `twoline` or `naive` beats the selected model under the same two conditions, the
  baseline is published as the central forecast and this is stated.
- Released frontier, live: the structural coupling (internal frontier path, release dates,
  internal-to-public lag, family offset) is published, because only it can use the internal
  models; it is backtested with release dates given and with a cadence model, and if the
  best released-only candidate beats it by the margin rule on the cadence variant, that is
  reported in the headline.
- **Calibration**: per horizon, a single widening factor k (scaling deviations from the
  median) is fitted so that pooled 80% coverage is 0.80; it is applied only if the selected
  model's 80% coverage is below 0.70 or above 0.92. Overfit check: k fitted on the first
  half of origins, scored on the second half. Factors are never below 1 when applied for
  under-coverage.
- **Acceleration prior** (`regime` and the scenario layer): hold 0.40, revert 0.35, compound
  0.25 (section 6 gives the grounds); a sensitivity table reports the end-2027 frontier under
  each regime alone and under alternative weights. `regime` competes under the same rule.
- Horizons beyond 12 months from the last observation are labelled "beyond tested horizons";
  2028 onwards only as scenario paths.

### 0.5 Grading (frozen predictions)

Frozen in `history/predictions_<as_of>_<version>.json`; `grade.py` scores them. A value
resolves on the first published AECI for the quantity: on the post's scale if Anthropic
publishes one on it, otherwise on a later fit mapped onto the post's scale by an affine map
fitted on the models both fits share (at least four, frontier models first), with the map's
residual sd added to the predictive spread. Each prediction has an expiry; unresolved
predictions at expiry are recorded as expired, not dropped.

<!-- END PRE-REGISTRATION -->
