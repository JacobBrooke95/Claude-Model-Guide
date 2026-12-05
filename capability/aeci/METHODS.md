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
4. (v2, review B1) **Calibration factor.** The pre-registered trigger is kept (80% coverage below 0.70 or above 0.92), but the factor is now the k in [1, 4] that minimises mean CRPS over the horizon's folds, not the k that brings 80% coverage to 0.80. Reason: the coverage-target k (3.98 at 12 months in v1) made the pre-registered primary metric worse (12-month CRPS 7.71 vs 7.55 unwidened) because the misses are one-sided and the ensemble right-skewed; it put the end-2027 95% bound at 316. Both factors are reported.
5. (v2, review M1) A release value is capped at I(D - L).
6. (v2, review M2) Opus 4.1 "(no thinking)" is excluded from the offset pools (not at best settings).
7. (v2, review M3) The freeze share also applies to the first post-pause Sonnet.
8. (v2, review M4) Diagnostic `logistic_cap` (ceiling within 30 of the record) added outside the ensemble and outside selection.
9. (v2, review M5) A released-only statistical fan (`fan.released_statistical`) is published next to the structural one for comparison.
10. The pooled paired bootstrap resamples origins jointly with a 6-month block (per-horizon intervals use max(3, h) as pre-registered).

## 10. Review outcomes

The brief asked for an independent reviewer spawned with the Agent tool; that tool was not available to the worker that built the model, so both rounds are scripted audits by the same worker, with recomputation scripts in `research/review-scripts/`. They are labelled as such and do not replace an independent review.

- Round 1 (`research/01-adversarial-review-v1.md`): one blocker (B1 calibration factor), five majors (M1-M5), minors. All fixed in v2 (section 9, items 4-10).
- Round 2 (`research/02-adversarial-review-v2.md`): fixes verified; full re-run reproduces the committed output; Monte Carlo noise of the central path about 0.3 points; no blockers.
- v1's frozen predictions are marked superseded and are never graded.

## 11. Limitations

- About 21 points on one hindsight scale; 9-12 distinct targets per horizon. The data cannot distinguish the trend candidates from each other or from the two-line rule (paired intervals cover zero).
- The 12-month behaviour is learnt from one regime change.
- Internal models are disclosed for August-November 2026 only; the internal frontier before that is a lower bound.
- Sonnet and Haiku rest on mapped values; Haiku's next release is beyond any tested lead.
- AECI above about 200 is an extrapolation of the index itself (the post: many key benchmarks are saturating).

## Results (generated by run.py)

<!-- BEGIN GENERATED -->
Model version `aeci-v2`, as of 2026-12-05 (data cut-off 2026-12-04). Input hash `21f28350d50b1e3b`.

#### Backtest: Internal frontier I(t), internal dates

