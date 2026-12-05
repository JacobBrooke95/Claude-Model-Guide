# AECI forecast model (aeci-v2)

A forecast of Anthropic's capability index (AECI), as of 2026-12-05. Every number is on one scale: the AECI fit in Anthropic's post of 2026-12-04 (Jared Kaplan, "Measuring model capabilities for pacing the frontier", Figure 2). The post's figures embed their data tables, so this module uses Anthropic's own values: 18 released models, 3 internal models with pretraining loss, and OpenAI's models.

- Methods, pre-registration, every backtest table, review outcomes, limitations: [METHODS.md](METHODS.md).
- The reviews: `research/`. Both rounds are scripted audits by the worker that built the model, **not** an independent reviewer: the Agent tool the brief named was not available to it. **Run an independent review before the site publishes this.**
- Output for the site: `output/aeci_forecast.json`.

```
python3 capability/aeci/run.py                 # everything, about 1.5 minutes
python3 capability/aeci/run.py --check         # are the outputs current? strict JSON, ordered quantiles, frozen predictions
python3 capability/aeci/run.py --check --rerun # full re-run, compared number by number with the committed JSON
python3 -m pytest capability/aeci/tests -q
python3 capability/aeci/grade.py               # grade the frozen predictions once values are published
```

## Headline (the post's scale)

Where things stand: the internal frontier is 186.3 (the internal model of Nov 2026). The released frontier is 179.4 (Fable 5.2).

| | 2026-12-31 | 2027-03-31 | 2027-06-30 | 2027-12-31 |
|---|---|---|---|---|
| Internal frontier, median (80%) | 188.9 (186.3-192.6) | 196.7 (190.6-201.9) | 204.6 (194.9-213.3) | 220.5 (195.9-254.0) |
| Released frontier, median (80%) | 185.5 (179.4-186.3) | 191.4 (186.3-197.5) | 200.1 (192.0-207.6) | 215.7 (195.6-244.3) |

End-2027 lies slightly beyond the longest tested horizon (12 months). Values above about 200 also go beyond the index itself: the post says many of its benchmarks are saturating.

| Next release | Median | 80% | 95% | Median date | P(at least 186.3) |
|---|---|---|---|---|---|
| Opus (model line) | 186.2 | 181.8-190.4 | 178.9-195.9 | 2026-12-27 | 0.48 |
| Opus (judgement overlay, release pause) | 186.3 | 181.9-191.8 | 179.0-197.5 | 2027-01-10 | 0.51 |
| Sonnet | 185.8 | 178.6-191.7 | 172.2-198.0 | 2027-01-11 | 0.41 |
| Fable / Mythos | 186.3 | 182.7-194.4 | 179.3-201.2 | 2027-02-01 | 0.58 |
| Haiku | 192.0 | 178.2-215.5 | 172.8-236.9 | 2027-07-11 | 0.68 |

What drives these numbers: the Nov internal model already sits at 186.3. A release usually ships 3-48 days after the internal model it comes from, and sits at or below the internal frontier. Because of the pause in the 11-30 essay, half the paths freeze the first post-pause Opus, Fable and Sonnet at the level of the internal frontier on 2026-11-30. Sonnet and Haiku sit below the frontier by offsets that rest on mapped card values. Haiku's next release is about seven months away, beyond any tested lead.

## Model

- **Internal frontier**: an equal-weight ensemble of seven pre-registered candidates: trailing-12-month line, piecewise line with an unknown changepoint, local linear trend, Gaussian process, logistic, record-breaking process, and a loss-leading model. The ensemble was kept by the pre-registered rule: no candidate beat it by 10% with a bootstrap interval below zero. Beyond six months the band is widened by a calibration factor of 2.35 at 12 months, the factor that minimises CRPS.
- **Released frontier and next releases**: a structural coupling of the internal path, the release forecaster's date distribution (`forecast/output/forecast.json`), the observed internal-to-public lags, and family offsets below the frontier.
- **Acceleration**: an explicit prior over hold / revert / compound (0.40 / 0.35 / 0.25), with a sensitivity table. Under that table the end-2027 median runs from 211 (revert only) to 241 (compound only), and the prior gives 221. The 11-30 essay enters as evidence about release timing and pretraining, not as a capability brake. A pretraining-delay sensitivity (no new base model until April 2027) lowers the loss model's end-2027 median from 211 to 207.

