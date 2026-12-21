# Capability forecast: changes

## aeci-v3.2, 2026-12-21 (the AECI view only; cap-v2.3 not re-run)

Opus 5.6 and Sonnet 5.6 shipped on 2026-12-21. The release forecast retired its Opus pause overlay, and aeci-v3.1's code could not run without it.

- No overlay, no pause variant. The code still supports one.
- The live released frontier starts at 183.6: Opus 5.6, early version (Model 6); released model not separately valued. It is a floor only, not in the fits or backtests. Sonnet 5.6 has no value.
- The November internal model (186.3) no longer counts as a possible release, because Anthropic says it does not plan to deploy it publicly.
- Seed, candidates, selection and offsets are unchanged; the backtest tables are byte-identical.

| Median (80%) | aeci-v3.1 | aeci-v3.2 |
|---|---|---|
| Internal frontier, 2027-03-31 | 196.7 (190.6-201.9) | 196.7 (190.3-202.2) |
| Internal frontier, 2027-06-30 | 204.6 (195.9-212.0) | 204.7 (196.0-212.7) |
| Released frontier, 2027-03-31 | 189.7 (184.0-196.0) | 190.2 (183.6-196.5) |
| Released frontier, 2027-06-30 | 197.3 (187.9-205.1) | 197.5 (187.7-205.6) |

New predictions are frozen in `aeci/history/predictions_2026-12-21_aeci-v3.2.json`. v3.1's file is unedited and stays open: its next Opus and next Sonnet are Opus 5.6 and Sonnet 5.6. Reasons and sensitivities: `aeci/METHODS.md` section 9, items 18-23.

**Why cap-v2.3 was not re-run.** Its trend method starts each family from the last model with a public ECI. Epoch has none for Opus 5.6 or Sonnet 5.6 in this repo, so a re-run would forecast the next Opus from Opus 5.5 as if 5.6 had not shipped. Bridging 183.6 to public ECI as a stand-in would be a new method, and Sonnet 5.6 has nothing to bridge. Its outputs and open predictions are untouched, so `capability/run.py --check` fails until it is re-run.

## cap-v2.3, 2026-12-06 (approved by the owner the same day)

One capability forecast, two views: public ECI (cap-v2.3, default) and AECI (aeci-v3.1, Dec 4 post fit).

**Structure**

- cap-v2.2's AECI own-card layer and its Nov 6 mapping are superseded by aeci-v3.1. cap-v2.3 forecasts no AECI; it reads `aeci/output/aeci_forecast.json` as an input. aeci-v3.1 stays its own module with its own grading.
- New: a pre-registered bridge from AECI on the post's fit to public ECI (`capmodel/bridge.py`; leave-one-out-checked in range, extrapolated above 179.4), and an internal-evidence layer (`capmodel/v23.py`) that pushes aeci-v3.1's next-release distributions through it. The pre-registration was committed on its own before any comparison (`capmodel/prereg_v23.py`, commit "pre-register the bridge form and the selection rule").
- Replaced: the 'with Model 4' what-if (`capmodel/variant.py`) by an 'Internal models: in / out' control. 'In' (published, graded) uses the bridged aeci-v3.1 distributions; 'out' is the trend method alone, with full series (`v23.internal_models_out`), display only and labelled a what-if. Model 4's own trend channel is not carried forward.
- The public-ECI trend engine (level process, scenarios, weights, correction, benchmarks) is unchanged and re-run on 2026-12-06.

**Records**

- cap-v2.2's output is archived unedited at `history/capability_forecast_v2.2_superseded.json`; its frozen predictions file is unedited.
- `history/supersessions.json` (append-only) marks cap-v2.2's four own-card AECI predictions as superseded by aeci-v3.1. They are still graded under their original rule, recorded as `graded_as` cap-v2.2 with `superseded_by` aeci-v3.1. cap-v2.2's public-ECI and HLE predictions are not superseded and stay graded as cap-v2.2.
- New frozen predictions: `history/predictions_2026-12-06_cap-v2.3.json` (next-release public ECI per family, HLE, and Anthropic's released frontier at 2026-12-31 and 2027-12-31).
- `grade.py`: `graded_as`, `superseded_by` and `target_date` columns; frontier predictions; checks the frozen file's hash before grading a supersession. `scorecard.csv` had no rows, so its header changed without loss.

**Numbers (public ECI, median and 80%)**

| | cap-v2.2 | Old method re-run today (internal models out) | cap-v2.3 (in) | Change: re-run / internal models |
|---|---|---|---|---|
| Next Opus | 173.9 (169.9-181.1) | 174.7 | 175.6 (171.1-181.0) | +0.8 / +0.9 |
| Next Sonnet | 173.1 (168.5-182.3) | 172.9 | 174.1 (168.5-181.8) | -0.2 / +1.2 |
| Next Haiku | 175.2 (165.3-198.7) | 175.6 | 175.6 (165.6-200.3) | +0.4 / 0.0 |
| Next Fable/Mythos | 178.4 (174.1-186.4) | 178.6 | 177.6 (173.7-184.7) | +0.2 / -0.9 |
| Anthropic frontier, end-2026 | 174.7 (171.7-178.4) | 174.8 | 175.6 (171.9-180.1) | +0.2 / +0.7 |
| Anthropic frontier, end-2027 | 194.7 (184.1-215.2) | 195.3 | 195.2 (184.5-215.6) | +0.6 / -0.1 |
| Anthropic frontier, end-2030 | 245.9 (212.1-370.6) | 246.8 | 246.8 (212.1-373.4) | +0.9 / 0.0 |

The "cap-v2.2's own-card AECI medians look 5-8 points low" notes are gone from the outputs and pages: the own-card layer that caused them is superseded, and on public ECI the November internal model bridges to about 176.4, inside cap-v2.2's and cap-v2.3's next-Opus intervals.

**Untested, and what the checks do not show**

- The 14-fold selection comparison had no case (a) (the 'November model ships' half of the live Opus and Fable forecasts) and used after-the-fact scales: it tests aeci-v3.1's trend through the bridge, optimistically, not the internal models.
- The reconciliation is partly circular: half of the published draws are aeci-v3.1 through the same bridge, so 'consistent' is close to guaranteed.
- Intervals look too wide in the backtests: 80% coverage 14/14 for every candidate on the shared folds (P's 50% coverage 0.86) and 1.00 on the frontier at 3, 6 and 12 months.
- The review of v2.3 and the fixes: `research/06-independent-review-v2.3.md`.


The internal models were published on 2026-12-04, after every backtest origin; their effect on the numbers above (next Opus +0.9, Sonnet +1.2, Fable/Mythos -0.9, frontier end-2026 +0.7 against the trend-only forecast) is a disclosed judgement (METHODS 16.6).