| Model | h (months) | n | Distinct targets | RMSE | MAE | Bias (actual - median) | CRPS | Cov 50% | Cov 80% | Cov 95% | Mean 80% width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| naive | 3 | 23 | 12 | 7.09 | 5.89 | 5.76 | 5.37 | 0.00 | 0.04 | 0.09 | 1.84 |
| naive | 6 | 20 | 11 | 12.22 | 11.30 | 11.30 | 10.37 | 0.00 | 0.05 | 0.05 | 3.12 |
| naive | 12 | 14 | 9 | 24.32 | 23.53 | 23.53 | 21.87 | 0.00 | 0.00 | 0.00 | 5.55 |
| twoline | 3 | 23 | 12 | 4.02 | 3.19 | -0.17 | 2.43 | 0.26 | 0.65 | 0.83 | 6.62 |
| twoline | 6 | 20 | 11 | 5.46 | 3.75 | 1.99 | 3.37 | 0.55 | 0.65 | 0.75 | 9.29 |
| twoline | 12 | 14 | 9 | 10.60 | 8.49 | 8.49 | 7.03 | 0.29 | 0.71 | 0.71 | 15.83 |
| lin12 | 3 | 23 | 12 | 4.10 | 3.13 | 0.06 | 2.43 | 0.56 | 0.74 | 0.91 | 10.72 |
| lin12 | 6 | 20 | 11 | 5.73 | 4.11 | 2.39 | 3.54 | 0.60 | 0.65 | 0.85 | 14.41 |
| lin12 | 12 | 14 | 9 | 10.61 | 8.43 | 8.37 | 6.75 | 0.29 | 0.71 | 0.86 | 21.38 |
| pw | 3 | 23 | 12 | 4.67 | 3.35 | -0.23 | 2.61 | 0.43 | 0.56 | 0.83 | 6.18 |
| pw | 6 | 20 | 11 | 6.18 | 4.56 | 1.82 | 3.64 | 0.35 | 0.60 | 0.75 | 7.20 |
| pw | 12 | 14 | 9 | 11.60 | 10.06 | 10.06 | 8.42 | 0.07 | 0.29 | 0.43 | 7.63 |
| llt | 3 | 23 | 12 | 5.32 | 3.88 | 0.18 | 3.09 | 0.30 | 0.43 | 0.65 | 5.65 |
| llt | 6 | 20 | 11 | 6.87 | 5.09 | 1.70 | 4.12 | 0.35 | 0.50 | 0.70 | 6.94 |
| llt | 12 | 14 | 9 | 11.17 | 9.54 | 9.54 | 8.23 | 0.07 | 0.21 | 0.29 | 6.80 |
| gp | 3 | 23 | 12 | 5.22 | 4.05 | 1.67 | 3.18 | 0.26 | 0.43 | 0.61 | 5.22 |
| gp | 6 | 20 | 11 | 6.30 | 4.58 | 3.98 | 3.88 | 0.45 | 0.55 | 0.65 | 6.20 |
| gp | 12 | 14 | 9 | 11.86 | 10.33 | 10.33 | 9.07 | 0.07 | 0.14 | 0.29 | 6.17 |
| logistic | 3 | 23 | 12 | 4.02 | 2.95 | 0.74 | 2.36 | 0.61 | 0.74 | 0.78 | 8.33 |
| logistic | 6 | 20 | 11 | 6.54 | 4.86 | 3.27 | 4.05 | 0.55 | 0.70 | 0.70 | 12.30 |
| logistic | 12 | 14 | 9 | 13.76 | 10.91 | 10.69 | 8.66 | 0.29 | 0.50 | 0.71 | 21.81 |
| logistic_cap | 3 | 23 | 12 | 4.97 | 3.82 | 2.35 | 2.97 | 0.39 | 0.61 | 0.65 | 7.29 |
| logistic_cap | 6 | 20 | 11 | 8.12 | 6.24 | 5.43 | 5.38 | 0.40 | 0.40 | 0.55 | 9.97 |
| logistic_cap | 12 | 14 | 9 | 15.04 | 12.52 | 12.43 | 11.23 | 0.21 | 0.36 | 0.36 | 16.18 |
| record | 3 | 23 | 12 | 5.80 | 4.81 | 4.17 | 2.98 | 0.52 | 0.96 | 0.96 | 12.73 |
| record | 6 | 20 | 11 | 6.68 | 5.41 | 4.99 | 3.93 | 0.55 | 0.85 | 1.00 | 20.44 |
| record | 12 | 14 | 9 | 12.91 | 11.72 | 11.72 | 7.24 | 0.29 | 0.93 | 1.00 | 31.92 |
| loss | 3 | 23 | 12 | 5.12 | 3.80 | 2.57 | 2.92 | 0.43 | 0.65 | 0.87 | 9.05 |
| loss | 6 | 20 | 11 | 7.58 | 5.78 | 5.09 | 4.86 | 0.45 | 0.55 | 0.60 | 11.86 |
| loss | 12 | 14 | 9 | 11.93 | 10.08 | 10.02 | 8.40 | 0.29 | 0.36 | 0.64 | 18.74 |
| regime | 3 | 23 | 12 | 4.63 | 3.35 | -0.32 | 2.61 | 0.43 | 0.56 | 0.78 | 6.33 |
| regime | 6 | 20 | 11 | 5.89 | 4.38 | 1.56 | 3.43 | 0.40 | 0.65 | 0.80 | 8.22 |
| regime | 12 | 14 | 9 | 10.87 | 9.16 | 9.16 | 6.46 | 0.29 | 0.57 | 0.79 | 12.76 |
| ens | 3 | 23 | 12 | 4.27 | 3.25 | 0.93 | 2.44 | 0.52 | 0.78 | 0.96 | 9.78 |
| ens | 6 | 20 | 11 | 5.82 | 4.07 | 3.25 | 3.52 | 0.55 | 0.70 | 0.80 | 12.68 |
| ens | 12 | 14 | 9 | 11.64 | 9.96 | 9.96 | 7.67 | 0.21 | 0.36 | 0.79 | 16.40 |
| stack | 3 | 23 | 12 | 4.68 | 3.41 | -0.07 | 2.64 | 0.39 | 0.65 | 0.83 | 8.64 |
| stack | 6 | 20 | 11 | 6.19 | 4.66 | 1.84 | 3.72 | 0.45 | 0.65 | 0.80 | 10.19 |
| stack | 12 | 14 | 9 | 11.50 | 9.87 | 9.87 | 8.06 | 0.21 | 0.36 | 0.64 | 13.16 |

Primary metric (mean CRPS, equal weight per horizon): regime 4.17, lin12 4.24, twoline 4.28, ens 4.54, record 4.72, stack 4.81, pw 4.89, logistic 5.02, llt 5.15, gp 5.38, loss 5.39, logistic_cap 6.53, naive 12.54.

#### Backtest: Released frontier R(t), public dates (structural rows use insider information)