## Backtests (rolling monthly origins from 2024-11, every fold)

Internal frontier, CRPS (lower is better), n folds with distinct targets in brackets:

| | 3 months (23; 12) | 6 months (20; 11) | 12 months (14; 9) |
|---|---|---|---|
| Ensemble | 2.44 | 3.53 | 7.67 (80% coverage 0.36 before calibration) |
| Two-line rule (last value + 12-month slope x elapsed) | 2.43 | 3.37 | 7.03 |
| Naive last value | 5.37 | 10.37 | 21.87 |

What the data can and cannot distinguish:

- The ensemble is **no better than the two-line rule**. The paired CRPS difference, pooled over horizons, is +0.27 with a 90% interval of [-0.01, 0.59]. At 12 months the ensemble is worse.
- No trend candidate can be told apart from another with about 21 points, except that GP, LLT and the loss model are worse.
- A logistic with its ceiling forced to saturate loses clearly (CRPS 6.53 against 4.55).
- Every 12-month fold under-predicts by 8-12 points. Those folds all straddle the 2025-26 acceleration, so they cover one episode.
- Next releases, with the release date given: the structural model's RMSE is 2.9 / 3.2 at leads of 1 / 3 months, against 3.8 / 5.5 for the two-line rule. The two tie at 1 month and the structural model is better at 3 months (paired |error| difference -2.1, 90% interval [-3.7, -0.6]). Its 80% coverage is 0.85 / 0.75.
- Released frontier: with release dates given, the structural model ties the released-only ensemble. With modelled cadence it loses at 6-12 months (pooled CRPS +0.85, 90% interval [0.23, 1.58]). That is why `fan.released_statistical` is published next to it.

Scale drift: each card refit has stretched the recent top by 1.2-1.9x relative to the previous card. The post's fit and the Nov 6 card fit are nearly the same scale (slope 1.06, residual sd 0.7). Grading therefore maps any later fit onto the post's scale through the models both fits share.

## Finding about cap-v2.2 (not changed)

cap-v2.2's open own-card AECI predictions (issued 2026-11-16) for the next Opus are a median of 177.9 (80% 171.6-186.8). For the next Fable/Mythos they are 182.5 (175.6-192.2). Those predictions sit on each card's own fit. On the post's scale, which is within about a point of the Nov 6 fit, the Nov internal model is 186.3. If the next Opus is that model or a later checkpoint, its own-card value lands near or above cap-v2.2's 80% upper bound for Opus. Refits so far have raised recent models, so the value would more likely land above that bound than below it. So cap-v2.2's own-card medians look 5-8 points low in light of the internal models. Its graded records are left as they are.

## Frozen predictions

`history/predictions_2026-12-05_aeci-v2.json` covers four things: the next Opus (model line and overlay), Sonnet, Fable and Haiku release, and the internal and released frontier at 2026-12-31, 2027-03-31, 2027-06-30 and 2027-12-31. Each prediction carries a resolution rule and an expiry. v1's file is marked superseded and is never graded. To grade, add rows to `data/resolutions.csv`, plus the new fit's overlap values in `data/new_fits.csv` for anything not on the post's scale, then run `grade.py`.

## Limitations

- About 21 points, all on a scale fitted after the fact.
- The 12-month behaviour is learnt from one regime change.
- Internal models are disclosed only for August-November 2026.
- Sonnet and Haiku rest on mapped values.
- The pause freeze share (0.5) and the regime weights are judgements; both have sensitivity tables.
- The reviews were not independent.

## Files

`aecimodel/` holds the code: data, candidates, backtest, structural, mapping, vintage, scenarios, releases, pipeline, report and fetch_post. The other files:

- `run.py` and `grade.py`.
- `tests/test_aeci.py`.
- `data/` and `data/raw/post_2026-12-04_figures.csv`: the series and their provenance (METHODS section 1).
- `output/aeci_forecast.json`, `output/backtest_folds.csv` and `output/backtest_next_release.csv`.
- `history/`.
- `research/`, with the review scripts in `research/review-scripts/`.
