# AECI forecast model (aeci-v3.3)

A forecast of Anthropic's capability index (AECI), as of 2026-12-27, on one scale: the AECI fit in Anthropic's post of 2026-12-04 (Jared Kaplan, "Measuring model capabilities for pacing the frontier", Figure 2). The post embeds its figure data, so this module uses Anthropic's own values: 18 released models, 3 internal models with pretraining loss, and OpenAI's models.

- [METHODS.md](METHODS.md) holds the pre-registration, every backtest table, the deviations from the pre-registration (section 9), the review outcomes and the limitations.
- Reviews are in `research/`. Rounds 1-2 were scripted self-audits. Round 3 (`03-independent-review.md`) is an independent review, answered finding by finding in `04-response-v3.md`. Round 4 (`05-independent-verification-v3.md`) verified v3 and led to v3.1 (the Sonnet case weight). v3.2 (METHODS section 9, items 18-23) updates v3.1 for the releases of 2026-12-21; v3.3 (item 24) only refreshes its inputs. Neither has been independently reviewed.
- The site should show the five sentences in `display.caveats` next to the charts.
- Output for the site: `output/aeci_forecast.json`. Its `display` block says how to draw the fans: the main chart runs to 2027-06-30, end-2027 appears only as a labelled scenario, and values are capped at 200 with a marker.

```
python3 capability/aeci/run.py                 # everything, about 2 minutes
python3 capability/aeci/run.py --check         # read-only: outputs current, strict JSON, ordered quantiles, frozen predictions
python3 capability/aeci/run.py --check --rerun # read-only full re-run, compared number by number
python3 -m pytest capability/aeci/tests -q
python3 capability/aeci/grade.py               # grade the frozen predictions once values are published
```

## Re-running (a deliberate, reviewed step)

The daily forecast run never re-runs this model; on a release day it only runs `grade.py` (forecast/DAILY_RUNBOOK.md, section 13). A re-run changes the published fans and next-release numbers, so it is done by hand and reviewed:

1. Update the inputs (`data/`, and the sources listed in `metadata.sources`), then run `python3 capability/aeci/run.py` (about 2 minutes) and `python3 -m pytest capability/aeci/tests -q`.
2. Read the diff of `output/aeci_forecast.json` and check `python3 capability/aeci/run.py --check`. If the predictions change, freeze a new `history/predictions_<date>_<version>.json`, and bump `model_version`. Mark the old file superseded (never re-graded) only if it was replaced before its events could resolve; once a predicted model has shipped, leave the old file open and give the new predictions for that family new ids (`next_opus_after_5_6`), because `resolutions.csv` is keyed on the id.
3. Rebuild the site: `python3 scripts/build-site-data.py`, which copies the fans, headline, next-release cases and `display` rules into the generated `aeci-forecast` blocks of `claude-models.html` and `capability-forecast.html` (the pages never fetch the JSON). `python3 scripts/build-site-data.py --check` must pass before committing; the pre-commit hook runs it.
4. Look at both pages on desktop and phone before pushing.

## Headline (on the post's scale)

Today the internal frontier is 186.3 (the internal model of Nov 2026) and the released frontier is 183.6: **Opus 5.6, early version (Model 6); released model not separately valued**. It is read off a figure in Anthropic's 2026-12-10 working paper (about ±0.2), on the post's fit. It only sets the floor of the live released paths; it is not in the fitted series or the backtests. Sonnet 5.6 has no value.

| | 2026-12-31 | 2027-03-31 | 2027-06-30 | 2027-12-31 (scenario) |
|---|---|---|---|---|
| Internal frontier, median (80%) | 188.7 (186.3-192.4) | 196.7 (190.2-202.2) | 204.6 (195.9-212.6) | 219.9 (206.7-235.8) |
| Released frontier, median (80%) | 183.6 (183.6-185.7) | 190.1 (183.6-196.3) | 197.4 (187.7-205.4) | 211.6 (196.9-225.6) |