| Model | h (months) | n | Distinct targets | RMSE | MAE | Bias (actual - median) | CRPS | Cov 50% | Cov 80% | Cov 95% | Mean 80% width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| naive | 3 | 23 | 12 | 6.40 | 5.38 | 5.25 | 4.86 | 0.00 | 0.00 | 0.04 | 1.84 |
| naive | 6 | 20 | 11 | 11.49 | 10.46 | 10.46 | 9.53 | 0.00 | 0.05 | 0.05 | 3.12 |
| naive | 12 | 14 | 9 | 21.68 | 21.03 | 21.03 | 19.35 | 0.00 | 0.00 | 0.00 | 5.59 |
| twoline | 3 | 23 | 12 | 3.92 | 3.12 | -0.82 | 2.23 | 0.22 | 0.65 | 0.91 | 6.93 |
| twoline | 6 | 20 | 11 | 6.23 | 4.79 | 1.08 | 3.94 | 0.40 | 0.60 | 0.75 | 9.81 |
| twoline | 12 | 14 | 9 | 7.95 | 6.30 | 6.30 | 5.26 | 0.36 | 0.71 | 0.79 | 17.00 |
| lin12 | 3 | 23 | 12 | 4.02 | 3.25 | -0.70 | 2.38 | 0.43 | 0.78 | 0.96 | 11.49 |
| lin12 | 6 | 20 | 11 | 6.17 | 4.58 | 1.50 | 3.84 | 0.50 | 0.70 | 0.85 | 15.13 |
| lin12 | 12 | 14 | 9 | 7.89 | 6.16 | 6.16 | 5.04 | 0.43 | 0.71 | 0.93 | 23.05 |
| pw | 3 | 23 | 12 | 4.55 | 3.44 | -0.62 | 2.52 | 0.26 | 0.61 | 0.91 | 6.69 |
| pw | 6 | 20 | 11 | 6.98 | 5.09 | 1.58 | 4.02 | 0.40 | 0.60 | 0.70 | 7.64 |
| pw | 12 | 14 | 9 | 9.06 | 7.87 | 7.87 | 6.14 | 0.07 | 0.29 | 0.71 | 8.51 |
| llt | 3 | 23 | 12 | 4.12 | 2.97 | -0.02 | 2.29 | 0.39 | 0.61 | 0.78 | 5.97 |
| llt | 6 | 20 | 11 | 6.54 | 4.90 | 1.69 | 3.92 | 0.30 | 0.50 | 0.70 | 6.82 |
| llt | 12 | 14 | 9 | 8.82 | 7.59 | 7.59 | 6.22 | 0.14 | 0.36 | 0.43 | 7.25 |
| gp | 3 | 23 | 12 | 3.90 | 2.90 | 1.39 | 2.21 | 0.30 | 0.61 | 0.78 | 5.52 |
| gp | 6 | 20 | 11 | 5.66 | 4.02 | 3.44 | 3.41 | 0.40 | 0.55 | 0.70 | 6.20 |
| gp | 12 | 14 | 9 | 9.61 | 8.40 | 8.40 | 7.07 | 0.00 | 0.21 | 0.36 | 6.52 |
| logistic | 3 | 23 | 12 | 3.69 | 2.71 | 0.10 | 2.13 | 0.48 | 0.74 | 0.83 | 8.62 |
| logistic | 6 | 20 | 11 | 6.16 | 4.58 | 2.51 | 3.83 | 0.55 | 0.65 | 0.70 | 12.27 |
| logistic | 12 | 14 | 9 | 10.47 | 7.83 | 7.83 | 6.32 | 0.43 | 0.71 | 0.79 | 22.65 |
| logistic_cap | 3 | 23 | 12 | 4.17 | 3.05 | 1.75 | 2.36 | 0.48 | 0.74 | 0.87 | 7.66 |
| logistic_cap | 6 | 20 | 11 | 7.05 | 5.21 | 4.49 | 4.57 | 0.45 | 0.55 | 0.65 | 10.12 |
| logistic_cap | 12 | 14 | 9 | 12.23 | 10.13 | 10.13 | 9.02 | 0.29 | 0.43 | 0.43 | 17.38 |
| record | 3 | 23 | 12 | 5.08 | 4.00 | 3.59 | 2.65 | 0.70 | 0.91 | 0.96 | 12.68 |
| record | 6 | 20 | 11 | 6.48 | 4.90 | 4.36 | 3.79 | 0.55 | 0.90 | 1.00 | 20.37 |
| record | 12 | 14 | 9 | 9.60 | 8.79 | 8.79 | 5.45 | 0.43 | 1.00 | 1.00 | 32.02 |
| loss | 3 | 23 | 12 | 4.22 | 3.03 | 2.04 | 2.36 | 0.56 | 0.83 | 0.87 | 9.39 |
| loss | 6 | 20 | 11 | 6.43 | 4.67 | 4.25 | 4.03 | 0.50 | 0.70 | 0.75 | 11.93 |
| loss | 12 | 14 | 9 | 9.73 | 8.25 | 8.25 | 6.70 | 0.36 | 0.50 | 0.79 | 19.57 |
| regime | 3 | 23 | 12 | 4.45 | 3.39 | -0.71 | 2.47 | 0.26 | 0.61 | 0.91 | 6.88 |
| regime | 6 | 20 | 11 | 6.59 | 4.85 | 1.31 | 3.76 | 0.40 | 0.60 | 0.70 | 8.65 |
| regime | 12 | 14 | 9 | 8.31 | 6.95 | 6.95 | 4.69 | 0.43 | 0.71 | 0.79 | 13.12 |
| ens | 3 | 23 | 12 | 3.57 | 2.46 | 0.52 | 2.05 | 0.61 | 0.87 | 0.96 | 9.97 |
| ens | 6 | 20 | 11 | 5.83 | 4.28 | 2.71 | 3.49 | 0.55 | 0.70 | 0.85 | 12.60 |
| ens | 12 | 14 | 9 | 9.17 | 7.89 | 7.89 | 5.74 | 0.21 | 0.57 | 1.00 | 16.91 |
| stack | 3 | 23 | 12 | 3.87 | 2.88 | -0.02 | 2.18 | 0.48 | 0.78 | 0.87 | 8.71 |
| stack | 6 | 20 | 11 | 6.05 | 4.48 | 2.25 | 3.67 | 0.40 | 0.70 | 0.70 | 10.74 |
| stack | 12 | 14 | 9 | 9.01 | 7.79 | 7.79 | 6.08 | 0.21 | 0.50 | 0.71 | 13.59 |
| structural_dates_given | 3 | 23 | 12 | 3.18 | 2.36 | 1.67 | 1.82 | 0.52 | 0.83 | 0.91 | 7.45 |
| structural_dates_given | 6 | 20 | 11 | 5.43 | 3.94 | 3.43 | 3.28 | 0.40 | 0.70 | 0.90 | 11.53 |
| structural_dates_given | 12 | 14 | 9 | 10.07 | 8.96 | 8.96 | 6.68 | 0.07 | 0.43 | 0.86 | 15.12 |
| structural_cadence | 3 | 23 | 12 | 3.92 | 3.07 | 2.71 | 2.20 | 0.48 | 0.74 | 0.91 | 7.23 |
| structural_cadence | 6 | 20 | 11 | 6.37 | 4.76 | 4.39 | 3.88 | 0.40 | 0.65 | 0.85 | 12.28 |
| structural_cadence | 12 | 14 | 9 | 11.48 | 10.21 | 10.21 | 7.76 | 0.00 | 0.43 | 0.86 | 15.12 |

