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

## 1. Data and provenance

| Table | What | From |
|---|---|---|
| `data/raw/post_2026-12-04_figures.csv` | the five figure tables embedded in the post's page (Figure 1 loss over time, Anthropic and OpenAI; Figure 2 AECI over time; Figure 3 AECI vs loss, Anthropic and OpenAI), as published | parsed by `aecimodel/fetch_post.py` from the page fetched 2026-12-05 (sha256 of the page: c1bd304e...) |
| `data/models.csv` | 18 released Claude models and 3 internal models: internal date (the post's x coordinate, `year + day/365`), public date (`forecast/data/anthropic_releases.csv`), AECI, pretraining loss, internal-to-public lag | derived |
| `data/openai.csv` | OpenAI's 13 models in Figure 2 (public settings) with loss from Figure 3 | derived; diagnostics and the secondary test bed only |
| `data/card_fits.csv` | every AECI value printed in a system card, labelled by fit (`capability/data/raw/aeci_all.csv`, printed, figure-read and anchor rows), plus the post as fit `post` | derived; never pooled across fits |
| `data/public_eci.csv` | Epoch's public ECI (2026-11 fit) for 26 Claude models | `capability/data/index_values.csv` |

The parsed values are checked against the site's copy in `data/benchmarks.json` (`charts.aeci.released_dec4_post`, `internal_models`); every value agrees (test `test_post_values_match_site_copy`). Nothing dated after 2026-12-04 is used. Claude 2 is dated at public release in the post; every other Claude model at internal release. The post's Fable 5.1 point is "from an earlier internal version of that model".

## 2. Definitions

- I(t) is a running maximum over models in the post's figure by internal date. Before August 2026 the figure shows no unreleased model, so historical I(t) is a lower bound (the Mythos Preview card says an early version was in internal use on 2026-02-24; the post dates it 2026-04-01).
- R(t) counts restricted releases (Mythos Preview, the Mythos twins). The post scores Fable, not Mythos.
- Families: `fable` is the Fable/Mythos line (Mythos Preview included). Claude 2 is `legacy`.
- Internal date of a model without a post value: public date minus 7 days (the median observed lag).

## 3. Candidates: implementation notes

All candidates fit the records (the running-maximum points) except `loss` (records with loss) and `naive`. Shared residual sd floor 0.5 AECI. Paths: one parameter draw and one residual draw per row, then floor and cumulative maximum.

- `twoline`: slope = OLS on trailing-12-month records (at least two), slope uncertainty from its standard error; elapsed time counted from the last record.
- `pw`: hinge grid monthly between the third record and the third from last; BIC weights with a 50/50 prior on line vs hinge, flat over breakpoints; with fewer than six records only the line.
- `llt`: initial level = first record, initial slope = first difference, diffuse slope variance; three Nelder-Mead starts.
- `gp`: kernel = bias + linear + squared exponential, white noise; length scale bounded to 0.25-5 years; the noise term is shared across a path (a level offset).
- `logistic`: least squares with bounds (ceiling 0.5-600 above the record), 60 residual-bootstrap refits.
- `record`: Poisson rate from the records of the trailing 18 months (Jeffreys gamma posterior), increments resampled from those records.
- `loss`: AECI = a + b ln(loss) + c t on records; loss frontier = running minimum over all models; ln(loss) linear in time on the trailing two years of loss records; loss cannot rise.
- `regime`: `pw`'s draws; per path one regime: hold (post-break slope), revert (excess over the pre-break slope halves every 6 months; pre-break slope capped at the post-break one), compound (slope doubles every 12 months).
- `ens`: equal multinomial share of each member's samples. `stack`: weights maximise the summed log of the mixture density (KDE of each member's samples) over folds whose target date precedes the origin, at least four, otherwise equal.

## 4. Backtests: what they can and cannot tell

- 23 / 20 / 14 folds at 3 / 6 / 12 months, but only 12 / 11 / 9 distinct target values: consecutive monthly origins share targets, so the effective sample is a handful of episodes. The block bootstrap widens the paired intervals for this; it cannot create independent episodes.
- Every 12-month fold targets the 2025-26 acceleration from pre-acceleration data. No trend model saw it coming; all under-predict by 8-12 points at 12 months. These folds measure "how badly does extrapolation miss a regime change", not steady-state skill.
- Hindsight scale: every value is from a fit made in December 2026 with knowledge of all models. Real-time card fits compressed the recent top (section 7), so the post-scale series is steeper at the end than any vintage available at the time. Backtests on it are optimistic about how well a real-time forecaster could have done and pessimistic about the size of the acceleration it would have had to forecast.
- The candidates' details (windows, floors, the regime half-life) were set after looking at the series but before any comparative score was computed.

## 5. The structural coupling (released frontier, next releases)

A release at public date D in family F has V = I(D - L) - O_F + e (`aecimodel/structural.py`):

- I: the selected internal model's paths (with the calibration factor), the known step function before the as-of date.
- L: resampled from the 17 observed internal-to-public lags (3 to 48 days).
- O_F >= 0: resampled offsets below I at the release's internal date, each with its mapping sd. Opus and Fable share one pool (released Opus/Fable/Mythos from 2025); Sonnet and Haiku have their own (published, card-mapped or ECI-mapped values; section 7).
- e ~ N(0, 1).
- Freeze: for the first post-pause Opus and Fable releases, half of the paths (P_FREEZE = 0.5, a judgement) evaluate I no later than 2026-11-30, the pause the 11-30 essay describes: the release is a checkpoint frozen at the pause.
- Dates: the next release from the release forecaster's daily cdf (`with_signals`), Opus also with the judgement overlay `opus-pause-2026-12`; later releases from the forecaster's cadence (lognormal gaps, family median gap, sigma 0.418).
- R(t) = max(179.4, values of releases dated on or before t).

## 6. Acceleration prior and the 11-30 essay

Weights hold 0.40 / revert 0.35 / compound 0.25, fixed in the pre-registration. Grounds are listed in `output/aeci_forecast.json` (`scenarios.grounds`). In short: the post's own series and the Fable 5.2 card's refits support a persistent break; the all-lab public frontier, link-function sensitivity, saturation and scale stretch argue for partial reversion; compounding rests on Anthropic's S-1/A statement and on takeoff models that research note 3 flagged as bullish, so it has the smallest weight. The research-note worker's own weights are one row of the sensitivity table, not the prior.

The 11-30 essay is used three ways, none of them a capability brake: the Opus release dates (overlay variant), the freeze share for the first post-pause frontier releases, and a pretraining-delay sensitivity (the loss-leading model with no new base model until 2027-04-01).

## 7. Scale drift and mappings

- Each refit has stretched the recent top relative to the earlier card's fit: range ratios 1.2-1.9 on shared models. The post and the November 6 card fit are nearly the same scale (slope 1.06, residual sd 0.7 over 14 shared models).
- Card-stated slopes under-predicted the increment to the next frontier model as measured on later fits; within-fit one-step errors are similar on the post and the November 6 fit (2.9 vs 2.7 RMSE), and on the two targets shared with the September 18 fit nothing can be distinguished. So the post's fit is not shown to be more reliable model by model; its advantages are one scale for 21 models including the internal ones, and a top no less stretched than any card's.
- Sonnet 5.5 and Haiku 5.5 enter through 'anchor + stretch' (Opus 5.5 in both cards; stretch from the September 18 and November 6 fits respectively), leave-one-out tested. Older Sonnet/Haiku models enter through a public-ECI regression (released models from 2025, leave-one-out RMSE 2.3); that regression puts Sonnet 5.5 and Haiku 5.5 3-5 points below their card-mapped values, so the RMS disagreement is added to every ECI-mapped sd.

## 8. Grading