**The internal band is published uncalibrated, and in backtests it ran low.** The ensemble's median was low by +0.9 / +3.2 / +10.0 points at 3 / 6 / 12 months, and its 80% band covered 0.78 / 0.70 / 0.36. The 12-month errors ranged from 0.6 to 19.9 (mean 10.0). They all come from one episode, the 2025-26 acceleration.

v2 widened the band by a factor of 2.35 at 12 months. v3 drops that: a symmetric widening lowers the side the backtest never missed, and the factor was fitted in-sample. This deliberately breaks the pre-registered calibration rule; see METHODS section 9, items 4 and 11.

**The released frontier is an equal-weight mixture of two models:**
- a structural model: the internal path, the release forecaster's dates with correlated families (ρ = 0.5), the internal-to-public lags, and family offsets;
- a released-only statistical ensemble.

The structural model lost to the statistical one in backtests at 6-12 months, which is why it is not shown alone. The live structural variant (forecaster dates, correlated families) has not been backtested.

Joint P(any release) is 0.03 by 2026-12-31, 0.47 by 2027-01-31 and 0.93 by 2027-03-31. The forecaster's own aggregates, 0.04 / 0.59 / 0.99, assume the families are independent. There is no pause variant: the overlay was retired when Opus 5.6 shipped.

## Next releases

| Family | After | Median (80%) | Median date |
|---|---|---|---|
| Opus | Opus 5.6 (183.6, early version) | 191.2 (184.3-199.0) | 2027-03-10 |
| Fable / Mythos | Fable 5.2 (179.4) | 188.4 (182.4-196.6) | 2027-02-04 |
| Sonnet | Sonnet 5.6 (no value) | **189.9 (180.5-199.6), low confidence** | 2027-03-25 |

- The values are thin: five offsets for Opus/Fable (two of them zeros) and three 2026 offsets for Sonnet.
- v3.1's case (a), the Nov internal model shipping as is at 186.3, now has weight 0: Anthropic says it has not deployed that model publicly and does not plan to. At the old weight of 0.5 the next Fable would be 186.3 (184.7-193.3).
- The next Sonnet may run high. Sonnet 5.6's card calls it "very similar to Claude Opus 5.5" but gives no AECI on this scale, so the offsets do not reflect it.
- **Haiku is not published as a number.** It appears only as an offset below the internal frontier at its release: median 10.3, 80% 3.0-16.1, from two observations. Its median date is 2027-07-10.
  - The frozen `next_haiku_offset` can resolve only if Anthropic discloses its internal frontier again.
  - It will probably expire unresolved on 2028-06-30.

## Backtests (rolling monthly origins from 2024-11; every fold reported)

Internal frontier, CRPS (n folds; distinct targets):

| | 3 months (23; 12) | 6 months (20; 11) | 12 months (14; 9) |
|---|---|---|---|
| Ensemble | 2.44 | 3.53 | 7.67 |
| Two-line rule | 2.43 | 3.37 | 7.03 |
| Naive last value | 5.37 | 10.37 | 21.87 |

- The ensemble is **no better than the two-line rule**. The pooled paired difference is +0.27 [−0.03, 0.57]. At 12 months the ensemble is worse, +0.64 [0.48, 1.66], but it won 4 of 14 folds and those folds cover one episode, so this is weakly supported.
- A forced-saturation logistic loses clearly: CRPS 6.53 against 4.55 for the ensemble.
- **Next releases, release date given:** structural RMSE is 2.9 / 3.2 at leads of 1 / 3 months, against 3.8 / 5.5 for the two-line rule. The two tie at 1 month; the structural model is better at 3 months.
- **Released frontier:** with release dates given, the structural model is not distinguishable from the released-only ensemble at 3-6 months and is worse at 12 months (+0.94 [0.65, 1.30]). With modelled cadence it is worse overall (+0.85 [0.22, 1.57]).
- **Measurement break.** Unreleased models appear in the post only from Aug 2026. Dropping them lowers the trailing slope from 32.4 to 28.9 per year, and the end-2027 median from 219.9 to 212.1 (`released_only_sensitivity`).
- **Scale drift.** Each card refit stretched the recent top by 1.2-1.9×, so backtest skill on this after-the-fact scale is optimistic.