Primary metric (mean CRPS, equal weight per horizon): regime 3.64, lin12 3.75, ens 3.76, twoline 3.81, structural_dates_given 3.93, record 3.96, stack 3.98, logistic 4.09, llt 4.14, pw 4.23, gp 4.23, loss 4.37, structural_cadence 4.61, logistic_cap 5.32, naive 11.25.

#### Backtest: OpenAI series in the same figure (secondary test bed, not used for selection)

| Model | h (months) | n | Distinct targets | RMSE | MAE | Bias (actual - median) | CRPS | Cov 50% | Cov 80% | Cov 95% | Mean 80% width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| naive | 3 | 23 | 9 | 5.10 | 4.30 | 4.11 | 3.83 | 0.00 | 0.00 | 0.17 | 1.75 |
| naive | 6 | 20 | 8 | 8.34 | 7.57 | 7.57 | 6.68 | 0.00 | 0.10 | 0.15 | 3.11 |
| naive | 12 | 14 | 7 | 14.83 | 14.44 | 14.44 | 12.86 | 0.00 | 0.00 | 0.00 | 5.31 |
| twoline | 3 | 23 | 9 | 4.81 | 3.96 | -2.49 | 3.03 | 0.17 | 0.39 | 0.74 | 6.12 |
| twoline | 6 | 20 | 8 | 6.96 | 5.58 | -3.27 | 4.38 | 0.30 | 0.40 | 0.80 | 9.83 |
| twoline | 12 | 14 | 7 | 11.36 | 10.40 | -7.79 | 7.48 | 0.07 | 0.43 | 0.93 | 20.38 |
| lin12 | 3 | 23 | 9 | 5.04 | 4.21 | -2.26 | 2.99 | 0.22 | 0.61 | 0.87 | 11.25 |
| lin12 | 6 | 20 | 8 | 7.30 | 6.10 | -2.94 | 4.49 | 0.25 | 0.60 | 0.85 | 15.73 |
| lin12 | 12 | 14 | 7 | 11.18 | 10.04 | -7.13 | 7.19 | 0.29 | 0.64 | 0.93 | 27.72 |
| pw | 3 | 23 | 9 | 5.40 | 4.65 | -1.96 | 3.34 | 0.30 | 0.61 | 0.83 | 8.63 |
| pw | 6 | 20 | 8 | 6.98 | 5.92 | -2.41 | 4.46 | 0.25 | 0.65 | 0.80 | 10.72 |
| pw | 12 | 14 | 7 | 8.67 | 6.95 | -4.07 | 5.59 | 0.50 | 0.64 | 0.71 | 14.68 |
| llt | 3 | 23 | 9 | 4.89 | 3.87 | -2.29 | 2.81 | 0.35 | 0.61 | 0.91 | 9.48 |
| llt | 6 | 20 | 8 | 7.60 | 6.12 | -3.02 | 4.32 | 0.50 | 0.70 | 0.90 | 16.48 |
| llt | 12 | 14 | 7 | 14.28 | 12.45 | -6.07 | 7.96 | 0.21 | 0.71 | 1.00 | 33.15 |
| gp | 3 | 23 | 9 | 3.70 | 3.00 | -0.66 | 2.18 | 0.39 | 0.52 | 0.87 | 6.76 |
| gp | 6 | 20 | 8 | 5.09 | 4.17 | 0.16 | 2.98 | 0.45 | 0.70 | 0.90 | 11.33 |
| gp | 12 | 14 | 7 | 6.12 | 5.52 | 2.02 | 3.72 | 0.50 | 0.86 | 1.00 | 19.40 |
| logistic | 3 | 23 | 9 | 7.69 | 6.04 | -0.29 | 4.47 | 0.04 | 0.22 | 0.52 | 6.57 |
| logistic | 6 | 20 | 8 | 14.86 | 11.07 | -1.17 | 8.12 | 0.10 | 0.20 | 0.35 | 11.61 |
| logistic | 12 | 14 | 7 | 38.15 | 26.93 | -11.70 | 16.89 | 0.14 | 0.29 | 0.57 | 35.85 |
| logistic_cap | 3 | 23 | 9 | 5.28 | 4.65 | 1.04 | 3.39 | 0.04 | 0.35 | 0.65 | 5.91 |
| logistic_cap | 6 | 20 | 8 | 7.94 | 7.12 | 2.63 | 5.50 | 0.10 | 0.25 | 0.55 | 8.29 |
| logistic_cap | 12 | 14 | 7 | 11.61 | 10.08 | 4.81 | 7.68 | 0.36 | 0.57 | 0.71 | 14.24 |
| record | 3 | 23 | 9 | 4.44 | 3.57 | 2.38 | 2.33 | 0.78 | 0.83 | 1.00 | 12.40 |
| record | 6 | 20 | 8 | 4.33 | 3.25 | 1.56 | 2.88 | 0.85 | 0.90 | 1.00 | 20.95 |
| record | 12 | 14 | 7 | 4.46 | 3.64 | 1.29 | 3.67 | 1.00 | 1.00 | 1.00 | 33.51 |
| loss | 3 | 23 | 9 | 3.35 | 2.67 | 0.80 | 2.01 | 0.70 | 0.91 | 1.00 | 10.12 |
| loss | 6 | 20 | 8 | 4.77 | 3.88 | 1.94 | 2.90 | 0.55 | 0.95 | 1.00 | 14.22 |
| loss | 12 | 14 | 7 | 8.56 | 6.56 | 5.00 | 4.69 | 0.64 | 0.93 | 1.00 | 23.88 |
| regime | 3 | 23 | 9 | 5.27 | 4.56 | -2.01 | 3.25 | 0.30 | 0.61 | 0.83 | 8.94 |
| regime | 6 | 20 | 8 | 6.67 | 5.59 | -2.51 | 4.14 | 0.25 | 0.65 | 0.80 | 12.27 |
| regime | 12 | 14 | 7 | 7.97 | 6.03 | -4.16 | 4.58 | 0.57 | 0.71 | 0.71 | 24.18 |
| ens | 3 | 23 | 9 | 3.61 | 3.00 | -0.77 | 2.17 | 0.56 | 0.87 | 1.00 | 12.38 |
| ens | 6 | 20 | 8 | 5.03 | 4.43 | -0.63 | 3.09 | 0.65 | 1.00 | 1.00 | 20.09 |
| ens | 12 | 14 | 7 | 5.98 | 5.61 | -1.07 | 4.43 | 1.00 | 1.00 | 1.00 | 37.84 |
| stack | 3 | 23 | 9 | 4.50 | 3.88 | -2.00 | 2.59 | 0.48 | 0.74 | 0.87 | 11.59 |
| stack | 6 | 20 | 8 | 5.99 | 5.26 | -2.48 | 3.50 | 0.50 | 0.95 | 1.00 | 18.44 |
| stack | 12 | 14 | 7 | 7.17 | 6.18 | -4.17 | 4.65 | 0.79 | 0.93 | 1.00 | 36.51 |

