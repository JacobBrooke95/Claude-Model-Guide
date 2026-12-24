# Capability model: methods

Model version `cap-v2.5`, as of 2026-12-24. Every number here is written by `python3 capability/run.py` from `capability/output/capability_forecast.json`; do not edit by hand.

**cap-v2.5 (2026-12-24)** makes four changes to cap-v2.4: the bridged half of the next-model forecast learns the predecessor's public ECI; the slowdown scenario is checked after its phase-in, not over calendar 2027; the hub, Artificial Analysis and Vals scores are refreshed; and the frozen frontier predictions follow their own grading rule. Section 17 has the pre-registration, the backtest and what moved; cap-v2.4's output is archived at `history/capability_forecast_v2.4_superseded.json`.

**cap-v2.4 (2026-12-23)** was cap-v2.3's method, unchanged, on new inputs: Epoch's index refitted with 36 more models (Opus 5.6 and Sonnet 5.6 among them), that day's release forecast and aeci-v3.2.

**cap-v2.3 (2026-12-06)** replaced cap-v2.2's AECI layer with aeci-v3.1 (`capability/aeci/`, read as an input) and brought Anthropic's internal-model evidence into the public-ECI forecast through a bridge (leave-one-out-checked in range, extrapolated above 179.4). What changed and why is in section 16; cap-v2.2's output is archived at `history/capability_forecast_v2.2_superseded.json` and its predictions are still graded.

**v1 was withdrawn.** An independent adversarial review of cap-v1.0 (`research/04-adversarial-review-v1.md`) found two blockers and eight major problems: the headline backtest left out its worst fold and compared against weak baselines; several benchmark predictions contradicted scores already observed; and the long-range band was an untested prior. v1's output is kept, unedited, at `history/capability_forecast_v1.0_withdrawn.json`, and its predictions stay on file marked withdrawn. Section 14 lists each finding and what changed.

## 1. What is forecast, and how far to trust each part

| Output | Status |
|---|---|
| Public ECI of the next Opus, Sonnet, Fable/Mythos (1-3 months out) | Trend component tested on all past releases (about 2.5-3 ECI points RMSE; no better than a two-line baseline, its core); the internal-model component (section 16) has no real-time test |
| Public ECI of the next Haiku (about 7 months out) | Outside anything tested |
| Benchmark scores of the next models | Anchored on each family's last score; thinly tested (none to 30 folds per benchmark) |
| AECI (the AECI view) | Not forecast here: aeci-v3.2's numbers, read as an input (its README and METHODS) |
| Frontier to 2027-09-30 | The uncorrected code was backtested at this horizon and under-predicted; the published, corrected configuration is tested only to six months |
| Frontier beyond that, to 2030 | Scenario projection driven by stated priors |

**Primary scale.** Public ECI is the modelling scale of cap-v2.5 (292 models, four years, posterior draws, refittable inputs). AECI numbers are aeci-v3.2's, on the single fit in Anthropic's 4 December 2026 post; cap-v2.5 issues none.

## 2. Data

`build_data.py` writes the canonical tables under `capability/data/` and logs every rename, date conflict, merge and dropped row in `build_log.csv` (v2: every non-exact name match is logged, and dated variants of a model no longer merge into a sibling). Nothing is interpolated. Models: 292 with a public ECI plus the Claude releases Epoch does not score. Index values: public ECI with 90% credible intervals and Epoch's 500 joint posterior draws; every AECI value Anthropic has printed, by card. Benchmark scores: one row per benchmark and model in one stated configuration. Release dates for the next models come from `forecast/output/forecast.json`.

## 3. The level process

One process produces the record line for both layers of the model.

- **Fit.** Record-setting releases since Claude 3 Opus. Level now and recent slope are drawn with equal weight from three recent-trend forms: trailing-12-month line, trailing-24-month line, and the last segment of a piecewise line with unknown changepoint. v1's stacking over seven forms is gone: its weights were corner solutions that flipped between forms, and the all-history forms under-predicted in every fold.
- **Uncertainty.** Subsample bootstrap: each replicate keeps the distinct members of a with-replacement resample of models (about 63%) and one of Epoch's 500 joint posterior draws; record sets are recomputed per replicate. Slope draws outside 4-60 (recent) or 4-40 (pre-break) ECI/yr are clipped to the bound; the share is reported.
- **Paths.** From today, pace(t) = kappa x log10(compute growth) + a0 x m(t), with a scenario for m(t) drawn per path (section 10), plus a random walk whose annual sd is the sd of past 12-month frontier gains.
- **Correction.** On the 'hold' and faster scenarios only, beta x g(h) is added to the Anthropic line, with beta pooled across both frontier series and g tapering in from zero and out by 1.5 years (section 7.2).
- **Frontier.** The running maximum held at T is max(leader's own value drawn from Epoch's posterior, line level lagged by the standing record's age + scatter).

Anthropic today: level 173.3 (169.7 to 177.7), recent slope 20.8 (16.8 to 28.9) ECI/yr, pre-break slope 14.6 (12.1 to 17.7), total slope ratio 1.44 (1.03 to 2.09). The total slope ratio above (recent / pre-break, public ECI, Anthropic) is the quantity comparable to METR's 1.9x and the card's 1.88x, which are total-slope ratios on AECI. The algorithmic multiplier m used inside the scenarios is a different quantity (it excludes the compute term) and is larger. All labs: recent slope 17.5 (14.8 to 23.1). Fitted to the other labs' records; 'pre-break' pace is capped at the recent pace, so 'reversion' never means speeding up for this series. No under-prediction correction is applied to it. A sizeable share of its slope draws hit the clipping bounds (reported above).

### Was there a break?

| Series | n | BIC wt linear | hinge | jump | quadratic | Slope before | after | Ratio |
|---|---|---|---|---|---|---|---|---|
| Anthropic, public ECI | 17 | 0.00 | 0.26 | 0.00 | 0.74 | 14.04 | 23.62 | 1.68 |
| All labs, public ECI | 27 | 0.34 | 0.37 | 0.20 | 0.09 | 17.40 | 29.69 | 1.71 |

Anthropic's public-ECI records bend upward. For all labs together the data no longer say: the late-2026 records of other labs (GPT-6.3 Astra, GPT-Ada) lift the hinge form to about the same weight as a straight line, with a break it cannot date. In cap-v2.3 the straight line led and the hinge pointed down. (cap-v2.2 also fitted the Nov 6 AECI fit here; that analysis fed only the removed what-if and is dropped in v2.3: aeci-v3.2 models AECI.) The other labs' line is fitted on non-Anthropic records only; 26% of its slope draws hit the clipping bounds.

## 4. Next model in a family

Next = predecessor + max(line gain, 0.3) x exp(c + s z) + measurement noise. The latent step is positive by construction (0 of 23 historical within-family steps were negative); the published score can still fall below the predecessor through measurement noise alone.

The line gain is the recent slope times the time already elapsed since the predecessor, plus the simulated path from today to the release date (drawn from the release forecaster). c and s are the median and robust sd of log(actual step / line gain) over the 23 past within-family steps: c = 0.009, s = 0.512. Measurement sd 2.06 ECI (Epoch's posterior sd for recent Anthropic models). This is the reviewer's two-line baseline with a distribution around it. Fable and Mythos are one underlying model. They are forecast as one entity, 'fable_mythos': one release-date distribution (the forecaster's Fable distribution), one ability draw, one set of benchmark predictions. Public ECI attaches to the Fable label, AECI to the Mythos label.

Offsets from the record line (pooled across families by empirical Bayes) are used only for the family paths after 2027; the next-model forecast uses the gain model. A 'record line + pooled offset' predictor was tested on all folds and is not better (see variants in the release backtest).

## 5. AECI

cap-v2.5 does not forecast AECI. Its AECI view is aeci-v3.2 (capability/aeci/), read from capability/aeci/output/aeci_forecast.json as an input and graded by capability/aeci/grade.py. Version aeci-v3.2, as of 2026-12-21. Scale: Anthropic's post of 2026-12-04 (Jared Kaplan, 'Measuring model capabilities for pacing the frontier'), Figure 2: one AECI fit for 18 released Claude models and 3 internal models

cap-v2.2 modelled the AECI printed in each model's own card from eight cards (rolling RMSE 3.9; the reviews called it judgement, not a tested forecast) and mapped public ECI onto the November 6 fit. Both were superseded by aeci-v3.1 on 2026-12-06; the code is kept in `capmodel/aeci.py` and not run. cap-v2.2's open own-card predictions stay frozen in `history/predictions_2026-11-16_cap-v2.1.json` and are graded under their original rules (`history/supersessions.json`; section 16.7).

Internal frontier now: 186.3 (Internal model Nov 2026); released frontier 183.6 (Opus 5.6, early version (Model 6); released model not separately valued). aeci-v3.2's caveats, as it states them:

- All values are on the single AECI fit in Anthropic's 4 December 2026 post; later system cards refit the scale, so their numbers are not directly comparable. Today's released value, 183.6, is an early version of Opus 5.6 (Model 6), read off an Anthropic figure (about ±0.2); the released model has no separate value, and Sonnet 5.6 has none.
- In backtests the internal-frontier forecast ran low: by about 1 point at 3 months, 3 at 6 and 10 at 12, the 12-month misses all from one episode (2025–26).
- Released-frontier band: an equal mix of a structural model and a simple trend model; the structural part lost its backtest at 6–12 months and its live form is untested.
- Next-release values are modelled from only 3–5 past offsets. The November internal model (186.3) is no longer counted as a possible release: Anthropic says it has not deployed it publicly and does not plan to.
- Above about 200 the index itself is not well defined; the fan is cut at 200, and anything beyond mid-2027 is a scenario, not a tested forecast.

## 6. Benchmarks

Bounded scores follow p = (score - floor)/(ceiling - floor) = sigmoid(a (ability - D)); the ceiling is estimated (with a bootstrap interval) wherever at least four scores lie above 75% of the nominal range, otherwise the nominal ceiling is kept. Predictions are ANCHORED: the family's own last score, moved along the link by the predicted ability gain (on the logit scale for bounded scores, under a ceiling drawn from its bootstrap and never below the last score), plus step noise estimated from past within-family steps. A benchmark is published only if it is not stale (a model scored in the last six months), not saturated (best score below 90% of the ceiling), not too thin; whether it is graded or only indicative is decided by the admission rule below.

| Benchmark | Link | Models | Ceiling | Estimated | Best observed | Backtest folds | MAE anchored | MAE v1 curve level | MAE previous-in-family | Bias | 80% coverage | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SWE-bench Pro | bounded | 13 | 100.00 | yes | 93.00 | 4 | 6.06 | 5.41 | 10.45 | 3.82 | 0.50 | indicative |
| Terminal-Bench 2.1 | bounded | 10 | 100.00 | yes | 87.60 | 2 | 0.52 | 3.03 | 5.80 | 0.23 | 1.00 | indicative |
| OSWorld | bounded | 18 | 90.10 | yes | 89.90 | 12 | 5.06 | 4.00 | 9.33 | -3.46 | 0.75 | indicative |
| GDPval-AA v2.1 | elo | 100 | - | no | 1866.00 | 20 | 124.14 | 250.07 | 348.81 | 5.57 | 0.90 | no |
| Remote Labor Index | bounded | 22 | 100.00 | no | 52.90 | 3 | 10.43 | 11.23 | 22.63 | 9.29 | 1.00 | indicative |
| ARC-AGI-2 | bounded | 101 | 96.03 | yes | 95.83 | 18 | 10.64 | 12.92 | 24.04 | -1.21 | 0.89 | indicative |
| ARC-AGI-3 | bounded | 9 | 100.00 | no | 86.56 | - | - | - | - | - | - | indicative |
| Humanity's Last Exam (no tools) | bounded | 15 | 100.00 | no | 73.20 | 8 | 3.68 | 4.66 | 15.63 | -0.45 | 1.00 | graded |
| ForecastBench (baseline) | linear | 23 | - | no | 65.90 | 21 | 1.46 | 1.58 | 1.38 | -0.45 | 0.81 | no |
| Vending-Bench 2 | linear | 65 | - | no | 16843.41 | 15 | 3159.92 | 3039.40 | 3034.93 | -1179.43 | 0.80 | no |
| METR 50% time horizon (TH1.1) | loghorizon | 20 | - | no | 718.81 | 9 | 65.76 | 70.88 | 131.10 | 52.66 | 1.00 | no |
| GPQA Diamond | bounded | 207 | 96.99 | yes | 96.84 | 34 | 5.27 | 4.04 | 10.88 | -1.03 | 0.85 | indicative |
| FrontierMath Tiers 1-3 | bounded | 112 | 95.09 | yes | 95.09 | 12 | 5.28 | 5.27 | 17.92 | 4.24 | 0.83 | indicative |
| Terminal-Bench 2.0 | bounded | 33 | 100.00 | yes | 84.72 | 6 | 10.42 | 12.26 | 13.54 | -2.22 | 1.00 | no |
| WebDev Arena | elo | 81 | - | no | 1820.31 | 12 | 58.89 | 52.01 | 93.20 | 17.95 | 0.75 | indicative |
| LMArena text | elo | 107 | - | no | 1538.38 | 30 | 41.52 | 40.55 | 47.84 | -15.23 | 0.77 | indicative |
| AA Intelligence Index v5 | bounded | 36 | 100.00 | no | 64.56 | 3 | 4.25 | 4.39 | 19.51 | 2.94 | 1.00 | indicative |
| Vals Index v2.2 | bounded | 35 | 100.00 | no | 70.06 | - | - | - | - | - | - | indicative |
| AA Intelligence Index v5.1 | bounded | 27 | 100.00 | no | 65.23 | - | - | - | - | - | - | indicative |
| Vals Index v2.3 | bounded | 29 | 100.00 | no | 71.74 | 2 | 7.24 | 4.10 | 1.41 | -7.24 | 1.00 | indicative |

**Admission rule.** A benchmark with a fitted link is dropped if it is stale (no model scored in six months), withdrawn, shows no skill against 'previous in family' on 4 or more folds, or every family is saturated. Otherwise it is GRADED only if it has at least 4 backtest folds, 80% coverage of at least 0.7, |bias| no more than half its RMSE, a resolvable source (a site chart still reporting the family), and an estimated ceiling that does not merely hug the record; every other benchmark is INDICATIVE: shown, not graded. Per family, no number is published if the family's latest score or its predicted median is at or above 90% of the ceiling (a saturation statement is given instead), or if the family's latest model has no score to anchor on.

Why each indicative benchmark is not graded:

- **SWE-bench Pro**: 80% coverage 0.5 (needs 0.7); bias 3.82 is more than half the RMSE 6.14.
- **Terminal-Bench 2.1**: 2 backtest folds (needs 4).
- **OSWorld**: estimated ceiling 90.1 merely hugs the best observed score 89.9.
- **Remote Labor Index**: 3 backtest folds (needs 4).
- **ARC-AGI-2**: estimated ceiling 96.0 merely hugs the best observed score 95.8.
- **ARC-AGI-3**: 0 backtest folds (needs 4).
- **GPQA Diamond**: no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots); estimated ceiling 97.0 merely hugs the best observed score 96.8.
- **FrontierMath Tiers 1-3**: bias 4.24 is more than half the RMSE 7.59; no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots); estimated ceiling 95.1 merely hugs the best observed score 95.1.
- **WebDev Arena**: no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots).
- **LMArena text**: no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots).
- **AA Intelligence Index v5**: 3 backtest folds (needs 4); no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots).
- **Vals Index v2.2**: 0 backtest folds (needs 4); no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots).
- **AA Intelligence Index v5.1**: 0 backtest folds (needs 4); no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots).
- **Vals Index v2.3**: 2 backtest folds (needs 4); no resolvable source (not a site chart; arena ratings and outside indices are read at mixed snapshots).