## Grading

Three frozen files are open:
- `history/predictions_2026-12-05_aeci-v3.1.json`, unedited. Its `next_opus` (model line and pause dates) and `next_sonnet` are about Opus 5.6 and Sonnet 5.6, which shipped on 2026-12-21. They are not graded yet: neither released model has a value.
- `history/predictions_2026-12-21_aeci-v3.2.json`. Its `next_opus_after_5_6` and `next_sonnet_after_5_6` are about the releases after those.
- `history/predictions_2026-12-27_aeci-v3.3.json`. Same events and ids as v3.2's file, so one resolution grades both.

Other ids are shared because they name the same event, so one resolution grades every file that has it. Each file covers:
- the next Opus, Sonnet and Fable releases, each with a qualifying-release definition;
- the Haiku offset;
- the internal and released frontier at 2026-12-31, 2027-03-31, 2027-06-30 and 2027-12-31.

The v1, v2 and v3 files are marked superseded and are never graded.

`grade.py` maps a later fit onto the post's scale using every model the two share:
- with 4 or more shared models, an affine map;
- with 1-3, an anchor on the shared models with distances divided by a stretch prior of 1.15, because refits have stretched the recent top, so a plain shift would err one way; the sd grows with distance from the anchor;
- with none, the prediction stays open until it expires.

A problem with one prediction never stops the run. A frontier prediction is graded as the maximum over one resolution row per model, each from its own fit.

## Finding about cap-v2.2 (not changed)

cap-v2.2's open own-card AECI predictions put the next Opus at a median of 177.9 (80% 171.6-186.8) and Fable/Mythos at 182.5. The Nov internal model is 186.3 on the post's scale, which is within about a point of the Nov 6 fit. If the next Opus is that model or a later checkpoint, its card value lands near or above cap-v2.2's upper bound. So cap-v2.2's own-card medians look 5-8 points low. Its records are left unchanged.

**Resolved in cap-v2.3 (2026-12-06).** cap-v2.2's own-card layer is superseded by this model: cap-v2.3 issues no AECI forecast, takes its AECI view from `output/aeci_forecast.json`, and carries this model's next-release distributions onto public ECI through a bridge (`../README.md`, `../METHODS.md` section 16). cap-v2.2's own-card predictions stay frozen and are still graded under their original rules (`../history/supersessions.json`). Nothing in this module changed. cap-v2.3 still uses v3.1's output (archived at `history/aeci_forecast_v3.1_superseded.json`); it has not been re-run on v3.2 (`../CHANGELOG.md`).

## Limitations

- About 21 points, all on a scale fitted after the fact.
- The 12-month behaviour comes from one episode, and that bias is stated rather than corrected.
- Internal models are disclosed only for Aug-Nov 2026.
- Sonnet and Haiku rest on mapped values; Haiku 5.5 now matches the site's 168.6.
- The released starting point is an early version of Opus 5.6, read off a figure.
- ρ, dropping case (a) and the regime weights are judgements, each with a sensitivity table. The end-2027 median runs from 211 (revert only) to 241 (compound only).
- Above about 200 the index itself is an extrapolation.

## Files

- `aecimodel/`: the code (data, candidates, backtest, structural, releases, mapping, vintage, scenarios, pipeline, report, fetch_post).
- `run.py`, `grade.py`, `tests/test_aeci.py`.
- `data/`, including `raw/post_2026-12-04_figures.csv`, `resolutions.csv` and `new_fits.csv`.
- `output/`.
- `history/`.
- `research/` and `research/review-scripts/`.