Primary metric (mean CRPS, equal weight per horizon): gp 2.96, record 2.96, loss 3.20, ens 3.23, stack 3.58, regime 3.99, pw 4.46, lin12 4.89, twoline 4.96, llt 5.03, logistic_cap 5.52, naive 7.79, logistic 9.82.

#### Selection (internal): chosen `ens`; default `ens` primary 4.545

| Candidate | Primary | vs ens (relative) | Paired CRPS diff (pooled) | 90% lo | 90% hi | Qualifies (>=10% and interval < 0) |
|---|---|---|---|---|---|---|
| regime | 4.168 | -0.083 | -0.376 | -0.727 | -0.016 | no |
| lin12 | 4.239 | -0.067 | -0.306 | -0.670 | -0.064 | no |
| twoline | 4.276 | -0.059 | -0.268 | -0.567 | 0.013 | no |
| record | 4.718 | 0.038 | 0.173 | -1.407 | 0.835 | no |
| pw | 4.892 | 0.076 | 0.347 | 0.154 | 0.861 | no |
| logistic | 5.023 | 0.105 | 0.479 | -0.117 | 1.404 | no |
| llt | 5.151 | 0.133 | 0.606 | 0.176 | 1.497 | no |
| gp | 5.379 | 0.184 | 0.835 | 0.470 | 1.261 | no |
| loss | 5.390 | 0.186 | 0.845 | 0.321 | 1.493 | no |
| naive | 12.540 | 1.759 | 7.995 | 7.270 | 8.735 | no |

#### Selection (released): chosen `ens`; default `ens` primary 3.761

| Candidate | Primary | vs ens (relative) | Paired CRPS diff (pooled) | 90% lo | 90% hi | Qualifies (>=10% and interval < 0) |
|---|---|---|---|---|---|---|
| regime | 3.640 | -0.032 | -0.120 | -0.617 | 0.298 | no |
| lin12 | 3.753 | -0.002 | -0.008 | -0.372 | 0.135 | no |
| twoline | 3.809 | 0.013 | 0.048 | -0.202 | 0.203 | no |
| record | 3.963 | 0.054 | 0.202 | -1.160 | 0.797 | no |
| logistic | 4.093 | 0.088 | 0.332 | -0.098 | 1.046 | no |
| llt | 4.145 | 0.102 | 0.385 | 0.071 | 0.909 | no |
| pw | 4.226 | 0.124 | 0.465 | 0.010 | 1.039 | no |
| gp | 4.229 | 0.125 | 0.469 | 0.234 | 0.786 | no |
| loss | 4.365 | 0.161 | 0.605 | 0.388 | 0.976 | no |
| naive | 11.246 | 1.990 | 7.485 | 6.820 | 8.365 | no |

#### Paired CRPS differences (candidate - reference), moving-block bootstrap over origins, 90% intervals

Internal frontier:

| Model | Reference | h | Mean diff | 90% lo | 90% hi | n | Share of folds model better |
|---|---|---|---|---|---|---|---|
| ens | twoline | 3 | 0.007 | -0.391 | 0.369 | 23.000 | 0.522 |
| ens | twoline | 6 | 0.154 | -0.467 | 0.469 | 20.000 | 0.450 |
| ens | twoline | 12 | 0.643 | 0.643 | 0.999 | 14.000 | 0.286 |
| ens | twoline | pooled | 0.268 | -0.014 | 0.593 | - | - |
| lin12 | ens | 3 | -0.010 | -0.344 | 0.374 | 23.000 | 0.348 |
| lin12 | ens | 6 | 0.013 | -0.243 | 0.441 | 20.000 | 0.450 |
| lin12 | ens | 12 | -0.920 | -1.121 | -0.920 | 14.000 | 0.643 |
| lin12 | ens | pooled | -0.306 | -0.647 | -0.051 | - | - |
| lin12 | twoline | 3 | -0.003 | -0.302 | 0.228 | 23.000 | 0.391 |
| lin12 | twoline | 6 | 0.167 | -0.239 | 0.343 | 20.000 | 0.200 |
| lin12 | twoline | 12 | -0.276 | -0.318 | -0.087 | 14.000 | 0.500 |
| lin12 | twoline | pooled | -0.038 | -0.290 | 0.106 | - | - |
| loss | ens | 3 | 0.478 | -0.025 | 0.996 | 23.000 | 0.348 |
| loss | ens | 6 | 1.333 | 0.110 | 1.937 | 20.000 | 0.150 |
| loss | ens | 12 | 0.725 | 0.506 | 0.725 | 14.000 | 0.143 |
| loss | ens | pooled | 0.845 | 0.319 | 1.482 | - | - |
| loss | twoline | 3 | 0.485 | -0.389 | 1.298 | 23.000 | 0.435 |
| loss | twoline | 6 | 1.487 | -0.334 | 2.403 | 20.000 | 0.300 |
| loss | twoline | 12 | 1.368 | 1.274 | 1.613 | 14.000 | 0.143 |
| loss | twoline | pooled | 1.113 | 0.362 | 1.957 | - | - |
| pw | ens | 3 | 0.178 | -0.349 | 1.088 | 23.000 | 0.609 |
| pw | ens | 6 | 0.114 | -0.307 | 0.263 | 20.000 | 0.700 |
| pw | ens | 12 | 0.751 | 0.618 | 0.792 | 14.000 | 0.143 |
| pw | ens | pooled | 0.347 | 0.148 | 0.844 | - | - |
| pw | twoline | 3 | 0.184 | -0.446 | 1.007 | 23.000 | 0.522 |
| pw | twoline | 6 | 0.268 | -0.717 | 0.673 | 20.000 | 0.450 |
| pw | twoline | 12 | 1.394 | 1.379 | 1.657 | 14.000 | 0.214 |
| pw | twoline | pooled | 0.616 | 0.171 | 1.366 | - | - |
| record | ens | 3 | 0.547 | -0.006 | 1.125 | 23.000 | 0.348 |
| record | ens | 6 | 0.404 | -0.752 | 1.174 | 20.000 | 0.300 |
| record | ens | 12 | -0.431 | -0.431 | 0.838 | 14.000 | 0.571 |
| record | ens | pooled | 0.173 | -1.387 | 0.783 | - | - |
| record | twoline | 3 | 0.554 | -0.091 | 1.143 | 23.000 | 0.435 |
| record | twoline | 6 | 0.558 | -0.667 | 0.957 | 20.000 | 0.300 |
| record | twoline | 12 | 0.212 | 0.212 | 1.837 | 14.000 | 0.286 |
| record | twoline | pooled | 0.441 | -1.245 | 1.055 | - | - |
| regime | ens | 3 | 0.173 | -0.337 | 1.046 | 23.000 | 0.696 |
| regime | ens | 6 | -0.093 | -0.452 | -0.030 | 20.000 | 0.750 |
| regime | ens | 12 | -1.209 | -1.286 | -0.985 | 14.000 | 1.000 |
| regime | ens | pooled | -0.376 | -0.715 | -0.004 | - | - |
| regime | twoline | 3 | 0.180 | -0.412 | 0.969 | 23.000 | 0.565 |
| regime | twoline | 6 | 0.062 | -0.702 | 0.287 | 20.000 | 0.650 |
| regime | twoline | 12 | -0.566 | -0.582 | -0.046 | 14.000 | 0.571 |
| regime | twoline | pooled | -0.108 | -0.664 | 0.507 | - | - |
| stack | ens | 3 | 0.204 | -0.207 | 0.921 | 23.000 | 0.609 |
| stack | ens | 6 | 0.195 | -0.080 | 0.274 | 20.000 | 0.450 |
| stack | ens | 12 | 0.390 | 0.270 | 0.390 | 14.000 | 0.214 |
| stack | ens | pooled | 0.263 | 0.077 | 0.638 | - | - |
| stack | twoline | 3 | 0.211 | -0.354 | 0.864 | 23.000 | 0.391 |
| stack | twoline | 6 | 0.349 | -0.455 | 0.686 | 20.000 | 0.400 |
| stack | twoline | 12 | 1.033 | 1.012 | 1.268 | 14.000 | 0.214 |
| stack | twoline | pooled | 0.531 | 0.100 | 1.119 | - | - |
| twoline | ens | 3 | -0.007 | -0.369 | 0.391 | 23.000 | 0.478 |
| twoline | ens | 6 | -0.154 | -0.469 | 0.467 | 20.000 | 0.550 |
| twoline | ens | 12 | -0.643 | -0.999 | -0.643 | 14.000 | 0.714 |
| twoline | ens | pooled | -0.268 | -0.593 | 0.014 | - | - |

Released frontier, structural coupling vs the released-only ensemble:

| Model | Reference | h | Mean diff | 90% lo | 90% hi | n | Share better |
|---|---|---|---|---|---|---|---|
| structural_dates_given | ens | 3 | -0.234 | -0.645 | 0.301 | 23.000 | 0.522 |
| structural_dates_given | ens | 6 | -0.210 | -0.669 | 0.521 | 20.000 | 0.500 |
| structural_dates_given | ens | 12 | 0.945 | 0.748 | 1.064 | 14.000 | 0.143 |
| structural_dates_given | ens | pooled | 0.167 | -0.265 | 0.568 | - | - |
| structural_cadence | ens | 3 | 0.147 | -0.351 | 0.767 | 23.000 | 0.391 |
| structural_cadence | ens | 6 | 0.385 | 0.056 | 1.410 | 20.000 | 0.350 |
| structural_cadence | ens | 12 | 2.022 | 1.787 | 2.043 | 14.000 | 0.000 |
| structural_cadence | ens | pooled | 0.851 | 0.227 | 1.584 | - | - |