Not published at all:

- **GDPval-AA v2.1**: withdrawn: the linear Elo link over-extrapolates (the six highest-ECI models sit about 250 Elo below it; the backtest over-predicted in 10 of 12 folds; v2.0's 80% lower bounds exceeded the best score ever recorded).
- **ForecastBench (baseline)**: no skill: anchored MAE 1.46 vs previous-in-family 1.38 on 21 folds.
- **Vending-Bench 2**: no skill: anchored MAE 3159.92 vs previous-in-family 3034.93 on 15 folds.
- **METR 50% time horizon (TH1.1)**: stale: newest scored model was released 2026-04-07 (261 days before 2026-12-24).
- **Terminal-Bench 2.0**: stale: newest scored model was released 2026-04-23 (245 days before 2026-12-24).
- **Terminal-Bench 4.0**: too thin: scores for five Claude models only, all released Sept-Nov 2026.

Saturation statements (published instead of numbers for families at the ceiling):

- SWE-bench Pro is saturating: the best score so far is 93.0 against an estimated ceiling of about 100.0. A family already within a tenth of that ceiling gets no numeric prediction: expect its next model at or just below the ceiling, with differences inside the noise. Families at or above 90%: fable.
- OSWorld is saturating: the best score so far is 89.9 against an estimated ceiling of about 90.1. A family already within a tenth of that ceiling gets no numeric prediction: expect its next model at or just below the ceiling, with differences inside the noise. Families at or above 90%: fable, opus, sonnet.
- ARC-AGI-2 is saturating: the best score so far is 95.8 against an estimated ceiling of about 96.0. A family already within a tenth of that ceiling gets no numeric prediction: expect its next model at or just below the ceiling, with differences inside the noise. Families at or above 90%: fable, opus, sonnet.
- GPQA Diamond is saturating: the best score so far is 96.8 against an estimated ceiling of about 97.0. A family already within a tenth of that ceiling gets no numeric prediction: expect its next model at or just below the ceiling, with differences inside the noise. Families at or above 90%: fable, opus, sonnet.
- FrontierMath Tiers 1-3 is saturating: the best score so far is 95.1 against an estimated ceiling of about 95.1. A family already within a tenth of that ceiling gets no numeric prediction: expect its next model at or just below the ceiling, with differences inside the noise. Families at or above 90%: fable, opus, sonnet.

Pooled over benchmarks, anchored intervals cover 51% / 84% / 96% at nominal 50 / 80 / 95% (211 fold-benchmarks); the 50% intervals are stretched by 1.0; the 80% and 95% factors are 1 (no-op).

## 7. Backtests

### 7.1 Claude releases, all folds

Folds are (Claude release, lead) for leads of 0, 3 and 6 months; origin = release date minus lead; everything is refitted on models released strictly before the origin. ALL folds are reported, including the first release of a family (Fable 5), which the model places on the record line. 'model' is told the release date; 'model_date_unknown' is given only the family's cadence up to the origin and is the relevant test of the live forecasts at leads above zero. A baseline is scored on every fold where it is defined (n is shown per row).

**Day-of (lead 0)**

| Method | n | Bias (actual - predicted) | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|
| Model, date given | 23 | 0.33 | 2.19 | 2.47 | 1.63 | 0.61 | 0.87 | 1.00 |
| Baseline: previous + 12-month Anthropic slope x elapsed (date given) | 23 | 0.21 | 2.21 | 2.53 | - | - | - | - |
| Baseline: previous model in family | 22 | 6.28 | 6.28 | 8.01 | - | - | - | - |
| Baseline: previous + family's mean step | 22 | -0.81 | 4.21 | 5.78 | - | - | - | - |
| Baseline: trailing-12-month all-lab line | 23 | -4.10 | 4.27 | 5.33 | - | - | - | - |
| Baseline: all-history all-lab line | 23 | -1.89 | 3.03 | 3.91 | - | - | - | - |

**3 months ahead**

| Method | n | Bias (actual - predicted) | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|
| Model, date given | 12 | 1.24 | 2.45 | 2.99 | 2.03 | 0.67 | 0.92 | 1.00 |
| **Model, date not given** | 10 | 0.35 | 1.55 | 2.13 | 1.94 | 0.90 | 1.00 | 1.00 |
| Baseline: previous + 12-month Anthropic slope x elapsed (date given) | 12 | 0.99 | 2.41 | 2.82 | - | - | - | - |
| Baseline: same, date not given | 10 | 0.07 | 2.09 | 2.61 | - | - | - | - |
| Baseline: previous model in family | 11 | 9.26 | 9.26 | 10.70 | - | - | - | - |
| Baseline: previous + family's mean step | 11 | 2.31 | 4.84 | 6.28 | - | - | - | - |
| Baseline: trailing-12-month all-lab line | 11 | -5.37 | 5.56 | 6.64 | - | - | - | - |
| Baseline: all-history all-lab line | 12 | -1.33 | 4.36 | 4.87 | - | - | - | - |

**6 months ahead**

| Method | n | Bias (actual - predicted) | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|
| Model, date given | 5 | 1.82 | 2.82 | 3.25 | 2.60 | 0.80 | 1.00 | 1.00 |
| **Model, date not given** | 3 | 5.45 | 5.45 | 5.59 | 3.42 | 0.67 | 1.00 | 1.00 |
| Baseline: previous + 12-month Anthropic slope x elapsed (date given) | 5 | 2.06 | 2.93 | 3.80 | - | - | - | - |
| Baseline: same, date not given | 3 | 5.02 | 5.02 | 5.41 | - | - | - | - |
| Baseline: previous model in family | 4 | 14.79 | 14.79 | 15.55 | - | - | - | - |
| Baseline: previous + family's mean step | 4 | 8.57 | 8.57 | 8.85 | - | - | - | - |
| Baseline: trailing-12-month all-lab line | 5 | -4.82 | 5.95 | 6.89 | - | - | - | - |
| Baseline: all-history all-lab line | 5 | -1.01 | 5.19 | 5.41 | - | - | - | - |

Paired differences in absolute error (model minus baseline; negative = model better), bootstrap 90% interval over folds:

| Lead (yr) | Date | Baseline | n | MAE model | MAE baseline | Difference | 90% low | 90% high | Folds model better |
|---|---|---|---|---|---|---|---|---|---|
| 0.00 | given | prev_plus_slope | 23 | 2.19 | 2.21 | -0.03 | -0.32 | 0.27 | 11 |
| 0.00 | given | prev_in_family | 22 | 2.10 | 6.28 | -4.18 | -5.94 | -2.60 | 19 |
| 0.00 | given | family_mean_step | 22 | 2.10 | 4.21 | -2.11 | -3.53 | -0.80 | 15 |
| 0.00 | given | trailing_12m_linear | 23 | 2.19 | 4.27 | -2.08 | -3.16 | -1.06 | 15 |
| 0.00 | given | all_history_linear | 23 | 2.19 | 3.03 | -0.84 | -1.69 | -0.04 | 14 |
| 0.25 | given | prev_plus_slope | 12 | 2.45 | 2.41 | 0.04 | -0.68 | 0.87 | 7 |
| 0.25 | given | prev_in_family | 11 | 2.34 | 9.26 | -6.92 | -9.67 | -4.50 | 11 |
| 0.25 | given | family_mean_step | 11 | 2.34 | 4.84 | -2.50 | -4.28 | -0.80 | 6 |
| 0.25 | given | trailing_12m_linear | 11 | 2.15 | 5.56 | -3.41 | -5.43 | -1.40 | 8 |
| 0.25 | given | all_history_linear | 12 | 2.45 | 4.36 | -1.91 | -3.24 | -0.66 | 9 |
| 0.25 | not given | prev_plus_slope_date_unknown | 10 | 1.55 | 2.09 | -0.54 | -1.57 | 0.62 | 7 |
| 0.50 | given | prev_plus_slope | 5 | 2.82 | 2.93 | -0.10 | -2.00 | 1.65 | 2 |
| 0.50 | given | prev_in_family | 4 | 2.37 | 14.79 | -12.42 | -16.04 | -8.46 | 4 |
| 0.50 | given | family_mean_step | 4 | 2.37 | 8.57 | -6.21 | -8.52 | -3.93 | 4 |
| 0.50 | given | trailing_12m_linear | 5 | 2.82 | 5.95 | -3.13 | -5.50 | -0.85 | 4 |
| 0.50 | given | all_history_linear | 5 | 2.82 | 5.19 | -2.37 | -4.49 | -0.33 | 4 |
| 0.50 | not given | prev_plus_slope_date_unknown | 3 | 5.45 | 5.02 | 0.42 | -1.21 | 2.06 | 1 |

**Verdict.** On all folds the model's point forecast is not distinguishable from 'previous-in-family + trailing-12-month Anthropic record slope x elapsed time' at any lead (every paired interval spans zero, or favours the baseline). That baseline is therefore the core of the model: next = predecessor + recent record-line gain. What the model adds is a predictive distribution with tested coverage, a positive-step constraint, and consistency with the long-range paths. It does clearly beat 'previous model in family', 'family mean step' and the two all-lab trend lines.

**What the sample supports.** Lead 0 (n=23) supports an error of roughly 2.5 ECI points RMSE with the date known. Three months ahead (n=12, 10 with the date unknown) supports 'about the same, perhaps 3'. Six months ahead (n=5, 3 date-unknown) supports nothing firmer than 'errors of 4-6 points happened and every one was an under-prediction'. No fold has a lead beyond six months: the Haiku forecast (median lead about eight months) is outside anything tested.

Within-family steps: 23 observed, 0 negative, smallest +0.74. Variants tested on the same folds (no bias term; no step ratio; record line + pooled family offset; a stacked mix of the two) are in the JSON; none is better beyond noise. Monte Carlo noise: a second seed gives RMSE 2.69 vs 2.47 at 0.0 yr, 2.73 vs 2.99 at 0.25 yr, 2.78 vs 3.25 at 0.5 yr.

### 7.2 The projection code itself

The projection code itself (level.LevelProcess.paths, central scenario weights) run at monthly historical origins and scored on the running-max public ECI 0.5, 1.0 and 1.5 years later. 'raw' has no correction. 'published_config' is the configuration the live forecast uses: the pooled correction, learned only from folds (of either series) whose target precedes the origin, added on trend-continuation paths. Calibration factors are fitted on 'published_config'. Folds overlap heavily; origins span 2024-07 to 2026-05, one regime of rising pace. The scenario weights are today's prior, so this is not a test of the weights.

**Anthropic frontier** (33 folds, 17 origins, 11 distinct outcomes)

| Horizon (yr) | Variant | n | Folds with a correction | Bias | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | raw | 17 | 10 | 3.63 | 3.63 | 4.15 | 2.41 | 0.35 | 0.88 | 1.00 |
| 0.50 | published_config | 17 | 10 | 3.23 | 3.23 | 3.67 | 2.15 | 0.41 | 0.94 | 1.00 |
| 1.00 | raw | 11 | 4 | 6.26 | 6.26 | 6.69 | 3.98 | 0.36 | 0.73 | 1.00 |
| 1.00 | published_config | 11 | 4 | 5.52 | 5.52 | 5.81 | 3.43 | 0.45 | 1.00 | 1.00 |
| 1.50 | raw | 5 | 0 | 8.82 | 8.82 | 8.87 | 5.29 | 0.20 | 1.00 | 1.00 |
| 1.50 | published_config | 5 | 0 | 8.82 | 8.82 | 8.87 | 5.29 | 0.20 | 1.00 | 1.00 |

Calibration factors (50/80/95%), fitted on 'published_config': 0.5 yr: 1.115/1.0/1.0; 1.0 yr: 1.084/1.0/1.0; 1.5 yr: 1.0/1.0/1.0.

**All-lab frontier** (54 folds, 24 origins, 15 distinct outcomes)

| Horizon (yr) | Variant | n | Folds with a correction | Bias | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | raw | 24 | 10 | 2.07 | 3.23 | 4.11 | 2.31 | 0.92 | 1.00 | 1.00 |
| 0.50 | published_config | 24 | 10 | 1.80 | 3.18 | 4.07 | 2.30 | 0.88 | 1.00 | 1.00 |
| 1.00 | raw | 18 | 4 | 2.37 | 4.76 | 5.61 | 3.79 | 1.00 | 1.00 | 1.00 |
| 1.00 | published_config | 18 | 4 | 1.93 | 4.98 | 5.76 | 3.89 | 0.94 | 1.00 | 1.00 |
| 1.50 | raw | 12 | 0 | 5.66 | 8.39 | 9.32 | 6.27 | 1.00 | 1.00 | 1.00 |
| 1.50 | published_config | 12 | 0 | 5.66 | 8.39 | 9.32 | 6.27 | 1.00 | 1.00 | 1.00 |

Calibration factors (50/80/95%), fitted on 'published_config': 0.5 yr: 1.0/1.0/1.0; 1.0 yr: 1.0/1.0/1.0; 1.5 yr: 1.0/1.0/1.0.

**The correction.** The uncorrected process under-predicted both frontiers in this window. Block by block (half-years of origin), the slope of error on horizon was:

| Series | Origins in | Folds | Slope (ECI/yr) | se |
|---|---|---|---|---|
| all | 2024H2 | 21 | 7.68 | 0.60 |
| all | 2025H1 | 17 | -0.90 | 0.94 |
| all | 2025H2 | 11 | -0.75 | 1.19 |
| all | 2026H1 | 5 | 2.41 | 1.37 |
| anthropic | 2025H1 | 17 | 5.21 | 0.94 |
| anthropic | 2025H2 | 11 | 8.50 | 0.67 |
| anthropic | 2026H1 | 5 | 10.31 | 1.25 |

| Estimate | ECI/yr |
|---|---|
| Anthropic series alone (unshrunk; v2.0 used this x 0.8) | 6.26 |
| All-lab series alone | 3.32 |
| Random-effects pooled mean (used) | 4.68 (se 1.58) |
| Between-block sd | 4.05 |
| Predictive sd for a new block (used as the term's sd) | 4.35 |

Trend fits ran low on both frontiers over 2024-26, but block slopes range from -0.9 to 10.3 and the series disagree; a random-effects mean across all blocks is used instead of the Anthropic-only estimate, with the between-block spread carried as its uncertainty. Shape: level adjustment = beta x g(h): g = h^2 up to 0.5 yr, 0.25 + (h-0.5) - (h-0.5)^2/2 up to 1.5 yr, 0.75 after (the correction rate tapers in from zero, peaks at 0.5 yr, and is zero from 1.5 yr). Applied to: hold, compounding, explosive. Not applied to: slowdown, reversion, non-Anthropic frontier (slowdown and reversion are the claim that the recent pace does not persist; the other labs' backtest rejected a correction). Size: 2.97 ECI on those paths at end-2027, 3.51 from mid-2028 on. A rolling (out-of-sample) correction exists for only 14 Anthropic folds with 7 distinct outcomes, at horizons [0.5, 1.0] yr (mostly six months). On those it lowered MAE from 6.15 to 5.08; on the all-lab series the same correction changed MAE from 1.86 to 2.05 over 14 folds. Nothing at 1.5 years has been scored with a correction, and at one year only three overlapping folds have. 80% and 95% bands covered throughout; the 50% band was too narrow around a biased median, which the 50% factor repairs where it is above 1. Factors equal to 1 are a no-op.

### 7.3 Leave-future-out IRT refit

Own least-squares 2PL refit of Epoch's benchmark-level inputs, refitted at every fold origin on models released on or before that date, mapped to ECI units by a monotone alignment to the published ECI of those same models. The release backtest is rerun with history from a strict-origin vintage (models released before the origin; in v2.0 the lead-0 vintage included the target) and the target's actual from the release date's vintage. The fit is deterministic; the vintages are stored in data/irt_vintages.csv.gz, which is committed and covered by the input hash (run.py --full rebuilds it; a test recomputes two vintages and compares). In v1 a date-rounding slip excluded the target from its own vintage on a clean cache, which is why the reviewer's clean run found 18 folds instead of 33. Fixed (tolerance on 'on or before'); numbers below are from a clean rebuild.

Reproduction on all data: correlation 0.9976 with Epoch's ECI, RMSE 0.62 above ECI 140. Target shift, vintage vs published: mean absolute 0.84, max 2.39 over 38 folds.

| Lead (yr) | Method | n | RMSE vintage | RMSE published | Bias vintage | Bias published |
|---|---|---|---|---|---|---|
| 0.0 | model | 23 | 2.73 | 2.47 | 0.50 | 0.33 |
| 0.0 | prev_plus_slope | 23 | 3.08 | 2.53 | 0.52 | 0.21 |
| 0.25 | model | 11 | 2.66 | 2.59 | 0.80 | 0.83 |
| 0.25 | prev_plus_slope | 11 | 3.22 | 2.33 | 1.15 | 0.53 |
| 0.5 | model | 4 | 5.20 | 3.41 | 4.27 | 2.90 |
| 0.5 | prev_plus_slope | 4 | 5.99 | 4.13 | 4.20 | 3.07 |

Scores in Epoch's input file are today's collection; a score measured after the origin for a model released before it cannot be removed (no timestamps).

## 8. Calibration

Conformal-style: per nominal level, the factor by which an interval must be stretched about its median to cover the stated share of backtest outcomes, learned from earlier folds when scoring and from all folds for the live forecast; floored at 1.

| Set | Folds | Raw 50% | Raw 80% | Raw 95% | Factor 50% | 80% | 95% | 80% factor before floor |
|---|---|---|---|---|---|---|---|---|
| Ability, date given, lead 0 | 23 | 0.61 | 0.87 | 1.00 | 1.00 | 1.00 | 1.00 | 0.77 |
| Ability, date not given, 3-6 months | 13 | 0.85 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.46 |
| Benchmarks, anchored, pooled | 211 | 0.51 | 0.84 | 0.96 | 1.00 | 1.00 | 1.00 | 0.91 |

For ability the raw intervals already cover at or above nominal on all folds, so the factors are 1 and calibration changes nothing there. That is a statement about the folds we have, not about longer leads. The frontier bands use the factors in 7.2.

## 9. Next-model predictions

Each draw takes a release date from the release forecaster. For Opus, Sonnet and Fable/Mythos the public ECI is the pre-registered combination of two components: A, cap-v2.2's trend method (record-line gain from the shared level paths, scenario mixture, central weights, bias term included, a positive step and measurement noise), and B, aeci-v3.2's next-release distribution (which carries Anthropic's internal models) pushed through the AECI-to-public-ECI bridge and, since cap-v2.5, conditioned on the predecessor's public ECI (section 17). Haiku is A alone. AECI numbers are aeci-v3.2's own (aeci_view); cap-v2.5 issues none.

| Next model | Release (median, 10-90%) | Predecessor ECI | Public ECI, published (80%) | 95% | Trend component A (80%) | Bridged aeci-v3.2, B (80%) | AECI view: aeci-v3.2 graded mixture (80%) | P(below predecessor) | Lead within tested range |
|---|---|---|---|---|---|---|---|---|---|
| Claude Opus 5.7 | 2027-03-10 (2027-01-28 to 2027-05-01) | 174.70 | 179.9 (175.4 to 186.6) | 173.3 to 191.8 | 179.6 (175.2 to 187.2) | 180.3 (175.5 to 186.2) | 191.2 (184.2 to 199.1) | 6.7% | yes |
| Claude Sonnet 5.7 | 2027-03-25 (2027-02-04 to 2027-05-26) | 168.94 | 176.7 (170.6 to 185.2) | 168.4 to 191.1 | 174.5 (169.8 to 183.5) | 178.8 (172.5 to 185.9) | 190.1 (180.3 to 199.7) | 3.6% | yes |
| Claude Haiku 6 | 2027-07-12 (2027-02-11 to 2027-11-23) | 160.05 | 175.5 (165.4 to 200.0) | 162.4 to 226.2 | 175.5 (165.4 to 200.0) | - | no number (offset only) | 0.4% | no |
| Claude Fable / Mythos 5.3 | 2027-02-02 (2027-01-05 to 2027-04-08) | 172.09 | 177.8 (173.5 to 184.7) | 171.6 to 191.3 | 177.7 (173.3 to 185.7) | 177.8 (173.6 to 183.9) | 188.3 (182.3 to 196.1) | 3.8% | yes |

Benchmarks (median, 80% interval; 'saturated' = statement only; '-' = the family's latest model has no score to anchor on). Only graded rows enter the scorecard:

| Benchmark | Status | Opus | Sonnet | Haiku | Fable / Mythos |
|---|---|---|---|---|---|
| SWE-bench Pro | indicative | - | - | saturated | saturated |
| Terminal-Bench 2.1 | indicative | - | - | - | - |
| OSWorld | indicative | saturated | saturated | saturated | saturated |
| Remote Labor Index | indicative | 73.1 (52.1 to 90.6) | - | - | 64.7 (42.9 to 87.2) |
| ARC-AGI-2 | indicative | saturated | saturated | saturated | saturated |
| ARC-AGI-3 | indicative | saturated | saturated | 70.8 (3.0 to 100.0) | saturated |
| Humanity's Last Exam (no tools) | graded | - | - | 77.0 (57.3 to 96.8) | 81.9 (74.7 to 89.6) |
| GPQA Diamond | indicative | - | - | saturated | saturated |
| FrontierMath Tiers 1-3 | indicative | - | - | saturated | saturated |
| WebDev Arena | indicative | - | - | - | - |
| LMArena text | indicative | - | - | 1497 (1420 to 1655) | - |
| AA Intelligence Index v5 | indicative | - | - | 73.9 (44.4 to 97.1) | 76.8 (59.6 to 89.8) |
| Vals Index v2.2 | indicative | - | - | 78.1 (57.6 to 94.6) | 77.1 (61.9 to 88.2) |
| AA Intelligence Index v5.1 | indicative | 74.9 (57.6 to 87.7) | 74.0 (54.7 to 88.4) | 66.6 (39.3 to 94.6) | 72.8 (55.4 to 86.9) |
| Vals Index v2.3 | indicative | 76.5 (61.2 to 87.6) | 77.7 (61.8 to 89.0) | 78.3 (58.3 to 94.8) | 77.4 (62.3 to 88.4) |

## 10. Projection to 2030

'Backtested through 2027-09-30' means only this: the UNCORRECTED code was run at a 1.0-year horizon from 11 overlapping monthly origins (8 distinct outcomes) in one regime, and under-predicted in 11 of them (mean error +6.3 ECI; 50% coverage 0.45). The corrected configuration that is published has been scored out of sample on only 14 overlapping folds with 7 distinct outcomes, nine of them at six months and none beyond one year. Beyond 2027-09-30 the bands are a scenario projection driven by the stated priors: read each scenario path separately and treat the mixture as a summary of the prior.

### Scenarios

| Scenario | Definition | Record-line gain in 2027, correction included (80%) | Same, without correction | 2028 | 2030 | Share of paths below pre-break pace in the year after the phase-in (cap-v2.5) | Frontier, end-2030 (median) |
|---|---|---|---|---|---|---|---|
| slowdown | Below pre-break pace. Training-compute growth follows the 'low' driver path (2.5x, 2x, 1.5x, 1.5x per year 2027-30) and the algorithmic multiplier falls to 0.4-0.9 of its pre-break value within a year. | 13.5 (8.9 to 18.7) | 13.50 | 8.10 | 7.00 | 98% (2027-12-24 to 2028-12-24) | 209.30 |
| reversion | The 2025-26 step-up was one-off. Pace returns within six months to 0.85-1.15x the pre-break slope (centred on it, so about half these paths run below pre-break pace), then follows the 'central' compute path down. | 16.1 (11.5 to 21.1) | 16.10 | 13.70 | 11.80 | 55% (2027-06-25 to 2028-06-24) | 227.40 |
| hold | The recent trend holds: the algorithmic multiplier stays where the recent slope puts it; compute follows the 'central' driver path (5x, 4x, 3x, 2.5x). | 24.3 (17.2 to 33.3) | 21.30 | 20.90 | 18.70 | - | 254.80 |
| compounding | AI R&D feedback: the algorithmic multiplier doubles every 6-12 months until it reaches 4-7.5x, then stays; 60-100% of the excess over 'hold' is realised; compute on the 'central' or 'high' path. | 32.2 (23.0 to 44.2) | 29.10 | 43.40 | 45.00 | - | 338.40 |
| explosive | Bounded explosive tail: the multiplier doubles every 3-6 months to a peak of 8-30x, holds 1-2 years, then settles at 3-6x; same 60-100% realisation haircut. | 49.4 (33.2 to 74.5) | 46.60 | 102.40 | 42.90 | - | 467.30 |

Mixture: 21.5 ECI gained in 2027 (19.7 without the correction); pre-break pace 14.6, recent pace 20.9.

### Weights

priors. 'central' is the author's judgement; 'sceptic' and 'accelerationist' bracket it; 'unweighted_evidence_average' is an unweighted average of three unlike data-based numbers, shown for transparency, not an estimate.

| Weighting | Slowdown | Reversion | Hold | Compounding | Explosive |
|---|---|---|---|---|---|
| central | 0.12 | 0.28 | 0.38 | 0.16 | 0.06 |
| sceptic | 0.25 | 0.42 | 0.26 | 0.06 | 0.01 |
| accelerationist | 0.00 | 0.15 | 0.35 | 0.30 | 0.20 |
| unweighted_evidence_average | 0.00 | 0.25 | 0.53 | 0.22 | 0.00 |

Why the central prior looks as it does. The weights were set in cap-v2.0 and have not been changed since; this is the reasoning given then. For reversion or slower (40%): the all-lab frontier showed no break (weaker on today's data, section 3); the AECI result depends on the link function and on unreleased models; compute growth cannot stay at 5x/yr; scenario-style forecasts have run at 60-75% of predicted pace. For hold (38%): Anthropic's public-ECI records do bend, and the two earlier breaks in the reference class both persisted for a year or more. For compounding and explosive (22%): Anthropic's S-1/A says the AI R&D threshold is met on the 'expect' prong; point forecasters have under-predicted benchmark progress. The unweighted evidence average: Three numbers that span 0.01 to 0.86 are averaged with equal weight; slowdown and explosive are zero only because the sample contains no such episode. Not an estimate.

### Results (central weights; mixture bands calibrated)

| Date | Anthropic frontier, public ECI (80%) | 95% | Other labs' frontier (80%) | All-lab frontier = larger of the two (80%) | Anthropic leads in | Median beyond measured scale | Share of paths beyond it |
|---|---|---|---|---|---|---|---|
| 2026-12-31 | 174.8 (171.1 to 178.8) | 170 to 181 | 177.8 (174.6 to 181.8) | 178.4 (175.3 to 182.1) | 22% | no | 0% |
| 2027-12-31 | 194.8 (184.8 to 214.7) | 181 to 234 | 190.4 (182.6 to 203.5) | 197.2 (188.0 to 217.2) | 66% | yes | 56% |
| 2028-12-31 | 212.8 (194.7 to 261.9) | 188 to 334 | 208.2 (194.6 to 254.8) | 217.1 (200.7 to 271.7) | 58% | yes | 92% |
| 2029-12-31 | 229.6 (203.6 to 313.3) | 194 to 443 | 224.2 (205.1 to 317.7) | 235.4 (212.0 to 335.9) | 54% | yes | 98% |
| 2030-12-31 | 245.7 (211.7 to 363.7) | 200 to 499 | 239.4 (215.0 to 381.0) | 253.3 (222.8 to 402.0) | 52% | yes | 99% |

Layer agreement: the frontier median is never below the median implied by the next-model layer's own draws (largest shortfall 0.0 ECI across quarters).


**Measured scale.** For each benchmark in Epoch's basket, the ECI at which it is 90% solved is difficulty + 2.2/slope (Epoch's item parameters; all benchmarks, no slope cut-off). The range reported runs from the level where 80% of the basket is that far solved to the level where 90% is; the upper end is the one value the page shades from (the lower end is already close to today's frontier because the basket still holds many old, solved benchmarks). Above the upper end only about one benchmark in ten still separates models, so ECI values are extrapolations of the scale itself. Bands above it are kept in the data and flagged. Range: 180.8 to 193.4; shaded from 193.4; display cap 230. At today's frontier 63% of the basket is already 90% solved.

### Sensitivity to the prior

| Weighting | Date | Median | 80% low | 80% high |
|---|---|---|---|---|
| central | 2027-12-31 | 195 | 185 | 215 |
| central | 2028-12-31 | 213 | 195 | 262 |
| central | 2030-12-31 | 246 | 212 | 364 |
| sceptic | 2027-12-31 | 191 | 184 | 206 |
| sceptic | 2028-12-31 | 205 | 192 | 233 |
| sceptic | 2030-12-31 | 230 | 205 | 285 |
| accelerationist | 2027-12-31 | 201 | 188 | 226 |
| accelerationist | 2028-12-31 | 232 | 202 | 322 |
| accelerationist | 2030-12-31 | 290 | 228 | 472 |
| unweighted_evidence_average | 2027-12-31 | 196 | 186 | 213 |
| unweighted_evidence_average | 2028-12-31 | 217 | 199 | 253 |
| unweighted_evidence_average | 2030-12-31 | 254 | 222 | 346 |

### Research note 1's central path

Research note 1's central path (17, 17, 16, 15 ECI/yr) is the all-lab frontier continuing at Epoch's reasoning-era slope. For the all-lab series that is our 'hold' and 'reversion' scenarios, which land near it. Our medians are higher for three reasons, in order of size: the Anthropic series has a steeper recent slope than the all-lab series, and Anthropic currently holds the frontier; some prior weight sits on accelerating scenarios; and an explicit under-prediction term is carried where it helped out of sample. Note 1: +65, about 242 by end-2030. Ours, all-lab: slowdown 218, reversion 239, hold 259, compounding 371, explosive 586; mixture median 253.

### Time horizon

No hours series is published. METR's last measurement is 17.4 hours (Claude Mythos Preview, April 2026) and METR calls estimates above 16 hours unreliable; the fitted link (about 4.75 ECI points per doubling) has no model above public ECI 157.7. Every released frontier model since then, and every projected value, lies beyond that range, so any hours figure would be extrapolation. Qualitatively: if the link held, each further 5 ECI points would double the horizon.

### Against external forecasts

| Source | Quantity | Theirs | Ours | Why they differ |
|---|---|---|---|---|
| FutureSearch (2026-11-14) | Rise in the highest public ECI held by OpenAI/Anthropic/GDM during 2029 | p10 11.7, p25 18.5, p50 27.3, p75 42.7, p90 74 | p10 9.2, p25 13.7, p50 19.3, p75 31.7, p90 67.7 | Same right-skewed shape. Ours is lower in the middle because the central compute path slows by 2029. |
| Ho et al., Rosetta Stone naive extrapolation (2025-10; conversion approximate) | All-lab public ECI frontier, Oct 2028 | ~189 (182-196) | median 212.2 (80% 197.6 to 256.9) at 2028-09-30 | Rosetta extrapolates the 2023-25 slope; the frontier is already about 8 ECI above that line. |
| Epoch AI trend (not a forecast), Nov 2026 | All-lab frontier at 16.6 ECI/yr (14.6-18.7) | straight line reaches 244 at end-2030 | all-lab median 253.3 at 2030-12-31 | See the reconciliation with research note 1. |
| AI Futures Project milestones (Automated Coder mid-2028 / mid-2030; SAR 2027 under a held 1.7-1.9x trend) | Capability milestones from a takeoff model | dates of qualitative milestones | no equivalent output | v1 translated ECI into METR-style hours to compare; that translation extrapolated two orders of magnitude beyond METR's measurements and has been withdrawn. The 'compounding' and 'explosive' scenarios are the nearest analogue. |

## 11. Assumptions that are not estimated

| Assumption | Value | Source |
|---|---|---|
| Residual distribution | Student-t, 4 df | robustness choice |
| Floor on trend residual scale | 0.75 ECI | Epoch posterior sd at the frontier is 1-2 points |
| Recent-trend forms and their weights | three forms, equal | review decision; all-history forms under-predict |
| Correction: which scenarios, and its taper | hold and faster; in from 0, peak at 0.5 yr, out by 1.5 yr | second-review decision |
| Gain floor; log-ratio sd floor | 0.3 ECI; 0.25 | keep the multiplicative step defined |
| ECI per 10x compute | 9 +/- 2 | research note 1 |
| Compute growth paths | low / central / high | `driver_scenarios_2026_2030.csv` |
| Multiplier ranges per scenario; 60-100% realisation haircut | scenario table | research note 3; AI 2027 ran at 58-75% of pace |
| Scenario weights | table above | prior |
| Bridge form and window | straight line; released models of the last 24 months | pre-registration (section 16.1) |
| Weight of the bridged aeci-v3.2 component | 0.5 (equal pool), kept unless a candidate beat it | pre-registration (section 16.1) |
| Weight of case (a), the November internal model ships | 0 for every family, as published by aeci-v3.2 (aeci-v3.1: Opus/Fable 0.5, Sonnet 0.10) | Anthropic says it does not plan to deploy that model |
| Saturation and staleness thresholds | 90% of ceiling; six months | review decision |
| Family offset drift (post-2027 family paths) | 1.5 ECI per sqrt(year) | judgement |
| Fable = Mythos | identical | Anthropic |

## 12. Limitations

- Small samples: 35 Claude models with a public ECI, 23 within-family steps, 13 models in the AECI-to-public-ECI bridge.
- The next-model point forecast is, in effect, 'predecessor + recent record-line slope x elapsed time'. Nothing more elaborate tested better.
- Backtest evidence stops at six months ahead (5 folds; 3 with the date unknown, all three under-predictions). Haiku's forecast is beyond it.
- All backtest folds lie in 2024-26, one regime of rising pace. Every method under-predicted in it.
- Beyond about 1.5 years the bands are a scenario projection driven by stated priors, not a validated forecast.
- Above the measured-scale threshold (see scale) today's benchmark basket no longer identifies the scale; values there are flagged, not meaningful measurements.
- Frontier paths on the 'hold' and faster scenarios carry a pooled under-prediction correction whose out-of-sample test is thin (see projection.bias_term).
- Both indices are re-estimated on every update. AECI rests on first-party internal benchmarks; the AECI view is aeci-v3.2's, with its own caveats.
- The internal models enter only through the bridge and aeci-v3.2's next-release distributions; that route has no real-time backtest (they were published on 2026-12-04).
- Benchmark predictions are anchored on each family's last score; families near a ceiling get a saturation statement instead.
- Release dates come from the site's release forecaster; its errors pass straight through.
- The model cannot see regime changes it has no data on (new architectures, export controls, a compute shock, a pause).
- Machine-backtest folds overlap (monthly origins, horizons up to 1.5 years): 30 Anthropic folds are about three independent half-years.
- The scenario weights used in the backtest are today's prior; the backtest tests the code and the bias, not the weights.
- Links use ability point estimates and, for site charts, Claude models only. OSWorld mixes three eval versions; HLE and SWE-bench Pro are first-party.
- Public ECI for past models is today's fit (the vintage check suggests this matters little).

## 13. What would change the forecast

- The next two Anthropic record-setters: near the 20-25 ECI/yr line supports 'hold'; two near 15 shifts weight to reversion.
- Epoch scoring more of Opus 5.6 and Sonnet 5.6 (nine benchmarks each so far): Opus 5.6 is the Anthropic record and anchors the next Opus.
- Whether the November internal model is released after all: aeci-v3.2 gives that no weight; the bridge puts it at about public ECI 176. The first Epoch score of the next frontier release tests the bridge where it extrapolates.
- Whether other labs' late-2026 step up lasts: the weights still lean on there being no industry-wide break, and that evidence is weaker now.
- New, harder benchmarks entering Epoch's basket would raise the measured-scale ceiling.
- Delivered compute against the S-1 commitments; export restrictions.

## 14. What the reviews changed

### First review (v1 -> v2.0)

| Finding | Issue | Disposition | What was done |
|---|---|---|---|
| B1 | Headline backtest omitted the worst fold; strawman baselines | fixed | Every table is on all folds (Fable 5 included; a first-of-family release is placed on the record line). The reviewer's baseline is a named baseline with paired differences and bootstrap intervals. 'Beats every baseline' is withdrawn: the model is not distinguishable from previous-in-family + trailing-12-month slope, which is now its core. |
| B2 | Benchmark predictions contradicted observed scores | fixed | Ceilings are estimated where the data allow; predictions are anchored on the family's own last score; saturated, stale and thin benchmarks are dropped with reasons; a family already within a tenth of the ceiling gets a saturation statement instead of a number; tests check every open prediction against observed scores. |
| M1 | Corner-solution stacking; the two layers disagreed | fixed | Stacking is gone. One level process (equal weights over three recent-trend forms; no all-history forms) feeds both the next-model layer and the projection from the same simulated paths. |
| M2 | The 2027-30 band was an untested prior | partly | The projection code is now backtested at 0.5, 1.0 and 1.5 years on both frontiers, its bias term is estimated out of sample and carried with uncertainty, and its calibration factors are applied. The all-lab frontier is fitted to all-lab data. A below-pre-break scenario exists. Beyond 1.5 years nothing can be tested: those bands remain a prior and are labelled as such; values above the measured scale are flagged. |
| M3 | Implied METR horizon was false precision | fixed | The hours series and the work-month / work-year probabilities are removed; a qualitative statement replaces them. |
| M4 | AECI layer | partly | Own-card AECI is modelled directly from the eight own-card values and labelled a judgement-heavy estimate; refit steps are no longer summed as iid draws; Sonnet/Haiku predictions are marked conditional. It is still eight cards: the rolling test is poor and is reported. |
| M5 | Twins and grading | fixed | Fable and Mythos are one entity. Unresolvable predictions are pruned; grade.py has an expiry rule and grades against the first published value. |
| M6 | Regression odds contradicted the record | fixed | Positive-step model; implied P(regression) is reported per entity and is a few percent, from measurement noise only. |
| M7 | Section 7.4 not reproducible | fixed | Root cause was a date-rounding bug that dropped the target from its own vintage on a clean cache. Fixed; vintages are committed, hashed and tested. |
| M8 | Live leads untested; calibration a no-op | partly | The date-unknown variant is the headline for leads above zero and the limits of n are stated. Ability calibration factors are still 1: raw coverage on all folds is at or above nominal, so there is nothing to widen. That is a finding, not an omission; the frontier bands do get non-trivial factors. Haiku's eight-month lead remains untested and is flagged in the output. |
| minor | Name-matcher merges | fixed | Dated variants no longer merge into siblings; explicit aliases for Claude 3.5 Sonnet (Oct/Jun); every non-exact match is logged. |
| minor | Bootstrap was a subsample; slope draws truncated | fixed | Called a subsample bootstrap; draws are clipped (not discarded) and the clipped share is reported. |
| minor | Tests asserted what the code wrote | fixed | Leak tests perturb future data and require unchanged predictions; the mapping test is leave-one-out. |
| minor | Monte Carlo noise comparable to differences | fixed | Draws raised; a second-seed rerun is reported; candidate differences inside that noise are no longer interpreted. |
| minor | m compared with METR's total-slope ratio | fixed | The total slope ratio is reported for the like-for-like comparison. |
| minor | Degenerate frontier floor | fixed | The standing leader's value is drawn from Epoch's posterior. |
| minor | Full-sample tuning choices (df, floors, half-life) | rejected | Left as stated assumptions (METHODS section 11). The reviewer measured their effect at RMSE 2.36-2.83, inside fold noise; tuning them by nested cross-validation on ~20 folds would add machinery without changing any number that matters. |

### Second review (v2.0 -> v2.1)

Verdict: no blockers; publishable after targeted fixes (`research/05-adversarial-review-v2.md`). v2.0's output is archived at `history/capability_forecast_v2.0_superseded.json`.

| Finding | Issue | Disposition | What was done |
|---|---|---|---|
| N1 | Bias term added to every scenario and hidden from the scenario table | fixed | The correction is pooled across both series by random effects, applied only to 'hold' and faster scenarios on the Anthropic line, tapered in from zero and out by 1.5 years. Scenario paces are published as realised gains with the correction included; 'slowdown' runs below the pre-break pace in 2027. |
| N2 | 'The correction helped' rested on four folds | partly | The thinness of the test is stated wherever the correction is mentioned (METHODS 7.2, headline.notes, projection.bias_term). The pooled estimate replaces the Anthropic-only one. It remains a correction estimated in one regime and untested beyond six months. |
| N3 | 'Validated through' too strong | fixed | Renamed backtested_through (alias kept one version), derived without the 0.13-year allowance, with a caveat attached. |
| N4 | GDPval-AA over-extrapolates | fixed | Withdrawn. No concave link was fitted: with 12 folds and a board that re-anchors, there is nothing to validate one against. |
| N5 | All-lab frontier was mostly Anthropic's and inherited its correction | fixed | The non-Anthropic frontier is fitted on its own records, carries no correction and is published; the all-lab frontier is the larger of the two; the share of paths in which Anthropic leads is reported per year-end. |
| minor | Fable/Mythos Terminal-Bench 2.1 anchored on Fable 5.1 | fixed | A prediction now needs a score from the family's latest model; this one is withdrawn. |
| minor | Admission rule text disagreed with code; inconsistent saturation | fixed | One rule in code and text: graded needs 4+ folds, 80% coverage >= 0.7, |bias| <= RMSE/2, a resolvable source and a ceiling that does not hug the record; everything else with a link is indicative. A family gets no number if its latest score or predicted median is in the top tenth. |
| minor | Arena scores at mixed snapshots | fixed | Indicative, not graded. |
| minor | Layers agreed to ~1 ECI, not Monte Carlo noise | fixed | The frontier is built from the next-model layer's own draws until both frontier families have shipped; projection.layer_agreement reports the shortfall per quarter and a test bounds it. |
| minor | Lead-0 vintage included the target | fixed | History now comes from a strict-origin vintage. |
| minor | Grading matched chart rows by exact date | fixed | Matches on model name. |
| minor | Measured-scale threshold lenient | fixed | Reported as a range from the whole basket; the page shades from its upper end. |
| minor | Calibration factors fitted on a different configuration | fixed | Fitted on the published configuration; METHODS says where they are a no-op. |
| nit | Own-card rule scored worse than 'last gap' | fixed | Equal blend of the two rules. |
| nit | Claude 3.5 Haiku entered vintages 13 days early | fixed | Vintages use canonical release dates. |
| nit | All-lab slope draws clipped 19.8% | noted | Reported in trend.level_process; the other labs' record series is short and noisy and the clipping bounds are wide (4-60 ECI/yr). |

What moved (v2.0 -> v2.1, then v2.2), as recorded in v2.2's archived output:

- Frontier, end-2027 median: 197.5 -> 194.7; end-2030: 251.2 -> 245.9. The under-prediction correction is now pooled across both series (4.7 instead of 5.0 ECI/yr), applied only to 'hold' and faster scenarios, and tapered to zero by 1.5 years instead of being added to every path permanently.
- Claude Opus 5.6 public ECI median: 174.2 -> 173.9.
- Claude Sonnet 5.6 public ECI median: 173.8 -> 173.1.
- Claude Haiku 6 public ECI median: 177.4 -> 175.2.
- Claude Fable / Mythos 5.3 public ECI median: 179.2 -> 178.4.
- 'Slowdown' and 'reversion' no longer carry the correction; slowdown now runs below the pre-break pace in 2027. Scenario paces are published as realised gains, correction included.
- validated_through renamed backtested_through (2027-09-30; the old key is kept as an alias for this version) and now carries a caveat.
- Benchmarks split into graded and indicative. GDPval-AA predictions and the Fable/Mythos Terminal-Bench 2.1 prediction are withdrawn; one saturation rule (latest score or predicted median in the top tenth) replaces per-family inconsistencies. Graded: hle.
- All-lab frontier: the non-Anthropic line is now fitted separately and published; the share of paths in which Anthropic leads is reported.
- Own-card AECI: gap rule changed to an equal blend of the last gap and the mean of the last three (rolling RMSE 3.9).
- Measured-scale threshold is now a range derived from the whole basket (183-196); the page shades from 196 (was 207.6).
- cap-v2.2 adds a what-if variant, variants.with_model_4, alongside the default. The default forecast and its open predictions are numerically unchanged from cap-v2.1.

## 15. cap-v2.2's 'with Model 4' what-if (superseded)

cap-v2.2 carried a what-if, `variants.with_model_4`, that re-weighted its paths by the unreleased internal model in the Fable 5.2 card (AECI 178.78 on the Nov 6 fit; very probably the post's September internal model, 181.8 on the post's fit). cap-v2.3 dropped it: its level and next-release channels were replaced by aeci-v3.1's next-release distributions through the bridge, which use all three internal models on one fit; its trend channel, which cap-v2.2 found the weakest, is not carried forward. Its full output is in `history/capability_forecast_v2.2_superseded.json` and its method text in this file's git history (cap-v2.2, section 15).

## 16. The internal-model layer (cap-v2.3; B is conditioned since cap-v2.5, section 17)

cap-v2.5 = cap-v2.3's structure with the changes in section 17: cap-v2.2's public-ECI trend engine re-run as of 2026-12-24, plus Anthropic's internal-model evidence brought in through aeci-v3.2's next-release distributions and an AECI-to-public-ECI bridge (leave-one-out-checked in range, extrapolated above 179.4); the AECI view is aeci-v3.2, by reference.

### 16.1 Pre-registration

Written on 2026-12-06, before any cap-v2.3 comparison was run, and committed on its own.

**1. The bridge (AECI on the post's fit -> public ECI).**

- Form, chosen before looking at residuals: a straight line, public ECI = a + b x AECI_post, by ordinary least squares, ECI regressed on AECI (ECI is the quantity predicted, so it is the response).
- Sample: released Claude models that have both a value in Anthropic's 2026-12-04 post and an Epoch public ECI, with a public release date in the 24 months before the origin; at least 5 models, or the bridge is undefined at that origin. Today that window holds exactly the 13 models aeci-v3.1's public-ECI mapping uses (3.7 Sonnet to Fable 5.2), so the two directions rest on the same models.
- Why a straight line: the bridge must extrapolate about 7 AECI points above its highest observation (186.3 against Fable 5.2's 179.4), and the least flexible form extrapolates least wildly; aeci-v3.1 compared linear, linear-plus-time and quadratic by leave-one-out on the same window (in the other direction) and linear won; the internal models are contemporaneous with the top of the fit, so a time term adds nothing for them. Known shape, stated in advance: the two scales agree near Opus 4.6 and part at the top (Opus 5.5: 177.4 AECI_post vs 168.5 public; Fable 5.2: 179.4 vs 173.4), so the slope will be well below 1.
- Error: predictive Student-t with n-2 degrees of freedom, coefficient uncertainty included, and the residual scale set to the larger of the in-sample residual sd and the leave-one-out RMSE.
- Reported whatever they show: n, in-sample RMSE, leave-one-out RMSE, the largest residual and its model. A hinge at 160 (the site's own convention for the Nov 6 -> post map) and an all-history straight line are reported as sensitivity only; they are not candidates.

**2. How the internal-model evidence enters.**

- cap-v2.3 consumes aeci-v3.1's published next-release distributions (output/aeci_forecast.json, next_release.<family>.mixture: case (a) the November internal model ships at 186.3, case (b) another checkpoint) and pushes them through the bridge. It does not re-model release timing or lags: aeci-v3.1 already does that, was reviewed twice, and re-implementing it here would mix two fits of the same thing.
- Release dates stay the release forecaster's, as in cap-v2.2 and aeci-v3.1.
- The three internal models are never added to the public frontier series: Epoch has not scored them, and the public frontier is about released models.
- The long-range trend, the scenario weights and the under-prediction correction are not changed by the internal evidence (cap-v2.2's 'with Model 4' what-if found its trend channel the weakest piece of evidence; it is not carried forward).

**3. Candidates for the next Opus, Sonnet and Fable/Mythos public ECI.**

- A: cap-v2.2's trend method (predecessor + record-line gain, positive step), unchanged.
- B: aeci-v3.1's next-release mixture through the bridge.
- P: the equal-weight linear pool of A and B (each draw comes from A or B with probability 0.5).
- Haiku: A only, because aeci-v3.1 publishes no Haiku number.

**4. Selection rule.**

- Folds: every aeci-v3.1 next-release backtest fold (leads 1 and 3 months, release date given; capability/aeci/output/backtest_next_release.csv) whose target has an Epoch public ECI, for which cap-v2.2's method can be run at the same lead and the bridge can be fitted at the origin. aeci-v3.1 stores only each fold's median and 80% width, so B's fold distribution is a normal with that median and sd = width80 / 2.563, pushed through a bridge refitted on models released before the origin. All three candidates are scored on the same folds; no fold is dropped after the fact.
- Score: mean CRPS on public ECI, pooled over both leads.
- Default: P. A or B replaces P only if its paired CRPS difference against P (bootstrap over target models, so a model's 1- and 3-month folds are resampled together; 4000 draws) has a 90% interval entirely below zero. If both qualify, the one with the lower mean CRPS.
- Reported whatever the outcome: CRPS, RMSE, bias and 50/80/95% coverage for A, B, P and the two-line rule (previous model + trailing-12-month Anthropic record slope x elapsed time) on these folds, and cap-v2.2 vs two-line vs cap-v2.3 on every cap-v2.2 release fold at 0, 3, 6 and 12 months.

**5. What will be said about what cannot be tested.**

- The internal models were published on 2026-12-04, after every fold origin, so in real time they have no backtest at all. Treating their values as known at their internal dates, they touch only folds whose origin is on or after 2026-08-07.
- Their effect on the published numbers is therefore a disclosed judgement, shown as a with/without sensitivity table (A alone = without the internal evidence).


### 16.2 The bridge

The two scales agree near Opus 4.6 (157.6 AECI_post, 156.0 public) and part at the top (Opus 5.5: 177.4 vs 168.3; Fable 5.2: 179.4 vs 172.1), so each AECI point above the fit's centre is worth about 0.72 public-ECI points. The November internal model is 6.9 AECI points above the bridge's highest model: an extrapolation, carried with the bridge's coefficient uncertainty.

Fit: public ECI = 41.078 + 0.7217 x AECI_post (se of b 0.0247); n = 13; in-sample RMSE 1.118, residual sd 1.215, leave-one-out RMSE 1.424 (largest leave-one-out miss 3.4); largest residual +2.55 (Opus 4.1 (no thinking): scored without thinking in the post, with it by Epoch). Residual scale used: 1.424 (the larger of the residual sd and the leave-one-out RMSE).

| Model | Released | AECI (post) | Public ECI | Fitted | Residual | Leave-one-out error |
|---|---|---|---|---|---|---|
| 3.7 Sonnet | 2025-02-24 | 140.50 | 141.26 | 142.47 | -1.21 | -1.58 |
| Opus 4 | 2025-05-22 | 143.50 | 143.14 | 144.64 | -1.50 | -1.85 |
| Opus 4.1 (no thinking) | 2025-08-05 | 139.40 | 144.23 | 141.68 | 2.55 | 3.40 |
| Sonnet 4.5 | 2025-09-29 | 148.00 | 147.14 | 147.89 | -0.75 | -0.86 |
| Opus 4.5 | 2025-11-24 | 151.80 | 151.12 | 150.63 | 0.49 | 0.55 |
| Opus 4.6 | 2026-02-05 | 157.60 | 155.96 | 154.82 | 1.14 | 1.24 |
| Opus 4.7 | 2026-04-16 | 161.10 | 156.92 | 157.34 | -0.42 | -0.46 |
| Opus 4.8 | 2026-05-28 | 164.40 | 159.60 | 159.72 | -0.12 | -0.13 |
| Fable 5 | 2026-06-09 | 169.90 | 163.62 | 163.69 | -0.07 | -0.08 |
| Opus 5 | 2026-07-24 | 170.70 | 164.26 | 164.27 | -0.01 | -0.01 |
| Fable 5.1 | 2026-09-01 | 174.60 | 166.26 | 167.08 | -0.82 | -0.99 |
| Opus 5.5 | 2026-09-22 | 177.40 | 168.29 | 169.10 | -0.81 | -1.02 |
| Fable 5.2 | 2026-11-09 | 179.40 | 172.09 | 170.55 | 1.54 | 2.01 |

The three internal models, mapped (Student-t predictive intervals, coefficient uncertainty included):

| Internal model | Internal date | AECI (post) | Public ECI | sd | 80% low | 80% high | 95% low | 95% high | AECI points above the fit |
|---|---|---|---|---|---|---|---|---|---|
| Internal model Aug 2026 | 2026-08-07 | 175.80 | 167.95 | 1.55 | 165.84 | 170.06 | 164.54 | 171.36 | 0.00 |
| Internal model Sep 2026 | 2026-09-25 | 181.80 | 172.28 | 1.61 | 170.09 | 174.47 | 168.74 | 175.82 | 2.40 |
| Internal model Nov 2026 | 2026-11-10 | 186.30 | 175.53 | 1.66 | 173.26 | 177.80 | 171.86 | 179.19 | 6.90 |

Not candidates, shown for sensitivity (pre-registration): hinge at 160, same window: n 13, RMSE 1.117, LOO 1.62, Nov internal model 175.64; straight line, all history: n 17, RMSE 1.839, LOO 2.137, Nov internal model 177.63.

### 16.3 The pre-registered comparison

Pre-registration section 4. aeci-v3.2's next-release backtest folds (leads 1 and 3 months, release date given), matched to cap-v2.2's release folds at leads of 1/12 and 1/4 year (origins within three days of each other). B: a normal with aeci-v3.2's fold median and sd = width80 / 2.563 (aeci-v3.2 stores no fold draws), through a bridge refitted on released models in the 24 months before the origin. The folds have no case (a) (the November internal model ships); aeci-v3.2 gives that case weight 0 live too. Targets are on today's Epoch fit and the post's after-the-fact AECI scale, so the test is optimistic for B (aeci-v3.2's own caveat). Opus 4.1 is scored without thinking in the post and with it by Epoch, which handicaps B on those folds; they are kept.

**pooled**

| Method | n | Bias | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|
| A: trend (cap-v2.2's method) | 14 | 0.95 | 1.77 | 2.03 | 1.31 | 0.50 | 1.00 | 1.00 |
| B: aeci-v3.2 through the bridge, conditioned on the predecessor (section 17) | 14 | -0.18 | 1.26 | 1.48 | 1.08 | 0.71 | 1.00 | 1.00 |
| P: equal pool of A and B | 14 | 0.47 | 1.21 | 1.47 | 1.10 | 0.71 | 1.00 | 1.00 |
| Two-line rule | 14 | 0.43 | 2.05 | 2.31 | - | - | - | - |

**1 month**

| Method | n | Bias | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|
| A: trend (cap-v2.2's method) | 12 | 0.77 | 1.74 | 1.96 | 1.30 | 0.50 | 1.00 | 1.00 |
| B: aeci-v3.2 through the bridge, conditioned on the predecessor (section 17) | 12 | -0.09 | 1.36 | 1.58 | 1.07 | 0.67 | 1.00 | 1.00 |
| P: equal pool of A and B | 12 | 0.44 | 1.28 | 1.54 | 1.10 | 0.67 | 1.00 | 1.00 |
| Two-line rule | 12 | 0.39 | 2.08 | 2.36 | - | - | - | - |

**3 months**

| Method | n | Bias | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|
| A: trend (cap-v2.2's method) | 2 | 2.00 | 2.00 | 2.41 | 1.36 | 0.50 | 1.00 | 1.00 |
| B: aeci-v3.2 through the bridge, conditioned on the predecessor (section 17) | 2 | -0.71 | 0.71 | 0.72 | 1.10 | 1.00 | 1.00 | 1.00 |
| P: equal pool of A and B | 2 | 0.61 | 0.79 | 1.00 | 1.11 | 1.00 | 1.00 | 1.00 |
| Two-line rule | 2 | 0.71 | 1.88 | 2.01 | - | - | - | - |

Paired CRPS differences (bootstrap over target models):

| Candidate | Against | Folds | Targets | Mean difference | 90% low | 90% high | Folds candidate better |
|---|---|---|---|---|---|---|---|
| A | P | 14 | 12 | 0.21 | 0.07 | 0.36 | 5 |
| B | P | 14 | 12 | -0.02 | -0.16 | 0.11 | 10 |

**Decision: P.** Neither A nor B beats the equal pool P with a 90% interval below zero (A - P: +0.207 [+0.068, +0.363]; B - P: -0.023 [-0.156, +0.113]), so the pre-registered default, P, is kept. What this comparison does not test: fold-B used the post's after-the-fact scale and today's Epoch fit, and 2 of the 14 folds had an internal model above the released frontier. It checks aeci-v3.2's trend through the bridge, optimistically; it does not validate the internal-model evidence. The intervals look too wide on these folds: 80% coverage is 14/14 for A, 14/14 for B and 14/14 for P, and P's 50% coverage is 0.71 (nominal 0.50).

Every fold:

| Target | Lead (mo) | Origin | Actual ECI | Internal model above released frontier | Bridge n | Error A | Error B | Error P | Error two-line | CRPS A | CRPS B | CRPS P |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Opus 4 | 1 | 2025-04-22 | 143.14 | no | 5 | -0.21 | 0.71 | 0.48 | -2.86 | 2.49 | 0.83 | 1.43 |
| Opus 4.1 (no thinking) | 1 | 2025-07-05 | 144.23 | no | 6 | -1.55 | -1.95 | -1.67 | -2.55 | 1.02 | 1.24 | 1.06 |
| Sonnet 4.5 | 1 | 2025-08-29 | 147.14 | no | 6 | 1.50 | -2.07 | -0.13 | 0.11 | 1.14 | 1.43 | 1.15 |
| Sonnet 4.5 | 3 | 2025-06-29 | 147.14 | no | 6 | 0.67 | -0.60 | -0.17 | -1.17 | 0.81 | 0.78 | 0.80 |
| Opus 4.5 | 1 | 2025-10-24 | 151.12 | no | 7 | 2.13 | 1.43 | 1.64 | 4.09 | 1.34 | 1.00 | 1.15 |
| Opus 4.5 | 3 | 2025-08-24 | 151.12 | no | 6 | 3.34 | -0.83 | 1.40 | 2.60 | 1.92 | 1.41 | 1.42 |
| Opus 4.6 | 1 | 2026-01-05 | 155.96 | no | 8 | 1.87 | 1.98 | 1.93 | 2.36 | 1.12 | 1.15 | 1.16 |
| Opus 4.7 | 1 | 2026-03-16 | 156.92 | no | 8 | -2.16 | -2.18 | -2.11 | -2.64 | 1.42 | 1.35 | 1.38 |
| Opus 4.8 | 1 | 2026-04-28 | 159.60 | no | 9 | 0.89 | -2.49 | -0.25 | 0.68 | 0.57 | 1.54 | 0.77 |
| Fable 5 | 1 | 2026-05-09 | 163.62 | no | 9 | 4.14 | 1.82 | 3.24 | 3.38 | 2.50 | 1.40 | 1.84 |
| Opus 5 | 1 | 2026-06-24 | 164.26 | no | 10 | 1.77 | 0.26 | 1.14 | 1.46 | 0.99 | 0.80 | 0.83 |
| Fable 5.1 | 1 | 2026-08-01 | 166.26 | no | 11 | -1.85 | 0.40 | -0.85 | -2.08 | 1.20 | 0.68 | 0.81 |
| Opus 5.5 | 1 | 2026-08-22 | 168.29 | yes | 11 | 0.94 | 0.86 | 0.92 | 0.69 | 0.71 | 0.75 | 0.74 |
| Fable 5.2 | 1 | 2026-10-09 | 172.09 | yes | 13 | 1.83 | 0.11 | 0.96 | 2.01 | 1.07 | 0.73 | 0.88 |

aeci-v3.2 folds not shared (reported, not dropped after the fact):

| Target | Lead (mo) | Origin | Why there is no shared fold |
|---|---|---|---|
| 3.7 Sonnet | 1 | 2025-01-24 | bridge undefined at the origin (only 4 released models with both values in the 24 months before it) |
| 3.7 Sonnet | 3 | 2024-11-24 | bridge undefined at the origin (only 4 released models with both values in the 24 months before it) |
| Opus 4 | 3 | 2025-02-22 | bridge undefined at the origin (only 4 released models with both values in the 24 months before it) |
| Opus 4.1 (no thinking) | 3 | 2025-05-05 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |
| Opus 4.6 | 3 | 2025-11-05 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |
| Opus 4.7 | 3 | 2026-01-16 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |
| Opus 4.8 | 3 | 2026-02-28 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |
| Opus 5 | 3 | 2026-04-24 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |
| Fable 5.1 | 3 | 2026-06-01 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |
| Opus 5.5 | 3 | 2026-06-22 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |
| Fable 5.2 | 3 | 2026-08-09 | cap-v2.2's method has no fold here (another release of the family falls inside the lead window, or no history) |

Folds with an internal model already above the released frontier at the origin: Fable 5.2 (1 mo), Opus 5.5 (1 mo). Folds whose origin already had an internal model above the released frontier (treating the post's values as known at their internal dates; in real time none was known before 2026-12-04). Too few to test anything.

### 16.4 Next release, every cap-v2.2 fold, at 0/1/3/6/12 months

Release date given. cap-v2.5 differs from cap-v2.2 only on folds where a bridged aeci-v3.2 distribution exists (the shared folds above); everywhere else it is the same forecast, and the count of folds where they differ is shown.

| Lead (mo) | Folds | RMSE cap-v2.2 | Bias cap-v2.2 | CRPS cap-v2.2 | RMSE cap-v2.5 | Bias cap-v2.5 | CRPS cap-v2.5 | Folds where they differ | RMSE two-line | Bias two-line |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 23 | 2.47 | 0.33 | 1.63 | 2.47 | 0.33 | 1.63 | 0 | 2.53 | 0.21 |
| 1 | 24 | 3.14 | 0.92 | 1.82 | 3.02 | 0.75 | 1.72 | 12 | 2.76 | 0.50 |
| 3 | 12 | 2.99 | 1.24 | 2.03 | 2.85 | 1.01 | 1.99 | 2 | 2.82 | 0.99 |
| 6 | 5 | 3.25 | 1.82 | 2.60 | 3.25 | 1.82 | 2.60 | 0 | 3.80 | 2.06 |
| 12 | 1 | 4.67 | 4.67 | 2.77 | 4.67 | 4.67 | 2.77 | 0 | 3.87 | 3.87 |

### 16.5 Frontier, at 0/3/6/12 months

Monthly origins from 2025-01, horizons 3, 6 and 12 months, scored on the running maximum of Anthropic's public ECI. The 3-month horizon was new in cap-v2.3 (cap-v2.2's machine backtest started at 6 months); the 6- and 12-month rows are re-run here with the same code and seeds of their own. Folds overlap heavily. At 0 months the frontier is the standing record itself, observed; every method has zero error by construction. cap-v2.5's frontier path equals cap-v2.2 on every frontier fold: the internal models were published on 2026-12-04, after every origin, and aeci-v3.2 publishes no forecasts made at past origins, so the near-term frontier with internal evidence has no backtest at all. 80% coverage is 0.95 / 0.89 / 1.00 at 3/6/12 months: the frontier bands look too wide on these overlapping folds (while the medians ran low).

| Horizon (mo) | Folds | Distinct outcomes | Bias cap-v2.2 = cap-v2.5 | RMSE | CRPS | Cov 80% | Bias two-line | RMSE two-line |
|---|---|---|---|---|---|---|---|---|
| 3 | 21 | 12 | 2.06 | 2.58 | 1.43 | 0.95 | 0.88 | 2.52 |
| 6 | 18 | 11 | 3.21 | 3.68 | 2.16 | 0.89 | 1.82 | 3.68 |
| 12 | 12 | 8 | 4.88 | 5.22 | 3.16 | 1.00 | 4.28 | 5.91 |

### 16.6a The 'Internal models: in / out' control

The same forecast with Anthropic's internal models left out: each family's next model is cap-v2.2's trend method alone (component A), re-run today. Release dates, record line, scenarios, weights and correction are identical. Display only; the frozen predictions are the published forecast ('in'). The page's control switches every public-ECI number it shows (next-model cards, chart, frontier bands) between the two; 'out' is labelled a what-if and is never graded. Full series: `v23.internal_models_out`.

### 16.6 With and without the internal evidence (a disclosed judgement)

The internal models were published on 2026-12-04, after every backtest origin, so in real time they have no backtest. Treating their values as known at their internal dates, 2 of the 14 shared next-release folds had one above the released frontier at the origin, and no frontier fold can be scored with them because aeci-v3.2 publishes no forecasts made at past origins. Their effect on the published numbers is a disclosed judgement (sensitivity). Same release dates, same record line, same weights; only the next-model draws change. 'Without' is the forecast cap-v2.2's method gives today; the published row minus it is the whole effect of the internal-model evidence, which no backtest supports.

| Variant | Next Opus | Next Sonnet | Next Fable/Mythos | Frontier 2026-12-31 | 2027-06-30 | 2027-12-31 |
|---|---|---|---|---|---|---|
| Published: the pre-registered rule's choice (P) | 179.9 (175.4 to 186.6) | 176.7 (170.6 to 185.2) | 177.8 (173.5 to 184.7) | 174.8 (171.1 to 178.8) | 185.4 (179.9 to 193.8) | 194.8 (184.8 to 214.7) |
| cap-v2.4's method on these inputs: B not told the predecessor's public ECI | 179.3 (174.4 to 186.2) | 176.3 (170.1 to 185.1) | 177.3 (172.7 to 184.4) | 174.8 (171.1 to 178.8) | 185.2 (179.6 to 193.7) | 194.8 (184.7 to 214.7) |
| Without the internal evidence: A alone (cap-v2.2's method, re-run today) | 179.6 (175.2 to 187.2) | 174.5 (169.8 to 183.5) | 177.7 (173.3 to 185.7) | 174.7 (171.1 to 178.7) | 184.9 (179.0 to 194.7) | 195.0 (184.3 to 214.8) |
| B alone: aeci-v3.2 through the bridge | 180.3 (175.5 to 186.2) | 178.8 (172.5 to 185.9) | 177.8 (173.6 to 183.9) | 174.8 (171.1 to 178.9) | 185.7 (180.8 to 192.9) | 194.7 (185.2 to 214.5) |
| Equal pool, with aeci-v3.2's case (a) weight set to 0 (it is already 0 in aeci-v3.2: same as published, redrawn) | 179.3 (174.4 to 186.2) | 176.3 (170.2 to 185.0) | 177.4 (172.8 to 184.5) | 174.8 (171.1 to 178.8) | 185.2 (179.7 to 193.8) | 194.8 (184.7 to 214.6) |
| Pool with weight 0.25 on B | 179.8 (175.3 to 186.9) | 175.5 (170.2 to 184.5) | 177.7 (173.4 to 185.2) | 174.8 (171.1 to 178.8) | 185.2 (179.4 to 194.2) | 194.9 (184.6 to 214.7) |
| Pool with weight 0.75 on B | 180.1 (175.4 to 186.4) | 177.8 (171.4 to 185.6) | 177.8 (173.5 to 184.2) | 174.8 (171.1 to 178.8) | 185.6 (180.4 to 193.3) | 194.8 (185.1 to 214.6) |

### 16.7 How cap-v2.5 and aeci-v3.2 reconcile

Every aeci-v3.2 number is pushed through the same bridge (with its error) and set beside cap-v2.5's public-ECI number for the same thing; cap-v2.5's medians are also mapped back to the post's AECI scale by the bridge's mean line. 'Consistent' means cap-v2.5's median, mapped back, is inside aeci-v3.2's 80% interval and the bridged aeci-v3.2 median is inside cap-v2.5's 80% interval. This check is partly circular: half of cap-v2.5's next-release draws are aeci-v3.2 through this same bridge, so 'consistent' is close to guaranteed; it shows the trend half does not pull the forecast outside aeci-v3.2's band, not that either model is right.

| Family | aeci-v3.2 graded mixture, AECI (80%) | Case (a) -> public ECI | Bridged, public ECI (80%) | Trend A (80%) | cap-v2.5 published (80%) | cap-v2.5 median on the AECI scale | Consistent |
|---|---|---|---|---|---|---|---|
| opus | 191.2 (184.2 to 199.1) | 186.3 -> 175.5 | 179.1 (173.5 to 185.3) | 179.6 (175.2 to 187.2) | 179.9 (175.4 to 186.6) | 192.33 | yes |
| sonnet | 190.1 (180.3 to 199.7) | 186.3 -> 175.5 | 178.2 (170.7 to 185.7) | 174.5 (169.8 to 183.5) | 176.7 (170.6 to 185.2) | 187.86 | yes |
| fable_mythos | 188.3 (182.3 to 196.1) | 186.3 -> 175.5 | 177.1 (172.1 to 183.3) | 177.7 (173.3 to 185.7) | 177.8 (173.5 to 184.7) | 189.38 | yes |

- opus: Consistent: cap-v2.5's median maps back to AECI 192.3, inside aeci-v3.2's 80% interval (184.2 to 199.1); the bridged aeci-v3.2 median (179.1 public ECI) is inside cap-v2.5's 80% interval.
- sonnet: Consistent: cap-v2.5's median maps back to AECI 187.9, inside aeci-v3.2's 80% interval (180.3 to 199.7); the bridged aeci-v3.2 median (178.2 public ECI) is inside cap-v2.5's 80% interval.
- fable_mythos: Consistent: cap-v2.5's median maps back to AECI 189.4, inside aeci-v3.2's 80% interval (182.3 to 196.1); the bridged aeci-v3.2 median (177.1 public ECI) is inside cap-v2.5's 80% interval.

Released frontier:

| Date | aeci-v3.2 released frontier, AECI (80%) | Bridged to public ECI (80%) | cap-v2.5 Anthropic frontier (80%) | cap-v2.5 minus bridged (medians) | Bridged median inside cap-v2.5 80% |
|---|---|---|---|---|---|
| 2026-12-31 | 183.6 (183.6 to 185.8) | 173.9 (171.5 to 176.6) | 174.8 (171.1 to 178.8) | 0.91 | yes |
| 2027-03-31 | 190.2 (183.6 to 196.5) | 178.2 (173.5 to 183.5) | 181.1 (176.3 to 187.5) | 2.88 | yes |
| 2027-06-30 | 197.5 (187.7 to 205.6) | 183.5 (176.3 to 190.1) | 185.4 (179.9 to 193.8) | 1.93 | yes |

End-2027 (aeci-v3.2 scenario): bridged 193.9 (183.1 to 204.6) against cap-v2.5 194.8 (184.8 to 214.7). aeci-v3.2 labels end-2027 a scenario; bridging it extrapolates about 32 AECI points above the bridge's highest model, so this row is shown, not relied on.

Today: the best known Anthropic model (Internal model Nov 2026, AECI 186.3) bridges to public ECI 175.53 (80% 173.26 to 177.8), against the best released model's 174.7 (Claude Opus 5.6). It is not added to the public frontier series.

**The 'looks 5-8 points low' note is gone because its cause is gone.** cap-v2.2's own-card AECI medians (next Opus 177.9, Fable/Mythos 182.5) were on each card's own fit, which refits stretch at the top; they could not see the internal models. This model makes no AECI forecast; the AECI view is aeci-v3.2's, and the public-ECI view uses the internal models through the bridge, so the two views are consistent by construction to the extent the table above shows. cap-v2.2's own-card predictions are superseded, not edited: they stay frozen and are graded under their original rules, recorded as cap-v2.2 with `superseded_by` aeci-v3.1 in the scorecard.

### 16.8 What moved

See section 17.5 for cap-v2.4 -> cap-v2.5. The move from cap-v2.3 to cap-v2.4 is in `CHANGELOG.md`.

### 16.9 Grading

- cap-v2.5's frozen predictions: `history/predictions_2026-12-24_cap-v2.5.json` (public ECI of the next model in each family, the graded benchmark, and Anthropic's released frontier on public ECI at 2026-12-31 and 2027-12-31), each with its resolution rule and expiry. `run.py` never overwrites a frozen snapshot.
- Graded on 2026-12-23: the next Opus and next Sonnet public-ECI predictions of cap-v2.2 and cap-v2.3, against Opus 5.6 (174.70) and Sonnet 5.6 (168.94). All four values fell inside the 80% intervals; both Sonnet medians were 4 to 5 points too high (`scorecard.csv`). These are two outcomes, not four.
- cap-v2.4's predictions (`history/predictions_2026-12-23_cap-v2.4.json`) stay open and are graded as cap-v2.4.
- cap-v2.3's other predictions (`history/predictions_2026-12-06_cap-v2.3.json`) stay open and are graded as cap-v2.3.
- cap-v2.2's other predictions (`history/predictions_2026-11-16_cap-v2.1.json`) stay open and are graded under their own rules, recorded as `graded_as` cap-v2.2; the four own-card AECI rows also carry `superseded_by` aeci-v3.1 (`history/supersessions.json`).
- The AECI model's predictions (aeci-v3.1 and aeci-v3.2) are graded by `capability/aeci/grade.py`, not here.

## 17. cap-v2.5's changes

### 17.1 Pre-registration

Written on 2026-12-24, before any cap-v2.5 forecast or fold comparison was run, and committed on its own.

**What was already known.** cap-v2.4's published output: P(next below predecessor) 11.8% for Opus (trend half A 7.3%, bridged half B 16.0%), slowdown share 62% in calendar 2027, and the end-2026 frontier prediction starting at 171.1 against a frozen record of 174.70. Rough arithmetic on those published numbers suggests change 1 brings Opus under the test's 10%, so passing that test is not evidence for the change. The two graded outcomes (Opus -0.9, Sonnet -5.2) are not used anywhere below.

**1. The bridged half learns the predecessor's public ECI.**

- The gap: A builds the next model as predecessor + a positive latent step + measurement noise, because no within-family step in the record is negative. B (aeci-v3.2's next-release distribution through the bridge) is never told the predecessor's public ECI, so the two halves of the pool rest on different assumptions about the same event.
- The change: condition B on the event A already assumes, that the next model's true ability is above its predecessor's, given what Epoch has observed. By Bayes, with y the next model's published ECI: p(y | order, predecessor) is proportional to p_B(y) x P(ability_next > ability_prev | y, predecessor).
- The uncertainty: ability_prev is a draw from Epoch's posterior for the predecessor. ability_next is y plus normal noise with the sd that A already uses for a new score (`LevelProcess.meas_sd`, the mean posterior sd of the last five record-setters at the origin). The two errors are treated as independent. Epoch's errors are positively correlated across models, so this makes the condition weaker, not stronger.
- How: draw y from B, draw the two abilities, keep y if the order holds, resample the kept draws to full size. Scores below the predecessor stay possible. There is no cut-off, no free parameter and no target.
- Where: every family that has a B half (Opus, Sonnet, Fable/Mythos), live and in every backtest fold. The predecessor is the family's last release with a public ECI before the origin; with none, B is unchanged. Haiku has no B half. A, the bridge, the pool weight (0.5) and aeci-v3.2 are unchanged.
- Considered and not chosen: carrying over the predecessor's own bridge residual (public ECI minus bridged AECI). It needs the predecessor's AECI on the post's scale, which Sonnet 5.6 does not have and Opus 5.6 has only for an early version, so it cannot be applied the same way to every family. The correlation of successive within-family residuals is reported as a diagnostic, not used.

**How change 1 is judged.**

- Folds: exactly cap-v2.3's shared next-release folds (section 16.1, rule 4), same origins, leads and seeds. Old (B, P) and new (B', P') are scored on the same draws: B' is resampled from B and P' uses P's own A/B choices, so differences are not simulation noise.
- Reported whatever they show: CRPS, 50/80/95% coverage and bias for A, B, B', P, P'; and paired CRPS differences P' - P and B' - B with 90% intervals (bootstrap over target models, 4000 draws).
- 'Clearly hurts' means the 90% interval of P' - P lies entirely above zero. Then the recommendation is against the change. 'Helps' means it lies entirely below zero. Anything else is 'no detectable difference', and the change rests on consistency between the halves, not on the backtest.
- cap-v2.3's selection rule is re-applied to A, B' and P' and followed.
- The regression test keeps its 10% limit for every family. If a family is still above it, that is reported and left failing.

**2. The slowdown check.**

- The scenario's definition says the multiplier falls 'within a year' of the issue date, so its phase-in completes 12 months after issue. The pace is therefore measured over the first full year after that: months 12 to 24 from the issue date. Reversion's phase-in is six months, so its own window is months 6 to 18 (reported; no test limit).
- The measure is otherwise the old one: share of slowdown paths whose record-line gain over that year is below the path's own pre-break pace. The limit stays 70%. Only these two windows are computed; if the slowdown share is not above 70%, the test stays failing.

**4. The issued frontier predictions.**

- The rule grades max(R, V): R is the record frozen at issue, V the largest first-published ECI among Claude releases dated after issue and on or before the target date (nothing if there are none). The issued prediction becomes the distribution of that quantity: the same draws of release dates, next models and later record-setters as the frontier path, with R fixed at its frozen value instead of drawn from Epoch's posterior.
- Order of operations: the horizon's calibration factor is applied as for the path, then every quantile is floored at R. A quantile of max(R, V) cannot be below R, so this follows from the rule. The chance that nothing beats R is published with the prediction as a point mass.
- The frontier path on the page keeps the current-scale uncertainty of the standing record and is labelled as such. No existing frozen prediction, rule or number changes.
- Checks: no quantile below R; every quantile at the target date equals the quantile recomputed from the draws; the point mass equals the share of paths in which nothing beats R.
- The next-model predictions are checked for the same mismatch: their rule has no frozen component, and the outcome is written down whatever it is.

**Attribution.** Changes are reported in this order: new inputs and date with v2.4's method, then change 1, then change 4. Seeds, priors, scenario weights and the correction are unchanged.


### 17.2 Change 1: the backtest

| Method | n | Bias | MAE | RMSE | CRPS | Cov 50% | Cov 80% | Cov 95% |
|---|---|---|---|---|---|---|---|---|
| A: trend (unchanged) | 14 | 0.95 | 1.77 | 2.03 | 1.31 | 0.50 | 1.00 | 1.00 |
| B, cap-v2.4 | 14 | 0.84 | 1.49 | 1.78 | 1.27 | 0.86 | 1.00 | 1.00 |
| B, cap-v2.5 | 14 | -0.18 | 1.26 | 1.48 | 1.08 | 0.71 | 1.00 | 1.00 |
| P, cap-v2.4 | 14 | 0.91 | 1.30 | 1.60 | 1.16 | 0.86 | 1.00 | 1.00 |
| P, cap-v2.5 (published) | 14 | 0.47 | 1.21 | 1.47 | 1.10 | 0.71 | 1.00 | 1.00 |

| New | Old | Folds | Targets | Mean CRPS difference | 90% low | 90% high | Folds new better |
|---|---|---|---|---|---|---|---|
| P | P_old | 14 | 12 | -0.06 | -0.14 | 0.02 | 10 |
| B | B_old | 14 | 12 | -0.19 | -0.43 | 0.01 | 9 |

**Result: no detectable difference.** Pre-registered: 'hurts' if the 90% interval of CRPS(P) - CRPS(P_old) is entirely above zero, 'helps' if entirely below, otherwise no detectable difference. The change therefore rests on the two halves of the pool making the same assumption, not on proven skill. The folds are few and overlap in time, and share the hindsight limits of section 16.3.

Releases below their predecessor in the 13 folds that have one: 0 observed; expected 1.54 under cap-v2.4's pool and 0.55 under cap-v2.5's (A 0.46, B 2.62 -> 0.65). That no release has ever scored lower is the same fact the condition assumes, so this is not independent support.

Diagnostic, not used: correlation of successive within-family bridge residuals, all history 0.4 (n = 13 pairs); last 24 months, the live bridge -0.22 (n = 10 pairs).

| Target | Lead (mo) | Actual | Predecessor | Share of B draws kept | Error, v2.4 | Error, v2.5 | CRPS, v2.4 | CRPS, v2.5 | P(below), v2.4 | P(below), v2.5 |
|---|---|---|---|---|---|---|---|---|---|---|
| Opus 4 | 1 | 143.14 | 125.91 | 1.00 | 0.49 | 0.48 | 1.44 | 1.43 | 0.00 | 0.00 |
| Opus 4.1 (no thinking) | 1 | 144.23 | 143.14 | 0.76 | -1.31 | -1.67 | 0.86 | 1.06 | 0.12 | 0.04 |
| Sonnet 4.5 | 1 | 147.14 | 142.00 | 0.90 | 0.26 | -0.13 | 1.17 | 1.15 | 0.06 | 0.02 |
| Sonnet 4.5 | 3 | 147.14 | 142.00 | 0.94 | 0.02 | -0.17 | 0.82 | 0.80 | 0.03 | 0.01 |
| Opus 4.5 | 1 | 151.12 | 144.23 | 0.89 | 1.92 | 1.64 | 1.28 | 1.15 | 0.06 | 0.02 |
| Opus 4.5 | 3 | 151.12 | 144.23 | 0.86 | 2.13 | 1.40 | 1.59 | 1.42 | 0.08 | 0.03 |
| Opus 4.6 | 1 | 155.96 | 151.12 | 0.67 | 2.43 | 1.93 | 1.47 | 1.16 | 0.16 | 0.05 |
| Opus 4.7 | 1 | 156.92 | 155.96 | 0.63 | -1.46 | -2.11 | 1.00 | 1.38 | 0.20 | 0.06 |
| Opus 4.8 | 1 | 159.60 | 156.92 | 0.78 | 0.38 | -0.25 | 0.76 | 0.77 | 0.16 | 0.07 |
| Fable 5 | 1 | 163.62 | - | 1.00 | 3.24 | 3.24 | 1.84 | 1.84 | - | - |
| Opus 5 | 1 | 164.26 | 159.60 | 0.74 | 1.76 | 1.14 | 1.08 | 0.83 | 0.14 | 0.05 |
| Fable 5.1 | 1 | 166.26 | 163.62 | 0.43 | 0.10 | -0.85 | 1.02 | 0.81 | 0.29 | 0.09 |
| Opus 5.5 | 1 | 168.29 | 164.26 | 0.67 | 1.50 | 0.92 | 0.99 | 0.74 | 0.18 | 0.08 |
| Fable 5.2 | 1 | 172.09 | 166.26 | 0.89 | 1.21 | 0.96 | 0.97 | 0.88 | 0.05 | 0.03 |

Chance that the next model scores below its predecessor, live:

| Family | cap-v2.4 | New inputs only | cap-v2.5 | Trend half | Bridged half, before | Bridged half, after |
|---|---|---|---|---|---|---|
| opus | 11.8% | 11.7% | 6.7% | 7.1% | 16.0% | 6.2% |
| sonnet | 5.8% | 5.7% | 3.6% | 5.7% | 5.6% | 1.5% |
| haiku | 0.4% | 0.4% | 0.4% | 0.4% | - | - |
| fable_mythos | 7.1% | 7.0% | 3.8% | 4.2% | 9.9% | 3.6% |

### 17.3 Change 2: the scenario check

| Scenario | Phase-in (years) | Window | Median gain | Pre-break pace | Share of paths below it |
|---|---|---|---|---|---|
| slowdown | 1.00 | 2027-12-24 to 2028-12-24 | 8.10 | 14.60 | 97.5% |
| reversion | 0.50 | 2027-06-25 to 2028-06-24 | 14.20 | 14.60 | 54.9% |

The test asks for more than 70% of slowdown paths. Reversion is reported, not tested. The scenarios themselves did not change.

### 17.4 Change 4: what the frontier predictions predict

Issued predictions follow the grading rule: the larger of the record frozen at issue and the first public ECI of later Claude releases, so they cannot fall below the record. The path (chart, headline table) also carries the uncertainty of the record itself on today's scale, because Epoch refits every model; its range can start below the record.

| Date | Chance the record stands | Issued prediction (80%) | 95% | Path on today's scale (80%) |
|---|---|---|---|---|
| 2026-12-31 | 96.7% | 174.70 (174.70 to 174.70) | 174.7 to 175.98 | 174.81 (171.12 to 178.83) |
| 2027-12-31 | 0.0% | 194.82 (184.82 to 214.65) | 181.21 to 234.04 | 194.82 (184.84 to 214.65) |

**Next-model predictions, checked.** Their rule is the first public ECI Epoch publishes for the model, with no frozen record in it, so they have no such mismatch. Epoch's refits do shift the scale a little before the model is scored (the 256 models in both of the last two downloads moved by -0.35 on average, sd 0.78); the forecast has no separate term for that.

### 17.5 What moved, cap-v2.4 -> cap-v2.5

The same quantity at each step: cap-v2.4 as published; cap-v2.4's method on today's inputs and date; plus change 1 (the bridged half learns the predecessor's public ECI); plus change 4 (issued frontier predictions follow the grading rule).

| Quantity | cap-v2.4 | New inputs and date | + change 1 = cap-v2.5 | Issued (change 4) |
|---|---|---|---|---|
| Next opus | 179.3 (174.3 to 186.1) | 179.3 (174.4 to 186.2) | 179.9 (175.4 to 186.6) | same |
| Next sonnet | 176.2 (170.0 to 185.0) | 176.3 (170.1 to 185.1) | 176.7 (170.6 to 185.2) | same |
| Next haiku | 175.4 (165.4 to 199.8) | 175.5 (165.4 to 200.0) | 175.5 (165.4 to 200.0) | same |
| Next fable_mythos | 177.3 (172.7 to 184.3) | 177.3 (172.7 to 184.4) | 177.8 (173.5 to 184.7) | same |
| Anthropic frontier, 2026-12-31 | 174.8 (171.1 to 178.8) | 174.8 (171.1 to 178.8) | 174.8 (171.1 to 178.8) | 174.7 (174.7 to 174.7) |
| Anthropic frontier, 2027-12-31 | 194.8 (184.7 to 214.7) | 194.8 (184.7 to 214.7) | 194.8 (184.8 to 214.7) | 194.8 (184.8 to 214.7) |
| Anthropic frontier, 2028-12-31 | 212.8 (194.7 to 262.0) | 212.8 (194.7 to 261.9) | 212.8 (194.7 to 261.9) | none issued |
| Anthropic frontier, 2030-12-31 | 245.7 (211.7 to 363.8) | 245.7 (211.7 to 363.7) | 245.7 (211.7 to 363.7) | none issued |

- Version: cap-v2.4 (as of 2026-12-23) -> cap-v2.5 (as of 2026-12-24). Four changes; priors, scenario weights, seed, bridge and correction are the same. The pre-registered rule picks P again.
- The half of the forecast that carries the internal models now knows the previous model's public ECI. Chance that the next model scores below its predecessor: Opus 11.8% -> 6.7%, Sonnet 5.8% -> 3.6%, Haiku 0.4% -> 0.4%, Fable/Mythos 7.1% -> 3.8%.
- The frozen frontier predictions now follow their own grading rule, so they cannot fall below the record (Claude Opus 5.6, 174.70). End of 2026: 174.7 (174.7-174.7), was 174.8 (171.1-178.8). The chart's path still can, because Epoch re-scores every model.
- The slowdown scenario is checked over the year after it has fully set in (2027-12-24 to 2028-12-24), not over calendar 2027.
- Benchmark scores from Epoch's hub, Artificial Analysis and Vals were refreshed on 2026-12-24; LMArena could not be read and is still from November 2026. New index versions are separate benchmarks. Epoch's ECI files had not changed since cap-v2.4.
- Next Opus public ECI: 179.3 (174.3-186.1) -> 179.9 (175.4-186.6); with new inputs only, 179.3.
- Next Sonnet public ECI: 176.2 (170.0-185.0) -> 176.7 (170.6-185.2); with new inputs only, 176.3.
- Next Haiku public ECI: 175.4 (165.4-199.8) -> 175.5 (165.4-200.0); with new inputs only, 175.5.
- Next Fable/Mythos public ECI: 177.3 (172.7-184.3) -> 177.8 (173.5-184.7); with new inputs only, 177.3.
- Anthropic frontier path, 2026-12-31: 174.8 (171.1-178.8) -> 174.8 (171.1-178.8); with new inputs only, 174.8.
- Anthropic frontier path, 2027-12-31: 194.8 (184.7-214.7) -> 194.8 (184.8-214.7); with new inputs only, 194.8.
- Anthropic frontier path, 2028-12-31: 212.8 (194.7-262.0) -> 212.8 (194.7-261.9); with new inputs only, 212.8.
- Anthropic frontier path, 2030-12-31: 245.7 (211.7-363.8) -> 245.7 (211.7-363.7); with new inputs only, 245.7.
- cap-v2.4's, cap-v2.3's and cap-v2.2's other predictions stay open and are graded under their own rules.