`grade.py` reads `data/resolutions.csv` (one row per resolved prediction: the fit, the model, the value) and `data/new_fits.csv` (the new fit's values for models also in the post), maps a later fit onto the post's scale by an affine map over the most recent shared models (four to six), scores CRPS (predictive spread convolved with the map's residual sd), PIT and interval hits, and appends to `scorecard.csv`. A prediction past its expiry with no resolution is recorded as expired. Each prediction is graded once. Frozen predictions: `history/predictions_<as_of>_<version>.json`.

## 9. Changes after pre-registration

1. Next-release backtest leads: lead 0 was pre-registered but is not run. With insider information the target already exists internally on its release day, and the first implementation (information cut at the target's own internal date) leaked the true lag; at lead 0 the 80% coverage was 0.46 for that reason. Leads 1 and 3 months are run with information = models internally dated before the origin, never the target.
2. The released-frontier cadence variant first used a single Poisson process over all releases; it was replaced, before the comparison was read, by per-family lognormal renewal (the release forecaster's own cadence backbone) because the live forecast uses per-family dates.
3. The pre-registration did not say how k is set between tested horizons: linear interpolation in the horizon, 1 at zero, held beyond 12 months.

## 10. Review outcomes

See section 10 entries added after the review round (research/).

## 11. Limitations

- About 21 points on one hindsight scale; 9-12 distinct targets per horizon. The data cannot distinguish the trend candidates from each other or from the two-line rule (paired intervals cover zero).
- The 12-month behaviour is learnt from one regime change.
- Internal models are disclosed for August-November 2026 only; the internal frontier before that is a lower bound.
- Sonnet and Haiku rest on mapped values; Haiku's next release is beyond any tested lead.
- AECI above about 200 is an extrapolation of the index itself (the post: many key benchmarks are saturating).

## Results (generated by run.py)

<!-- BEGIN GENERATED -->
Model version `aeci-v1`, as of 2026-12-05 (data cut-off 2026-12-04). Input hash `0b66ff5fae84f9b1`.

#### Backtest: Internal frontier I(t), internal dates

| Model | h (months) | n | Distinct targets | RMSE | MAE | Bias (actual - median) | CRPS | Cov 50% | Cov 80% | Cov 95% | Mean 80% width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| naive | 3 | 23 | 12 | 7.09 | 5.89 | 5.75 | 5.37 | 0.00 | 0.04 | 0.09 | 1.86 |
| naive | 6 | 20 | 11 | 12.22 | 11.29 | 11.29 | 10.36 | 0.00 | 0.05 | 0.05 | 3.15 |
| naive | 12 | 14 | 9 | 24.30 | 23.52 | 23.52 | 21.83 | 0.00 | 0.00 | 0.00 | 5.63 |
| twoline | 3 | 23 | 12 | 4.04 | 3.21 | -0.19 | 2.43 | 0.26 | 0.65 | 0.83 | 6.72 |
| twoline | 6 | 20 | 11 | 5.48 | 3.78 | 1.97 | 3.37 | 0.55 | 0.65 | 0.75 | 9.44 |
| twoline | 12 | 14 | 9 | 10.60 | 8.46 | 8.46 | 6.99 | 0.29 | 0.71 | 0.71 | 15.97 |
| lin12 | 3 | 23 | 12 | 4.10 | 3.14 | 0.05 | 2.44 | 0.52 | 0.74 | 0.91 | 10.86 |
| lin12 | 6 | 20 | 11 | 5.75 | 4.13 | 2.39 | 3.56 | 0.60 | 0.65 | 0.85 | 14.73 |
| lin12 | 12 | 14 | 9 | 10.64 | 8.46 | 8.39 | 6.75 | 0.29 | 0.71 | 0.86 | 21.77 |
| pw | 3 | 23 | 12 | 4.69 | 3.37 | -0.24 | 2.63 | 0.43 | 0.56 | 0.78 | 6.12 |
| pw | 6 | 20 | 11 | 6.20 | 4.56 | 1.81 | 3.64 | 0.35 | 0.60 | 0.75 | 7.14 |
| pw | 12 | 14 | 9 | 11.56 | 10.02 | 10.02 | 8.39 | 0.07 | 0.29 | 0.43 | 7.65 |
| llt | 3 | 23 | 12 | 5.34 | 3.89 | 0.20 | 3.09 | 0.30 | 0.43 | 0.65 | 5.65 |
| llt | 6 | 20 | 11 | 6.89 | 5.10 | 1.69 | 4.11 | 0.35 | 0.50 | 0.70 | 6.97 |
| llt | 12 | 14 | 9 | 11.17 | 9.54 | 9.54 | 8.24 | 0.07 | 0.21 | 0.29 | 6.83 |
| gp | 3 | 23 | 12 | 5.24 | 4.07 | 1.69 | 3.18 | 0.26 | 0.43 | 0.61 | 5.21 |
| gp | 6 | 20 | 11 | 6.32 | 4.60 | 4.01 | 3.89 | 0.45 | 0.55 | 0.65 | 6.17 |
| gp | 12 | 14 | 9 | 11.87 | 10.35 | 10.35 | 9.09 | 0.07 | 0.14 | 0.29 | 6.14 |
| logistic | 3 | 23 | 12 | 4.00 | 3.02 | 0.72 | 2.38 | 0.56 | 0.65 | 0.83 | 8.40 |
| logistic | 6 | 20 | 11 | 6.45 | 4.63 | 3.12 | 3.97 | 0.50 | 0.65 | 0.70 | 12.10 |
| logistic | 12 | 14 | 9 | 13.88 | 10.94 | 10.89 | 8.54 | 0.36 | 0.57 | 0.71 | 21.59 |
| record | 3 | 23 | 12 | 5.57 | 4.50 | 3.86 | 2.95 | 0.52 | 0.91 | 0.96 | 12.82 |
| record | 6 | 20 | 11 | 6.73 | 5.45 | 5.03 | 3.91 | 0.55 | 0.85 | 1.00 | 20.64 |
| record | 12 | 14 | 9 | 12.81 | 11.64 | 11.64 | 7.19 | 0.43 | 0.93 | 1.00 | 32.07 |
| loss | 3 | 23 | 12 | 5.15 | 3.83 | 2.61 | 2.92 | 0.43 | 0.70 | 0.87 | 9.02 |
| loss | 6 | 20 | 11 | 7.60 | 5.77 | 5.14 | 4.87 | 0.45 | 0.55 | 0.65 | 11.75 |
| loss | 12 | 14 | 9 | 11.94 | 10.16 | 10.10 | 8.42 | 0.21 | 0.36 | 0.64 | 18.60 |
| regime | 3 | 23 | 12 | 4.63 | 3.33 | -0.32 | 2.60 | 0.43 | 0.56 | 0.87 | 6.37 |
| regime | 6 | 20 | 11 | 5.91 | 4.39 | 1.56 | 3.42 | 0.45 | 0.65 | 0.80 | 8.28 |
| regime | 12 | 14 | 9 | 10.87 | 9.16 | 9.16 | 6.46 | 0.29 | 0.57 | 0.79 | 12.82 |
| ens | 3 | 23 | 12 | 4.26 | 3.27 | 0.93 | 2.44 | 0.52 | 0.78 | 0.96 | 9.81 |
| ens | 6 | 20 | 11 | 5.81 | 4.06 | 3.24 | 3.51 | 0.55 | 0.75 | 0.85 | 12.87 |
| ens | 12 | 14 | 9 | 11.63 | 9.97 | 9.97 | 7.68 | 0.21 | 0.43 | 0.79 | 16.44 |
| stack | 3 | 23 | 12 | 4.72 | 3.43 | -0.06 | 2.65 | 0.39 | 0.65 | 0.83 | 8.85 |
| stack | 6 | 20 | 11 | 6.21 | 4.63 | 1.85 | 3.68 | 0.45 | 0.70 | 0.80 | 10.59 |
| stack | 12 | 14 | 9 | 11.48 | 9.84 | 9.84 | 8.01 | 0.21 | 0.50 | 0.50 | 13.11 |

Primary metric (mean CRPS, equal weight per horizon): regime 4.16, lin12 4.25, twoline 4.26, ens 4.54, record 4.68, stack 4.78, pw 4.89, logistic 4.96, llt 5.14, gp 5.38, loss 5.40, naive 12.52.

#### Backtest: Released frontier R(t), public dates (structural rows use insider information)

| Model | h (months) | n | Distinct targets | RMSE | MAE | Bias (actual - median) | CRPS | Cov 50% | Cov 80% | Cov 95% | Mean 80% width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| naive | 3 | 23 | 12 | 6.40 | 5.38 | 5.25 | 4.86 | 0.00 | 0.00 | 0.04 | 1.84 |
| naive | 6 | 20 | 11 | 11.49 | 10.46 | 10.46 | 9.53 | 0.00 | 0.05 | 0.05 | 3.12 |
| naive | 12 | 14 | 9 | 21.68 | 21.04 | 21.04 | 19.36 | 0.00 | 0.00 | 0.00 | 5.58 |
| twoline | 3 | 23 | 12 | 3.90 | 3.10 | -0.83 | 2.22 | 0.26 | 0.65 | 0.91 | 7.00 |
| twoline | 6 | 20 | 11 | 6.19 | 4.77 | 1.08 | 3.93 | 0.35 | 0.60 | 0.75 | 9.90 |
| twoline | 12 | 14 | 9 | 7.94 | 6.28 | 6.28 | 5.25 | 0.36 | 0.71 | 0.79 | 17.18 |
| lin12 | 3 | 23 | 12 | 4.04 | 3.26 | -0.72 | 2.37 | 0.43 | 0.78 | 0.96 | 11.39 |
| lin12 | 6 | 20 | 11 | 6.19 | 4.59 | 1.49 | 3.83 | 0.50 | 0.70 | 0.85 | 14.97 |
| lin12 | 12 | 14 | 9 | 7.87 | 6.14 | 6.14 | 5.03 | 0.43 | 0.71 | 0.93 | 22.67 |
| pw | 3 | 23 | 12 | 4.55 | 3.45 | -0.62 | 2.52 | 0.26 | 0.61 | 0.87 | 6.69 |
| pw | 6 | 20 | 11 | 6.99 | 5.11 | 1.57 | 4.02 | 0.35 | 0.60 | 0.70 | 7.66 |
| pw | 12 | 14 | 9 | 9.07 | 7.89 | 7.89 | 6.11 | 0.07 | 0.36 | 0.64 | 8.53 |
| llt | 3 | 23 | 12 | 4.13 | 2.97 | -0.00 | 2.29 | 0.39 | 0.61 | 0.78 | 5.96 |
| llt | 6 | 20 | 11 | 6.60 | 4.92 | 1.66 | 3.92 | 0.30 | 0.45 | 0.70 | 6.82 |
| llt | 12 | 14 | 9 | 8.82 | 7.59 | 7.59 | 6.23 | 0.14 | 0.36 | 0.43 | 7.26 |
| gp | 3 | 23 | 12 | 3.90 | 2.90 | 1.38 | 2.21 | 0.30 | 0.61 | 0.78 | 5.52 |
| gp | 6 | 20 | 11 | 5.67 | 4.05 | 3.44 | 3.43 | 0.40 | 0.55 | 0.70 | 6.17 |
| gp | 12 | 14 | 9 | 9.57 | 8.37 | 8.37 | 7.05 | 0.00 | 0.21 | 0.36 | 6.48 |
| logistic | 3 | 23 | 12 | 3.63 | 2.70 | -0.01 | 2.11 | 0.56 | 0.78 | 0.83 | 8.81 |
| logistic | 6 | 20 | 11 | 6.13 | 4.65 | 2.31 | 3.88 | 0.60 | 0.60 | 0.70 | 12.50 |
| logistic | 12 | 14 | 9 | 10.75 | 8.11 | 7.88 | 6.69 | 0.43 | 0.79 | 0.79 | 22.97 |
| record | 3 | 23 | 12 | 5.00 | 3.74 | 3.33 | 2.64 | 0.70 | 0.91 | 0.96 | 12.69 |
| record | 6 | 20 | 11 | 6.35 | 4.81 | 4.27 | 3.77 | 0.55 | 0.85 | 1.00 | 20.31 |
| record | 12 | 14 | 9 | 9.64 | 8.81 | 8.81 | 5.44 | 0.43 | 1.00 | 1.00 | 32.60 |
| loss | 3 | 23 | 12 | 4.21 | 3.05 | 2.03 | 2.37 | 0.56 | 0.83 | 0.87 | 9.37 |
| loss | 6 | 20 | 11 | 6.43 | 4.70 | 4.24 | 4.05 | 0.50 | 0.60 | 0.70 | 11.96 |
| loss | 12 | 14 | 9 | 9.70 | 8.26 | 8.26 | 6.70 | 0.36 | 0.50 | 0.64 | 19.68 |
| regime | 3 | 23 | 12 | 4.44 | 3.39 | -0.69 | 2.47 | 0.30 | 0.61 | 0.91 | 6.84 |
| regime | 6 | 20 | 11 | 6.61 | 4.86 | 1.31 | 3.77 | 0.40 | 0.60 | 0.70 | 8.58 |
| regime | 12 | 14 | 9 | 8.35 | 6.99 | 6.99 | 4.68 | 0.43 | 0.71 | 0.79 | 13.04 |
| ens | 3 | 23 | 12 | 3.57 | 2.49 | 0.49 | 2.06 | 0.56 | 0.87 | 0.96 | 9.91 |
| ens | 6 | 20 | 11 | 5.79 | 4.30 | 2.69 | 3.49 | 0.55 | 0.70 | 0.85 | 12.68 |
| ens | 12 | 14 | 9 | 9.24 | 7.95 | 7.95 | 5.82 | 0.29 | 0.50 | 1.00 | 16.83 |
| stack | 3 | 23 | 12 | 4.30 | 3.28 | -0.39 | 2.42 | 0.39 | 0.74 | 0.83 | 8.53 |
| stack | 6 | 20 | 11 | 6.63 | 4.97 | 1.81 | 3.96 | 0.35 | 0.65 | 0.70 | 10.58 |
| stack | 12 | 14 | 9 | 8.99 | 7.73 | 7.73 | 6.04 | 0.29 | 0.50 | 0.71 | 13.97 |
| structural_dates_given | 3 | 23 | 12 | 3.18 | 2.39 | 1.56 | 1.79 | 0.52 | 0.83 | 0.96 | 7.65 |
| structural_dates_given | 6 | 20 | 11 | 5.40 | 3.91 | 3.24 | 3.22 | 0.40 | 0.70 | 0.90 | 11.44 |
| structural_dates_given | 12 | 14 | 9 | 9.88 | 8.66 | 8.66 | 6.42 | 0.07 | 0.50 | 0.86 | 15.07 |
| structural_cadence | 3 | 23 | 12 | 3.66 | 2.87 | 2.32 | 2.05 | 0.52 | 0.83 | 0.91 | 7.64 |
| structural_cadence | 6 | 20 | 11 | 6.21 | 4.56 | 4.05 | 3.70 | 0.50 | 0.65 | 0.85 | 12.01 |
| structural_cadence | 12 | 14 | 9 | 11.16 | 9.80 | 9.80 | 7.42 | 0.14 | 0.43 | 0.86 | 15.17 |

Primary metric (mean CRPS, equal weight per horizon): regime 3.64, lin12 3.74, ens 3.79, twoline 3.80, structural_dates_given 3.81, record 3.95, stack 4.14, llt 4.15, pw 4.22, gp 4.23, logistic 4.23, loss 4.37, structural_cadence 4.39, naive 11.25.

#### Backtest: OpenAI series in the same figure (secondary test bed, not used for selection)

| Model | h (months) | n | Distinct targets | RMSE | MAE | Bias (actual - median) | CRPS | Cov 50% | Cov 80% | Cov 95% | Mean 80% width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| naive | 3 | 23 | 9 | 5.10 | 4.30 | 4.11 | 3.82 | 0.00 | 0.00 | 0.17 | 1.74 |
| naive | 6 | 20 | 8 | 8.34 | 7.57 | 7.57 | 6.69 | 0.00 | 0.10 | 0.15 | 3.10 |
| naive | 12 | 14 | 7 | 14.84 | 14.45 | 14.45 | 12.88 | 0.00 | 0.00 | 0.00 | 5.28 |
| twoline | 3 | 23 | 9 | 4.81 | 3.97 | -2.49 | 3.03 | 0.17 | 0.39 | 0.74 | 6.11 |
| twoline | 6 | 20 | 8 | 6.98 | 5.60 | -3.27 | 4.39 | 0.30 | 0.40 | 0.80 | 9.84 |
| twoline | 12 | 14 | 7 | 11.38 | 10.44 | -7.78 | 7.53 | 0.07 | 0.43 | 0.93 | 20.35 |
| lin12 | 3 | 23 | 9 | 5.03 | 4.20 | -2.26 | 2.99 | 0.22 | 0.65 | 0.87 | 11.14 |
| lin12 | 6 | 20 | 8 | 7.28 | 6.08 | -2.92 | 4.50 | 0.25 | 0.60 | 0.85 | 15.51 |
| lin12 | 12 | 14 | 7 | 11.15 | 10.04 | -7.08 | 7.20 | 0.21 | 0.64 | 0.93 | 27.16 |
| pw | 3 | 23 | 9 | 5.41 | 4.64 | -1.96 | 3.34 | 0.30 | 0.61 | 0.83 | 8.68 |
| pw | 6 | 20 | 8 | 6.99 | 5.91 | -2.42 | 4.46 | 0.25 | 0.65 | 0.80 | 10.78 |
| pw | 12 | 14 | 7 | 8.72 | 6.97 | -4.12 | 5.62 | 0.50 | 0.64 | 0.71 | 14.81 |
| llt | 3 | 23 | 9 | 4.91 | 3.90 | -2.30 | 2.82 | 0.30 | 0.61 | 0.87 | 9.41 |
| llt | 6 | 20 | 8 | 7.64 | 6.14 | -3.02 | 4.34 | 0.55 | 0.70 | 0.90 | 16.38 |
| llt | 12 | 14 | 7 | 14.41 | 12.56 | -6.11 | 8.08 | 0.21 | 0.71 | 1.00 | 32.98 |
| gp | 3 | 23 | 9 | 3.71 | 3.00 | -0.68 | 2.19 | 0.43 | 0.52 | 0.87 | 6.74 |
| gp | 6 | 20 | 8 | 5.07 | 4.12 | 0.12 | 2.97 | 0.45 | 0.70 | 0.90 | 11.33 |
| gp | 12 | 14 | 7 | 6.10 | 5.55 | 1.97 | 3.72 | 0.50 | 0.79 | 1.00 | 19.32 |
| logistic | 3 | 23 | 9 | 7.38 | 5.83 | -0.28 | 4.38 | 0.04 | 0.30 | 0.52 | 6.68 |
| logistic | 6 | 20 | 8 | 14.18 | 10.75 | -0.98 | 8.16 | 0.10 | 0.25 | 0.35 | 11.74 |
| logistic | 12 | 14 | 7 | 38.04 | 27.09 | -11.88 | 17.52 | 0.14 | 0.14 | 0.43 | 36.23 |
| record | 3 | 23 | 9 | 4.34 | 3.27 | 2.16 | 2.33 | 0.78 | 0.83 | 1.00 | 12.27 |
| record | 6 | 20 | 8 | 4.33 | 3.25 | 1.56 | 2.88 | 0.85 | 0.90 | 1.00 | 21.04 |
| record | 12 | 14 | 7 | 4.39 | 3.49 | 1.45 | 3.65 | 1.00 | 1.00 | 1.00 | 33.99 |
| loss | 3 | 23 | 9 | 3.40 | 2.71 | 0.78 | 2.04 | 0.65 | 0.91 | 1.00 | 10.14 |
| loss | 6 | 20 | 8 | 4.79 | 3.91 | 1.89 | 2.90 | 0.55 | 1.00 | 1.00 | 14.16 |
| loss | 12 | 14 | 7 | 8.56 | 6.57 | 4.98 | 4.67 | 0.64 | 1.00 | 1.00 | 23.75 |
| regime | 3 | 23 | 9 | 5.30 | 4.57 | -2.02 | 3.25 | 0.26 | 0.61 | 0.83 | 8.94 |
| regime | 6 | 20 | 8 | 6.70 | 5.62 | -2.52 | 4.16 | 0.25 | 0.65 | 0.80 | 12.26 |
| regime | 12 | 14 | 7 | 8.00 | 6.05 | -4.18 | 4.61 | 0.57 | 0.64 | 0.71 | 24.14 |
| ens | 3 | 23 | 9 | 3.68 | 3.06 | -0.85 | 2.17 | 0.61 | 0.91 | 1.00 | 12.35 |
| ens | 6 | 20 | 8 | 5.01 | 4.40 | -0.68 | 3.10 | 0.65 | 1.00 | 1.00 | 20.09 |
| ens | 12 | 14 | 7 | 5.94 | 5.62 | -1.20 | 4.43 | 0.93 | 1.00 | 1.00 | 37.73 |
| stack | 3 | 23 | 9 | 4.67 | 3.98 | -2.08 | 2.69 | 0.48 | 0.65 | 0.87 | 11.06 |
| stack | 6 | 20 | 8 | 6.31 | 5.39 | -2.62 | 3.69 | 0.45 | 0.85 | 1.00 | 18.34 |
| stack | 12 | 14 | 7 | 8.28 | 7.05 | -4.68 | 5.21 | 0.79 | 0.93 | 1.00 | 38.01 |

Primary metric (mean CRPS, equal weight per horizon): record 2.96, gp 2.96, loss 3.21, ens 3.23, stack 3.87, regime 4.01, pw 4.47, lin12 4.90, twoline 4.98, llt 5.08, naive 7.80, logistic 10.02.

#### Selection (internal): chosen `ens`; default `ens` primary 4.542

| Candidate | Primary | vs ens (relative) | Paired CRPS diff (pooled) | 90% lo | 90% hi | Qualifies (>=10% and interval < 0) |
|---|---|---|---|---|---|---|
| regime | 4.159 | -0.084 | -0.384 | -0.740 | 0.012 | no |
| lin12 | 4.251 | -0.064 | -0.291 | -0.644 | -0.039 | no |
| twoline | 4.264 | -0.061 | -0.278 | -0.550 | 0.002 | no |
| record | 4.683 | 0.031 | 0.141 | -1.477 | 0.823 | no |
| pw | 4.888 | 0.076 | 0.345 | 0.150 | 0.869 | no |
| logistic | 4.965 | 0.093 | 0.423 | -0.256 | 1.418 | no |
| llt | 5.145 | 0.133 | 0.603 | 0.172 | 1.506 | no |
| gp | 5.385 | 0.186 | 0.843 | 0.481 | 1.264 | no |
| loss | 5.404 | 0.190 | 0.861 | 0.326 | 1.526 | no |
| naive | 12.520 | 1.756 | 7.978 | 7.259 | 8.695 | no |

#### Selection (released): chosen `ens`; default `ens` primary 3.790

| Candidate | Primary | vs ens (relative) | Paired CRPS diff (pooled) | 90% lo | 90% hi | Qualifies (>=10% and interval < 0) |
|---|---|---|---|---|---|---|
| regime | 3.639 | -0.040 | -0.151 | -0.654 | 0.282 | no |
| lin12 | 3.743 | -0.012 | -0.046 | -0.419 | 0.090 | no |
| twoline | 3.798 | 0.002 | 0.009 | -0.245 | 0.154 | no |
| record | 3.950 | 0.042 | 0.160 | -1.224 | 0.774 | no |
| llt | 4.148 | 0.095 | 0.359 | 0.038 | 0.871 | no |
| pw | 4.218 | 0.113 | 0.429 | -0.027 | 0.996 | no |
| gp | 4.227 | 0.115 | 0.437 | 0.206 | 0.746 | no |
| logistic | 4.227 | 0.115 | 0.437 | -0.031 | 1.300 | no |
| loss | 4.372 | 0.154 | 0.583 | 0.360 | 0.943 | no |
| naive | 11.251 | 1.969 | 7.462 | 6.800 | 8.311 | no |

#### Paired CRPS differences (candidate - reference), moving-block bootstrap over origins, 90% intervals

Internal frontier:

| Model | Reference | h | Mean diff | 90% lo | 90% hi | n | Share of folds model better |
|---|---|---|---|---|---|---|---|
| ens | twoline | 3 | 0.003 | -0.385 | 0.361 | 23.000 | 0.522 |
| ens | twoline | 6 | 0.147 | -0.456 | 0.421 | 20.000 | 0.400 |
| ens | twoline | 12 | 0.684 | 0.684 | 1.043 | 14.000 | 0.286 |
| ens | twoline | pooled | 0.278 | -0.002 | 0.579 | - | - |
| lin12 | ens | 3 | 0.003 | -0.324 | 0.387 | 23.000 | 0.304 |
| lin12 | ens | 6 | 0.046 | -0.171 | 0.443 | 20.000 | 0.350 |
| lin12 | ens | 12 | -0.923 | -1.120 | -0.923 | 14.000 | 0.714 |
| lin12 | ens | pooled | -0.291 | -0.619 | -0.034 | - | - |
| lin12 | twoline | 3 | 0.006 | -0.296 | 0.242 | 23.000 | 0.348 |
| lin12 | twoline | 6 | 0.193 | -0.195 | 0.378 | 20.000 | 0.150 |
| lin12 | twoline | 12 | -0.239 | -0.265 | -0.050 | 14.000 | 0.429 |
| lin12 | twoline | pooled | -0.013 | -0.260 | 0.124 | - | - |
| loss | ens | 3 | 0.482 | -0.023 | 1.003 | 23.000 | 0.348 |
| loss | ens | 6 | 1.360 | 0.091 | 2.010 | 20.000 | 0.150 |
| loss | ens | 12 | 0.742 | 0.537 | 0.742 | 14.000 | 0.214 |
| loss | ens | pooled | 0.861 | 0.334 | 1.518 | - | - |
| loss | twoline | 3 | 0.485 | -0.391 | 1.290 | 23.000 | 0.391 |
| loss | twoline | 6 | 1.507 | -0.333 | 2.438 | 20.000 | 0.300 |
| loss | twoline | 12 | 1.426 | 1.367 | 1.677 | 14.000 | 0.071 |
| loss | twoline | pooled | 1.140 | 0.378 | 1.994 | - | - |
| pw | ens | 3 | 0.194 | -0.329 | 1.102 | 23.000 | 0.696 |
| pw | ens | 6 | 0.130 | -0.314 | 0.320 | 20.000 | 0.750 |
| pw | ens | 12 | 0.711 | 0.579 | 0.762 | 14.000 | 0.143 |
| pw | ens | pooled | 0.345 | 0.138 | 0.865 | - | - |
| pw | twoline | 3 | 0.198 | -0.427 | 1.024 | 23.000 | 0.522 |
| pw | twoline | 6 | 0.277 | -0.718 | 0.692 | 20.000 | 0.450 |
| pw | twoline | 12 | 1.396 | 1.393 | 1.673 | 14.000 | 0.214 |
| pw | twoline | pooled | 0.623 | 0.180 | 1.353 | - | - |
| record | ens | 3 | 0.514 | -0.017 | 1.082 | 23.000 | 0.348 |
| record | ens | 6 | 0.396 | -0.769 | 1.171 | 20.000 | 0.300 |
| record | ens | 12 | -0.488 | -0.488 | 0.804 | 14.000 | 0.571 |
| record | ens | pooled | 0.141 | -1.446 | 0.762 | - | - |
| record | twoline | 3 | 0.517 | -0.135 | 1.112 | 23.000 | 0.478 |
| record | twoline | 6 | 0.543 | -0.706 | 0.951 | 20.000 | 0.300 |
| record | twoline | 12 | 0.196 | 0.196 | 1.847 | 14.000 | 0.286 |
| record | twoline | pooled | 0.419 | -1.305 | 1.053 | - | - |
| regime | ens | 3 | 0.166 | -0.341 | 1.012 | 23.000 | 0.696 |
| regime | ens | 6 | -0.094 | -0.448 | -0.007 | 20.000 | 0.700 |
| regime | ens | 12 | -1.223 | -1.284 | -0.989 | 14.000 | 0.929 |
| regime | ens | pooled | -0.384 | -0.727 | 0.010 | - | - |
| regime | twoline | 3 | 0.169 | -0.413 | 0.945 | 23.000 | 0.565 |
| regime | twoline | 6 | 0.053 | -0.716 | 0.287 | 20.000 | 0.650 |
| regime | twoline | 12 | -0.538 | -0.538 | -0.006 | 14.000 | 0.571 |
| regime | twoline | pooled | -0.105 | -0.666 | 0.497 | - | - |
| stack | ens | 3 | 0.212 | -0.171 | 0.901 | 23.000 | 0.609 |
| stack | ens | 6 | 0.168 | -0.100 | 0.253 | 20.000 | 0.650 |
| stack | ens | 12 | 0.332 | 0.269 | 0.332 | 14.000 | 0.357 |
| stack | ens | pooled | 0.237 | 0.068 | 0.594 | - | - |
| stack | twoline | 3 | 0.215 | -0.315 | 0.825 | 23.000 | 0.435 |
| stack | twoline | 6 | 0.314 | -0.485 | 0.652 | 20.000 | 0.350 |
| stack | twoline | 12 | 1.016 | 1.016 | 1.313 | 14.000 | 0.286 |
| stack | twoline | pooled | 0.515 | 0.093 | 1.075 | - | - |
| twoline | ens | 3 | -0.003 | -0.361 | 0.385 | 23.000 | 0.478 |
| twoline | ens | 6 | -0.147 | -0.421 | 0.456 | 20.000 | 0.600 |
| twoline | ens | 12 | -0.684 | -1.043 | -0.684 | 14.000 | 0.714 |
| twoline | ens | pooled | -0.278 | -0.579 | 0.002 | - | - |

Released frontier, structural coupling vs the released-only ensemble:

| Model | Reference | h | Mean diff | 90% lo | 90% hi | n | Share better |
|---|---|---|---|---|---|---|---|
| structural_dates_given | ens | 3 | -0.269 | -0.702 | 0.290 | 23.000 | 0.609 |
| structural_dates_given | ens | 6 | -0.275 | -0.730 | 0.499 | 20.000 | 0.550 |
| structural_dates_given | ens | 12 | 0.605 | 0.396 | 0.700 | 14.000 | 0.143 |
| structural_dates_given | ens | pooled | 0.020 | -0.426 | 0.471 | - | - |
| structural_cadence | ens | 3 | -0.004 | -0.508 | 0.582 | 23.000 | 0.522 |
| structural_cadence | ens | 6 | 0.203 | -0.097 | 1.165 | 20.000 | 0.350 |
| structural_cadence | ens | 12 | 1.604 | 1.374 | 1.615 | 14.000 | 0.000 |
| structural_cadence | ens | pooled | 0.601 | -0.003 | 1.298 | - | - |

#### Calibration of the selected model (internal frontier)

| h | n | 80% cov raw | k (fit) | Applied | k (first half) | 80% cov 2nd half raw | 80% cov 2nd half with first-half k | 50% cov with k | 95% cov with k |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 23 | 0.78 | 1.06 | no | 0.50 | 0.67 | 0.25 | 0.52 | 0.96 |
| 6 | 20 | 0.75 | 1.56 | no | 0.50 | 0.50 | 0.30 | 0.65 | 1.00 |
| 12 | 14 | 0.43 | 3.98 | yes | 0.95 | 0.00 | 0.00 | 0.79 | 1.00 |

Applied factors by horizon (months: k): {3: 1.0, 6: 1.0, 12: 3.98}; in-sample 80% coverage after them: {3: 0.78, 6: 0.75, 12: 0.86} (in-sample by construction; the split-half columns are the out-of-sample check). Between tested horizons k is interpolated linearly in the horizon, 1 at zero, held at the 12-month value beyond.

#### Next-release backtest (release date given; information = models internally dated before the origin, never the target)

| Lead (months) | Method | n | Targets | RMSE | MAE | Bias | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | structural_median | 13 | 13 | 3.23 | 2.56 | 0.29 | - | - | - | - |
| 1 | twoline | 13 | 13 | 3.76 | 2.72 | 0.03 | - | - | - | - |
| 1 | prev_family | 13 | 13 | 8.07 | 6.76 | 6.13 | - | - | - | - |
| 1 | released_frontier | 13 | 13 | 4.34 | 3.94 | 2.75 | - | - | - | - |
| 1 | internal_known | 13 | 13 | 3.97 | 3.58 | 2.02 | - | - | - | - |
| 1 | structural (CRPS, coverage) | 13 | 13 | - | - | - | 1.97 | 0.46 | 0.85 | 0.85 |
| 3 | structural_median | 12 | 12 | 3.70 | 2.90 | 1.24 | - | - | - | - |
| 3 | twoline | 12 | 12 | 5.53 | 4.61 | 0.93 | - | - | - | - |
| 3 | prev_family | 12 | 12 | 12.01 | 11.25 | 11.25 | - | - | - | - |
| 3 | released_frontier | 12 | 12 | 7.46 | 6.94 | 6.76 | - | - | - | - |
| 3 | internal_known | 12 | 12 | 6.33 | 5.72 | 5.54 | - | - | - | - |
| 3 | structural (CRPS, coverage) | 12 | 12 | - | - | - | 2.27 | 0.50 | 0.75 | 0.83 |

Every fold:

| Target | Lead | Actual | Structural median | 80% width | In 80% | Previous in family | Two-line | Released frontier |
|---|---|---|---|---|---|---|---|---|
| 3.7 Sonnet | 1 | 140.50 | 137.52 | 8.87 | 1.00 | 132.90 | 137.51 | 132.90 |
| 3.7 Sonnet | 3 | 140.50 | 137.82 | 9.08 | 1.00 | 132.90 | 137.51 | 132.90 |
| Opus 4 | 1 | 143.50 | 142.87 | 6.87 | 1.00 | 124.20 | 142.96 | 140.50 |
| Opus 4 | 3 | 143.50 | 143.03 | 6.89 | 1.00 | 124.20 | 140.66 | 132.90 |
| Opus 4.1 (no thinking) | 1 | 139.40 | 146.30 | 6.55 | 0.00 | 143.50 | 147.32 | 143.50 |
| Opus 4.1 (no thinking) | 3 | 139.40 | 146.06 | 9.88 | 0.00 | 124.20 | 146.13 | 140.50 |
| Sonnet 4.5 | 1 | 148.00 | 148.11 | 8.34 | 1.00 | 140.50 | 151.56 | 143.50 |
| Sonnet 4.5 | 3 | 148.00 | 148.60 | 8.21 | 1.00 | 140.50 | 151.56 | 143.50 |
| Opus 4.5 | 1 | 151.80 | 148.08 | 7.52 | 1.00 | 139.40 | 143.24 | 148.00 |
| Opus 4.5 | 3 | 151.80 | 148.84 | 10.27 | 1.00 | 139.40 | 145.06 | 143.50 |
| Opus 4.6 | 1 | 157.60 | 152.65 | 7.18 | 0.00 | 151.80 | 154.71 | 151.80 |
| Opus 4.6 | 3 | 157.60 | 150.75 | 8.35 | 0.00 | 139.40 | 145.76 | 148.00 |
| Opus 4.7 | 1 | 161.10 | 158.59 | 8.06 | 1.00 | 157.60 | 161.33 | 157.60 |
| Opus 4.7 | 3 | 161.10 | 155.29 | 8.03 | 0.00 | 151.80 | 157.49 | 151.80 |
| Opus 4.8 | 1 | 164.40 | 168.88 | 12.13 | 1.00 | 161.10 | 164.16 | 168.00 |
| Opus 4.8 | 3 | 164.40 | 160.70 | 9.15 | 1.00 | 157.60 | 163.57 | 157.60 |
| Fable 5 | 1 | 169.90 | 169.50 | 13.20 | 1.00 | 168.00 | 172.58 | 168.00 |
| Opus 5 | 1 | 170.70 | 171.22 | 10.95 | 1.00 | 164.40 | 169.75 | 169.90 |
| Opus 5 | 3 | 170.70 | 173.10 | 16.81 | 1.00 | 161.10 | 168.30 | 168.00 |
| Fable 5.1 | 1 | 174.60 | 172.31 | 10.91 | 1.00 | 169.90 | 176.95 | 170.70 |
| Fable 5.1 | 3 | 174.60 | 173.78 | 14.50 | 1.00 | 168.00 | 183.04 | 168.00 |
| Opus 5.5 | 1 | 177.40 | 176.37 | 9.24 | 1.00 | 170.70 | 175.73 | 170.70 |
| Opus 5.5 | 3 | 177.40 | 175.86 | 15.53 | 1.00 | 164.40 | 175.37 | 169.90 |
| Fable 5.2 | 1 | 179.40 | 182.13 | 8.25 | 1.00 | 174.60 | 180.13 | 177.40 |
| Fable 5.2 | 3 | 179.40 | 179.75 | 11.40 | 1.00 | 169.90 | 182.74 | 170.70 |

#### Scale drift between fits

Later fit regressed on earlier fit over shared models:

| Earlier fit | Later fit | Shared models | Mean shift | Slope | Residual sd | Range ratio |
|---|---|---|---|---|---|---|
| opus4.8 | post | 3 | 8.53 | 1.59 | 0.80 | 1.64 |
| fable5.1 | opus5.5 | 3 | 5.21 | 1.44 | 0.93 | 1.44 |
| fable5.1 | fable5.2 | 3 | 9.51 | 1.56 | 1.03 | 1.56 |
| fable5.1 | post | 3 | 11.01 | 1.86 | 1.28 | 1.86 |
| opus5.5 | fable5.2 | 5 | 4.43 | 1.18 | 0.30 | 1.21 |
| opus5.5 | post | 5 | 6.31 | 1.25 | 0.86 | 1.26 |
| fable5.2 | post | 14 | 0.61 | 1.06 | 0.70 | 1.05 |

The same increment in each fit:

| Pair | Fit | Increment |
|---|---|---|
| Fable 5 -> Opus 5 | opus5 | 0.80 |
| Fable 5 -> Opus 5 | fable5.1 | 1.27 |
| Fable 5 -> Opus 5 | opus5.5 | 0.69 |
| Fable 5 -> Opus 5 | fable5.2 | 0.72 |
| Fable 5 -> Opus 5 | post | 0.80 |
| Opus 5 -> Fable 5.1 | fable5.1 | 1.25 |
| Opus 5 -> Fable 5.1 | opus5.5 | 2.94 |
| Opus 5 -> Fable 5.1 | fable5.2 | 3.22 |
| Opus 5 -> Fable 5.1 | post | 3.90 |
| Fable 5.1 -> Opus 5.5 | opus5.5 | 1.24 |
| Fable 5.1 -> Opus 5.5 | fable5.2 | 2.16 |
| Fable 5.1 -> Opus 5.5 | post | 2.80 |
| Opus 5.5 -> Fable 5.2 | fable5.2 | 2.34 |
| Opus 5.5 -> Fable 5.2 | post | 2.00 |
| Mythos Preview -> Fable 5 | fable5 | 2.38 |
| Mythos Preview -> Fable 5 | opus5.5 | 2.61 |
| Mythos Preview -> Fable 5 | fable5.2 | 2.97 |
| Mythos Preview -> Fable 5 | post | 1.90 |
| Mythos Preview -> Opus 5.5 | opus5.5 | 7.48 |
| Mythos Preview -> Opus 5.5 | fable5.2 | 9.07 |
| Mythos Preview -> Opus 5.5 | post | 9.40 |

Card-stated slope x time to the next frontier model, against the increment in each later fit:

| Card | Stated slope | Base | Next | Days | Predicted | Measured in | Actual | Error |
|---|---|---|---|---|---|---|---|---|
| opus4.8 | 13.60 | Mythos Preview | Fable 5 | 61 | 2.27 | fable5 | 2.38 | 0.11 |
| opus4.8 | 13.60 | Mythos Preview | Fable 5 | 61 | 2.27 | opus5.5 | 2.61 | 0.34 |
| opus4.8 | 13.60 | Mythos Preview | Fable 5 | 61 | 2.27 | fable5.2 | 2.97 | 0.70 |
| opus4.8 | 13.60 | Mythos Preview | Fable 5 | 61 | 2.27 | post | 1.90 | -0.37 |
| opus4.8 | 13.60 | Mythos Preview | Opus 5 | 107 | 3.98 | opus5.5 | 3.30 | -0.68 |
| opus4.8 | 13.60 | Mythos Preview | Opus 5 | 107 | 3.98 | fable5.2 | 3.69 | -0.29 |
| opus4.8 | 13.60 | Mythos Preview | Opus 5 | 107 | 3.98 | post | 2.70 | -1.28 |
| opus5.5 | 22.20 | Opus 5.5 | Fable 5.2 | 13 | 0.80 | fable5.2 | 2.34 | 1.54 |
| opus5.5 | 22.20 | Opus 5.5 | Fable 5.2 | 13 | 0.80 | post | 2.00 | 1.20 |
| opus5.5 | 22.20 | Opus 5.5 | Internal model Sep 2026 | 16 | 0.98 | post | 4.40 | 3.42 |
| opus5.5 | 22.20 | Opus 5.5 | Internal model Nov 2026 | 62 | 3.77 | post | 8.90 | 5.13 |
| fable5.2 | 28.70 | Fable 5.2 | Internal model Sep 2026 | 3 | 0.23 | post | 2.40 | 2.17 |
| fable5.2 | 28.70 | Fable 5.2 | Internal model Nov 2026 | 49 | 3.85 | post | 6.90 | 3.05 |

One-step-ahead within each fit (two-line rule on the fit's own earlier records):

| Fit | n | RMSE | Bias |
|---|---|---|---|
| fable5.2 | 11 | 2.71 | 0.49 |
| opus5.5 | 2 | 1.61 | 1.06 |
| post | 15 | 2.88 | 0.40 |

On the targets all three full fits share: fable5.2 RMSE 1.14, opus5.5 RMSE 1.61, post RMSE 1.72.

#### Mappings onto the post's scale

Card overlap ('anchor + stretch'), leave-one-out tested:

| Model | Card value | Anchor | Anchor in card | Reference fit | n | Stretch b | Distance | Mapped | sd | LOO RMSE | LOO n | LOO max | Anchor mismatch |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet 5.5 | 167.93 | Opus 5.5 | 169.12 | opus5.5 | 5 | 1.25 | -1.19 | 175.91 | 1.55 | 1.52 | 4 | 1.77 | 0.24 |
| Haiku 5.5 | 167.11 | Opus 5.5 | 174.56 | fable5.2 | 6 | 1.06 | -7.45 | 169.49 | 1.04 | 0.91 | 5 | 1.16 | 0.22 |

Public ECI -> post AECI (released models from 2025), forms by leave-one-out (chosen `linear`):

| Form | n | LOO RMSE | LOO max |
|---|---|---|---|
| linear | 13 | 2.34 | 5.40 |
| linear_time | 13 | 2.68 | 5.51 |
| quadratic | 13 | 2.97 | 6.97 |

The ECI mapping puts Sonnet 5.5 and Haiku 5.5 3-5 points below their card-mapped values; the RMS of that disagreement (4.15) is added to the sd of every ECI-mapped value.

Family points and offsets below the internal frontier at the internal date:

| Model | Family | Value | sd | I at internal date | Offset | Source |
|---|---|---|---|---|---|---|
| Claude 3 Opus | opus | 124.20 | 0.00 | 124.20 | 0.00 | post |
| 3.5 Sonnet | sonnet | 130.00 | 0.00 | 130.00 | 0.00 | post |
| 3.6 Sonnet | sonnet | 132.90 | 0.00 | 132.90 | 0.00 | post |
| 3.7 Sonnet | sonnet | 140.50 | 0.00 | 140.50 | 0.00 | post |
| Claude Sonnet 4 | sonnet | 139.83 | 2.55 | 140.50 | 0.67 | public ECI 141.86 mapped (linear) |
| Opus 4 | opus | 143.50 | 0.00 | 143.50 | 0.00 | post |
| Opus 4.1 (no thinking) | opus | 139.40 | 0.00 | 143.50 | 4.10 | post |
| Sonnet 4.5 | sonnet | 148.00 | 0.00 | 148.00 | 0.00 | post |
| Claude Haiku 4.5 | haiku | 141.12 | 2.53 | 148.00 | 6.88 | public ECI 142.83 mapped (linear) |
| Opus 4.5 | opus | 151.80 | 0.00 | 151.80 | 0.00 | post |
| Opus 4.6 | opus | 157.60 | 0.00 | 157.60 | 0.00 | post |
| Claude Sonnet 4.6 | sonnet | 154.48 | 2.42 | 157.60 | 3.12 | public ECI 152.86 mapped (linear) |
| Mythos Preview | fable | 168.00 | 0.00 | 168.00 | 0.00 | post |
| Opus 4.7 | opus | 161.10 | 0.00 | 168.00 | 6.90 | post |
| Opus 4.8 | opus | 164.40 | 0.00 | 168.00 | 3.60 | post |
| Fable 5 | fable | 169.90 | 0.00 | 169.90 | 0.00 | post |
| Claude Sonnet 5 | sonnet | 159.91 | 2.40 | 169.90 | 9.99 | public ECI 156.94 mapped (linear) |
| Opus 5 | opus | 170.70 | 0.00 | 170.70 | 0.00 | post |
| Fable 5.1 | fable | 174.60 | 0.00 | 175.80 | 1.20 | post |
| Opus 5.5 | opus | 177.40 | 0.00 | 177.40 | 0.00 | post |
| Sonnet 5.5 | sonnet | 175.91 | 1.55 | 177.40 | 1.49 | card sonnet5.5 via Opus 5.5 (stretch from opus5.5) |
| Fable 5.2 | fable | 179.40 | 0.00 | 179.40 | 0.00 | post |
| Haiku 5.5 | haiku | 169.49 | 1.04 | 181.80 | 12.31 | card haiku5.5 via Opus 5.5 (stretch from fable5.2) |

#### Live forecast

Internal frontier fan (calibrated), selected months:

| Date | Median | 50% lo | 50% hi | 80% lo | 80% hi | 95% lo | 95% hi | Beyond tested |
|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | 188.9 | 186.9 | 190.8 | 186.3 | 192.6 | 186.3 | 195.0 | no |
| 2027-03-31 | 196.7 | 193.8 | 199.4 | 190.6 | 201.9 | 186.8 | 205.8 | no |
| 2027-06-30 | 204.6 | 199.2 | 209.8 | 194.6 | 214.9 | 190.0 | 222.8 | no |
| 2027-09-30 | 212.8 | 200.3 | 226.3 | 195.0 | 242.7 | 190.2 | 264.9 | no |
| 2027-12-31 | 221.2 | 201.2 | 243.5 | 195.1 | 277.8 | 190.2 | 315.7 | yes |
| 2028-06-30 | 237.0 | 204.9 | 267.7 | 195.4 | 330.6 | 190.5 | 387.5 | yes |
| 2028-12-31 | 252.7 | 208.7 | 292.9 | 195.9 | 388.8 | 190.7 | 472.2 | yes |

Same, before the calibration factor:

| Date | Median | 50% lo | 50% hi | 80% lo | 80% hi | 95% lo | 95% hi | Beyond tested |
|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | 188.9 | 186.9 | 190.8 | 186.3 | 192.6 | 186.3 | 195.0 | no |
| 2027-03-31 | 196.7 | 193.8 | 199.4 | 190.6 | 201.9 | 186.8 | 205.8 | no |
| 2027-06-30 | 204.6 | 200.6 | 208.3 | 195.9 | 211.9 | 190.8 | 217.6 | no |
| 2027-09-30 | 212.4 | 207.1 | 217.2 | 201.5 | 222.8 | 195.3 | 230.5 | no |
| 2027-12-31 | 220.1 | 213.2 | 225.8 | 206.8 | 234.5 | 199.1 | 244.0 | yes |
| 2028-06-30 | 235.2 | 224.7 | 242.8 | 216.4 | 258.7 | 205.7 | 273.3 | yes |
| 2028-12-31 | 249.8 | 235.8 | 260.1 | 224.9 | 284.2 | 211.4 | 305.6 | yes |

Released frontier fan (structural, model-line release dates):

| Date | Median | 50% lo | 50% hi | 80% lo | 80% hi | 95% lo | 95% hi | Beyond tested |
|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | 185.4 | 179.4 | 186.7 | 179.4 | 187.8 | 179.4 | 190.0 | no |
| 2027-03-31 | 191.8 | 188.2 | 195.1 | 186.6 | 197.9 | 185.2 | 201.9 | no |
| 2027-06-30 | 200.2 | 196.1 | 204.1 | 192.1 | 208.2 | 188.2 | 214.1 | no |
| 2027-09-30 | 208.0 | 199.8 | 217.9 | 195.1 | 229.9 | 190.1 | 247.9 | no |
| 2027-12-31 | 216.6 | 201.3 | 236.2 | 195.9 | 263.9 | 191.0 | 299.4 | yes |
| 2028-06-30 | 232.9 | 204.5 | 261.4 | 196.6 | 318.0 | 191.6 | 371.7 | yes |
| 2028-12-31 | 248.9 | 208.5 | 286.6 | 197.3 | 374.8 | 192.0 | 453.3 | yes |

Gap I - R:

| Date | Median | 50% lo | 50% hi | 80% lo | 80% hi | 95% lo | 95% hi | Beyond tested |
|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | 4.5 | 1.6 | 8.0 | 0.1 | 10.9 | -1.0 | 13.5 | no |
| 2027-03-31 | 3.9 | 1.7 | 6.6 | 0.4 | 9.6 | -0.8 | 13.8 | no |
| 2027-06-30 | 3.7 | 1.3 | 6.8 | -0.0 | 10.2 | -1.1 | 15.2 | no |
| 2027-09-30 | 2.9 | 0.1 | 7.9 | -0.9 | 15.0 | -1.7 | 26.9 | no |
| 2027-12-31 | 2.2 | -0.4 | 7.1 | -1.3 | 14.8 | -2.0 | 30.3 | yes |
| 2028-06-30 | 1.8 | -0.8 | 6.3 | -1.5 | 12.4 | -2.2 | 25.7 | yes |
| 2028-12-31 | 2.0 | -1.0 | 6.7 | -1.7 | 13.1 | -2.3 | 27.7 | yes |

Next release per family:

| Family | Median | 50% lo | 50% hi | 80% lo | 80% hi | 95% lo | 95% hi | Median date | P(by 2026-12-31) | P(>= Nov internal 186.3) | P(> released frontier 179.4) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| opus | 186.05 | 184.15 | 187.32 | 181.29 | 190.51 | 178.91 | 195.98 | 2026-12-27 | 0.54 | 0.44 | 0.96 |
| opus_overlay | 186.21 | 184.52 | 187.69 | 181.55 | 191.87 | 179.01 | 197.62 | 2027-01-10 | 0.40 | 0.48 | 0.96 |
| sonnet | 186.88 | 184.55 | 190.77 | 179.87 | 195.05 | 173.62 | 201.90 | 2027-01-11 | 0.40 | 0.57 | 0.91 |
| fable | 186.60 | 184.97 | 189.56 | 182.02 | 194.64 | 179.13 | 201.79 | 2027-02-01 | 0.15 | 0.55 | 0.97 |
| haiku | 191.64 | 184.05 | 202.92 | 178.28 | 220.73 | 173.42 | 257.14 | 2027-07-11 | 0.02 | 0.67 | 0.88 |

Live medians of every candidate at the checkpoints (uncalibrated):

| model | 2026-12-31 | 2027-03-31 | 2027-06-30 | 2027-12-31 |
|---|---|---|---|---|
| naive | 186.8 | 187.6 | 188.5 | 190.0 |
| twoline | 190.9 | 198.9 | 206.9 | 223.3 |
| lin12 | 188.7 | 196.7 | 204.8 | 221.2 |
| pw | 189.0 | 197.1 | 205.3 | 221.9 |
| llt | 190.4 | 198.9 | 207.5 | 225.0 |
| gp | 189.0 | 196.9 | 204.2 | 216.2 |
| logistic | 189.5 | 198.9 | 209.1 | 231.7 |
| record | 186.3 | 194.1 | 201.7 | 216.4 |
| loss | 188.1 | 192.5 | 198.4 | 211.1 |
| regime | 189.0 | 197.0 | 204.9 | 220.9 |

#### Acceleration sensitivity (regime model; internal frontier)

| Weights | End-2026 median | Mid-2027 median | End-2027 median | End-2027 80% lo | End-2027 80% hi |
|---|---|---|---|---|---|
| pre-registered (hold 0.40, revert 0.35, compound 0.25) | 188.9 | 204.9 | 220.9 | 210.0 | 242.4 |
| hold only | 189.0 | 205.3 | 221.8 | 217.8 | 226.2 |
| revert only | 188.7 | 201.4 | 211.4 | 208.2 | 214.7 |
| compound only | 189.2 | 210.6 | 241.3 | 236.1 | 246.9 |
| equal thirds | 188.9 | 205.3 | 221.7 | 210.0 | 243.8 |
| sceptical (hold 0.25, revert 0.60, compound 0.15) | 188.8 | 202.9 | 213.8 | 208.9 | 239.4 |
| research-note worker (hold 0.35, revert 0.15, compound 0.50) | 189.1 | 207.4 | 227.7 | 212.2 | 244.6 |

Pretraining delay (loss-leading model):

| variant | end_2026_median | mid_2027_median | end_2027_median | end_2027_lo80 | end_2027_hi80 |
|---|---|---|---|---|---|
| loss model, loss trend continues | 188.1 | 198.4 | 211.0 | 203.8 | 219.1 |
| loss model, no new base model until 2027-04-01 | 187.9 | 194.8 | 206.9 | 200.5 | 213.6 |

Share of first post-pause frontier releases frozen at the pause date:

| Freeze share | Next Opus median | Next Fable median |
|---|---|---|
| 0.00 | 186.76 | 189.60 |
| 0.50 | 186.06 | 186.59 |
| 1.00 | 185.62 | 185.72 |
<!-- END GENERATED -->