#### Calibration of the selected model (internal frontier)

| h | n | 80% cov raw | Trigger fires | k (coverage target, v1) | CRPS raw | CRPS with coverage k | k (CRPS-optimal, v2) | CRPS with v2 k | 80% cov with v2 k | v2 k fitted on first half | CRPS 2nd half raw | CRPS 2nd half with first-half k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 23 | 0.78 | no | 1.22 | 2.44 | 2.46 | 1.00 | 2.44 | 0.78 | 1.00 | 3.40 | 3.40 |
| 6 | 20 | 0.70 | no | 1.59 | 3.52 | 3.70 | 1.00 | 3.52 | 0.70 | 1.00 | 5.75 | 5.75 |
| 12 | 14 | 0.36 | yes | 3.75 | 7.67 | 7.42 | 2.35 | 7.17 | 0.79 | 1.15 | 11.38 | 11.12 |

Applied factors by horizon (months: k): {3: 1.0, 6: 1.0, 12: 2.35}; in-sample 80% coverage after them: {3: 0.78, 6: 0.7, 12: 0.79} (in-sample by construction; the split-half columns are the out-of-sample check). Between tested horizons k is interpolated linearly in the horizon, 1 at zero, held at the 12-month value beyond.

#### Next-release backtest (release date given; information = models internally dated before the origin, never the target)

| Lead (months) | Method | n | Targets | RMSE | MAE | Bias | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | structural_median | 13 | 13 | 2.91 | 2.35 | 0.26 | - | - | - | - |
| 1 | twoline | 13 | 13 | 3.76 | 2.72 | 0.03 | - | - | - | - |
| 1 | prev_family | 13 | 13 | 8.07 | 6.76 | 6.13 | - | - | - | - |
| 1 | released_frontier | 13 | 13 | 4.34 | 3.94 | 2.75 | - | - | - | - |
| 1 | internal_known | 13 | 13 | 3.97 | 3.58 | 2.02 | - | - | - | - |
| 1 | structural (CRPS, coverage) | 13 | 13 | - | - | - | 1.86 | 0.46 | 0.85 | 0.85 |
| 3 | structural_median | 12 | 12 | 3.20 | 2.52 | 0.92 | - | - | - | - |
| 3 | twoline | 12 | 12 | 5.53 | 4.61 | 0.93 | - | - | - | - |
| 3 | prev_family | 12 | 12 | 12.01 | 11.25 | 11.25 | - | - | - | - |
| 3 | released_frontier | 12 | 12 | 7.46 | 6.94 | 6.76 | - | - | - | - |
| 3 | internal_known | 12 | 12 | 6.33 | 5.72 | 5.54 | - | - | - | - |
| 3 | structural (CRPS, coverage) | 12 | 12 | - | - | - | 2.03 | 0.58 | 0.75 | 0.92 |

Every fold:

| Target | Lead | Actual | Structural median | 80% width | In 80% | Previous in family | Two-line | Released frontier |
|---|---|---|---|---|---|---|---|---|
| 3.7 Sonnet | 1 | 140.50 | 137.19 | 8.37 | 1.00 | 132.90 | 137.51 | 132.90 |
| 3.7 Sonnet | 3 | 140.50 | 137.45 | 8.86 | 1.00 | 132.90 | 137.51 | 132.90 |
| Opus 4 | 1 | 143.50 | 142.45 | 6.19 | 1.00 | 124.20 | 142.96 | 140.50 |
| Opus 4 | 3 | 143.50 | 142.65 | 6.34 | 1.00 | 124.20 | 140.66 | 132.90 |
| Opus 4.1 (no thinking) | 1 | 139.40 | 145.93 | 5.89 | 0.00 | 143.50 | 147.32 | 143.50 |
| Opus 4.1 (no thinking) | 3 | 139.40 | 145.68 | 9.98 | 0.00 | 124.20 | 146.13 | 140.50 |
| Sonnet 4.5 | 1 | 148.00 | 147.87 | 7.85 | 1.00 | 140.50 | 151.56 | 143.50 |
| Sonnet 4.5 | 3 | 148.00 | 148.27 | 8.20 | 1.00 | 140.50 | 151.56 | 143.50 |
| Opus 4.5 | 1 | 151.80 | 149.68 | 4.49 | 1.00 | 139.40 | 143.24 | 148.00 |
| Opus 4.5 | 3 | 151.80 | 150.56 | 9.99 | 1.00 | 139.40 | 145.06 | 143.50 |
| Opus 4.6 | 1 | 157.60 | 153.48 | 4.10 | 0.00 | 151.80 | 154.71 | 151.80 |
| Opus 4.6 | 3 | 157.60 | 152.38 | 6.79 | 0.00 | 139.40 | 145.76 | 148.00 |
| Opus 4.7 | 1 | 161.10 | 159.07 | 5.63 | 1.00 | 157.60 | 161.33 | 157.60 |
| Opus 4.7 | 3 | 161.10 | 156.31 | 5.91 | 0.00 | 151.80 | 157.49 | 151.80 |
| Opus 4.8 | 1 | 164.40 | 168.34 | 11.45 | 1.00 | 161.10 | 164.16 | 168.00 |
| Opus 4.8 | 3 | 164.40 | 161.03 | 7.88 | 1.00 | 157.60 | 163.57 | 157.60 |
| Fable 5 | 1 | 169.90 | 169.29 | 12.10 | 1.00 | 168.00 | 172.58 | 168.00 |
| Opus 5 | 1 | 170.70 | 171.39 | 10.81 | 1.00 | 164.40 | 169.75 | 169.90 |
| Opus 5 | 3 | 170.70 | 173.45 | 15.48 | 1.00 | 161.10 | 168.30 | 168.00 |
| Fable 5.1 | 1 | 174.60 | 172.06 | 10.09 | 1.00 | 169.90 | 176.95 | 170.70 |
| Fable 5.1 | 3 | 174.60 | 174.04 | 13.03 | 1.00 | 168.00 | 183.04 | 168.00 |
| Opus 5.5 | 1 | 177.40 | 176.36 | 8.21 | 1.00 | 170.70 | 175.73 | 170.70 |
| Opus 5.5 | 3 | 177.40 | 175.85 | 14.41 | 1.00 | 164.40 | 175.37 | 169.90 |
| Fable 5.2 | 1 | 179.40 | 181.80 | 7.65 | 1.00 | 174.60 | 180.13 | 177.40 |
| Fable 5.2 | 3 | 179.40 | 179.67 | 10.56 | 1.00 | 169.90 | 182.74 | 170.70 |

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
| 2027-06-30 | 204.6 | 199.9 | 209.0 | 194.9 | 213.3 | 190.1 | 219.9 | no |
| 2027-09-30 | 212.6 | 203.2 | 221.3 | 195.6 | 231.8 | 190.5 | 246.1 | no |
| 2027-12-31 | 220.5 | 205.9 | 233.8 | 195.9 | 254.0 | 190.7 | 276.5 | yes |
| 2028-06-30 | 235.7 | 213.1 | 253.8 | 199.0 | 291.1 | 191.0 | 325.0 | yes |
| 2028-12-31 | 250.8 | 220.0 | 274.7 | 201.9 | 331.6 | 192.4 | 381.0 | yes |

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
| 2026-12-31 | 185.5 | 179.4 | 186.3 | 179.4 | 186.3 | 179.4 | 189.6 | no |
| 2027-03-31 | 191.3 | 187.3 | 194.7 | 186.3 | 197.5 | 185.3 | 201.1 | no |
| 2027-06-30 | 200.1 | 196.1 | 203.9 | 192.0 | 207.6 | 187.8 | 213.2 | no |
| 2027-09-30 | 207.7 | 200.9 | 214.8 | 194.9 | 223.2 | 190.1 | 235.5 | no |
| 2027-12-31 | 215.7 | 204.0 | 227.9 | 195.6 | 244.3 | 190.6 | 265.3 | yes |
| 2028-06-30 | 231.5 | 210.8 | 248.7 | 197.9 | 281.7 | 190.9 | 313.7 | yes |
| 2028-12-31 | 246.6 | 217.9 | 269.5 | 201.0 | 321.6 | 192.1 | 368.6 | yes |

Gap I - R:

| Date | Median | 50% lo | 50% hi | 80% lo | 80% hi | 95% lo | 95% hi | Beyond tested |
|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | 4.6 | 1.9 | 8.0 | 0.4 | 10.9 | 0.0 | 13.4 | no |
| 2027-03-31 | 4.2 | 2.1 | 7.0 | 0.9 | 10.5 | 0.0 | 14.7 | no |
| 2027-06-30 | 3.7 | 1.8 | 6.2 | 0.6 | 9.1 | 0.0 | 13.2 | no |
| 2027-09-30 | 3.2 | 0.9 | 6.7 | 0.0 | 11.2 | 0.0 | 18.5 | no |
| 2027-12-31 | 2.7 | 0.5 | 6.3 | 0.0 | 11.3 | 0.0 | 20.4 | yes |
| 2028-06-30 | 2.7 | 0.5 | 5.9 | 0.0 | 10.2 | -0.0 | 19.0 | yes |
| 2028-12-31 | 2.8 | 0.3 | 6.1 | 0.0 | 10.6 | -0.0 | 19.4 | yes |

Next release per family:

| Family | Median | 50% lo | 50% hi | 80% lo | 80% hi | 95% lo | 95% hi | Median date | P(by 2026-12-31) | P(>= Nov internal 186.3) | P(> released frontier 179.4) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| opus | 186.22 | 184.93 | 186.30 | 181.78 | 190.42 | 178.91 | 195.89 | 2026-12-27 | 0.54 | 0.48 | 0.96 |
| opus_overlay | 186.30 | 185.10 | 186.88 | 181.90 | 191.79 | 179.01 | 197.46 | 2027-01-10 | 0.40 | 0.51 | 0.97 |
| sonnet | 185.81 | 183.64 | 186.30 | 178.61 | 191.73 | 172.24 | 198.02 | 2027-01-11 | 0.40 | 0.41 | 0.89 |
| fable | 186.30 | 185.36 | 189.59 | 182.74 | 194.44 | 179.32 | 201.24 | 2027-02-01 | 0.15 | 0.58 | 0.97 |
| haiku | 192.02 | 183.88 | 202.54 | 178.18 | 215.51 | 172.81 | 236.94 | 2027-07-11 | 0.03 | 0.68 | 0.87 |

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
| logistic_cap | 186.3 | 190.1 | 194.4 | 200.7 |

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
| 0.00 | 186.30 | 189.49 |
| 0.50 | 186.22 | 186.30 |
| 1.00 | 185.82 | 185.84 |
<!-- END GENERATED -->
