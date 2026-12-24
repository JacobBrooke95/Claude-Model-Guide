# Capability model

**Current version: cap-v2.5** (as of 2026-12-24; a draft until the owner approves it, see CHANGELOG.md). One capability forecast with two views:

- **Public ECI (default): cap-v2.5.** Epoch's public Capabilities Index for the next Opus, Sonnet, Haiku and Fable/Mythos, Anthropic's released frontier through 2030 (scenarios), and the benchmarks the site charts. Since v2.3 it also uses Anthropic's internal models (the three in the 2026-12-04 post), through a bridge (leave-one-out-checked in range, extrapolated above 179.4) from the post's AECI fit to public ECI. The page has an 'Internal models: in / out' control; 'in' is published and graded, 'out' (the trend method alone) is a display-only what-if (`v23.internal_models_out`).
- **AECI (Anthropic's internal index, Dec 4 post fit): aeci-v3.2, as of 2026-12-21.** It is its own module with its own grading (`aeci/README.md`). cap-v2.5 forecasts no AECI of its own; it reads aeci-v3.2 as an input.

cap-v2.5 changes four things in cap-v2.4: the bridged half of the next-model forecast is conditioned on the predecessor's public ECI; the slowdown scenario is checked over the year after its phase-in; the Epoch hub, Artificial Analysis and Vals scores are refreshed (`refresh_inputs.py`; LMArena is not); and the frozen frontier predictions are distributions of the quantity their rule grades. Epoch's ECI files are the 2026-12-23 download, unchanged on 2026-12-24. Priors, weights, seed and folds are unchanged.

The frontier path (chart, headline table) and the frozen frontier predictions are different quantities. The path says where the frontier may sit on Epoch's current scale and can fall below today's record; a frozen prediction is of max(record at issue, first values of later releases) and cannot.

What changed in each version is in [CHANGELOG.md](CHANGELOG.md); methods, tables and limitations in [METHODS.md](METHODS.md) (section 16 is the internal-model layer added in v2.3, section 17 is v2.5); the research is in `research/`. cap-v1.0 was withdrawn after an independent review (`research/04-adversarial-review-v1.md`); cap-v2.0 was superseded after a second (`research/05-adversarial-review-v2.md`); the outputs of cap-v2.2, cap-v2.3 and cap-v2.4 are archived at `history/capability_forecast_v2.<n>_superseded.json`.

## Run

```
python3 capability/run.py            # data layer -> backtests -> fit -> predictions -> projection -> outputs (about 90 seconds)
python3 capability/run.py --full     # rebuild data/irt_vintages.csv.gz (leave-future-out IRT refits; committed, covered by the input hash)
python3 capability/run.py --check    # read-only: outputs current (input hash), strict JSON, ordered intervals, AECI view = the AECI model's
                                     #   output, frozen snapshot = open predictions, supersession record consistent
python3 -m unittest discover -s capability/tests -v
python3 capability/grade.py          # resolve open predictions whose value is now published -> scorecard.csv
```

Needs Python 3.13 with numpy, scipy, pandas and Pillow. One fixed seed (`capmodel/common.py`); the same inputs give the same outputs. `run.py` writes the day's frozen snapshot `history/predictions_<as_of>_<version>.json` once and never overwrites it (`--refreeze` exists only for the window before a record is published).

The input hash covers `forecast/output/forecast.json` and `data/benchmarks.json`, which the daily run updates, so `--check` reports the outputs as stale after a daily run. That is expected: the model is re-run only by hand (forecast/DAILY_RUNBOOK.md, section 13).

## How the internal models enter (since v2.3; numbers from v2.5)

Pre-registered before any comparison (`capmodel/prereg_v23.py`, METHODS 16.1):

1. **Bridge.** Public ECI = 41.08 + 0.722 x AECI_post, fitted on the 13 released models with both values in the last 24 months (in-sample RMSE 1.12, leave-one-out RMSE 1.42, largest residual +2.6 for Opus 4.1, scored without thinking in the post). The internal models map to public ECI 168.0 (Aug), 172.3 (Sep) and 175.5 (Nov; 80% 173.3-177.8, an extrapolation 6.9 AECI points above the fit).
2. **Evidence.** aeci-v3.2's next-release distributions, pushed through the bridge, form component B, since v2.5 given that the next model's ability is above its predecessor's (`capmodel/prereg_v25.py`, METHODS 17). Its case (a), the November internal model ships, has weight 0 since aeci-v3.2, because Anthropic says it does not plan to deploy that model; cap reads the weight from the AECI model's output. cap-v2.2's trend method is component A. Release timing stays the release forecaster's; nothing of aeci-v3.2 is re-implemented.
3. **Selection (not a test of the internal models).** On the 14 folds both models can score, the equal pool P (CRPS 1.10) was not beaten with a 90% interval below zero by A (1.31) or B (1.08), so P is published for Opus, Sonnet and Fable/Mythos. Haiku is A alone (aeci-v3.2 publishes no Haiku number). Fold-B used the post's after-the-fact scale and today's Epoch fit, and 2 of the 14 folds had an internal model above the released frontier: the comparison checks the AECI trend through the bridge, optimistically, not the internal-model evidence. The intervals also look too wide there (80% coverage 14/14 for A, B and P; P's 50% coverage 0.71) and on the frontier folds (80% coverage 0.95, 0.89 and 1.00 at 3, 6 and 12 months).
4. **Frontier.** The released frontier is built from those next-model draws exactly as in cap-v2.2. Internal models are never added to the public frontier series. Scenarios, weights and the correction are unchanged.

The internal models were published on 2026-12-04, after every backtest origin, so their effect has no real-time test; METHODS 16.6 gives the with/without table. The reconciliation with aeci-v3.2 (METHODS 16.7) is partly circular: half of P is aeci-v3.2 through the same bridge, so 'consistent' is close to guaranteed.

## Layout

| Path | What |
|---|---|
| `build_data.py` | canonical tables in `data/` from `data/raw/*.csv`, `../data/models.json`, `../data/benchmarks.json`; `data/build_log.csv` lists every rename, conflict and dropped row |
| `refresh_inputs.py` | v2.5: converts the Epoch hub download and the Artificial Analysis and Vals pages into `data/raw`; run by hand |
| `capmodel/trend.py` | trend forms fitted to record-setters, subsample bootstrap, CRPS |
| `capmodel/level.py` | the one level process: recent-trend fit, scenario paths, bias term; used by both the next-model layer and the projection |
| `capmodel/families.py` | positive-step gain model for the next release; pooled family offsets (post-2027 family paths) |
| `capmodel/bridge.py` | v2.3: the AECI_post -> public ECI bridge, its leave-one-out test and the internal-model mapping |
| `capmodel/v23.py` | v2.3: sampling the AECI model's published distributions, the pre-registered selection, the 0-12 month backtest tables, reconciliation, the AECI view |
| `capmodel/prereg_v23.py`, `prereg_v25.py` | the pre-registrations of v2.3 and v2.5, verbatim |
| `capmodel/aeci.py` | cap-v2.2's own-card AECI layer: superseded, kept for the record, not run |
| `capmodel/links.py` | benchmark links with estimated ceilings; anchored predictions |
| `capmodel/irt.py` | own IRT refit for leave-future-out vintages |
| `capmodel/backtest.py` | backtest of the level process itself; release folds on all folds with baselines and paired differences; calibration |
| `capmodel/predict.py` | release-date sampler over `../forecast/output/forecast.json` |
| `capmodel/pipeline.py`, `report.py`, `plots.py` | orchestration, JSON and METHODS.md, PNG diagnostics |
| `output/capability_forecast.json` | everything a page needs (see its `metadata`; v2.3 additions under `v23`, the AECI view under `aeci`) |
| `output/*.png` | diagnostic plots (`bridge.png` is new in v2.3) |
| `history/predictions_<date>_<version>.json` | frozen predictions as issued (withdrawn snapshots are kept and never graded) |
| `history/supersessions.json` | append-only record of superseded predictions (still graded under their own rules) |
| `history/first_values.csv` | first published value seen for each graded quantity (grades never move with later refits) |
| `scorecard.csv` | graded predictions (appended by `grade.py`), with `graded_as` and `superseded_by` |
| `aeci/` | aeci-v3.2, the AECI view: its own README, METHODS, run, grade, tests |

`data/raw/downloads/` (raw pages, 236 MB) is not committed. The one file the model needs from downloads, Epoch's posterior draws, is committed as `data/raw/eci_posterior_draws.csv.gz`.

## Grading

- `history/predictions_2026-12-24_cap-v2.5.json`: cap-v2.5's frozen predictions (public ECI of each family's next model, Humanity's Last Exam for Haiku and Fable/Mythos, and Anthropic's released frontier at 2026-12-31 and 2027-12-31). Frontier predictions resolve no earlier than 30 days after their date, once every Claude release Epoch can score in the window has a first value.
- `history/predictions_2026-12-23_cap-v2.4.json`: cap-v2.4's predictions, all open, graded as cap-v2.4.
- `history/predictions_2026-12-06_cap-v2.3.json`: cap-v2.3's predictions. The next Opus and next Sonnet public-ECI rows were graded on 2026-12-23 (`scorecard.csv`); the rest stay open and are graded as cap-v2.3.
- `history/predictions_2026-11-16_cap-v2.1.json`: cap-v2.2's predictions (issued under the id prefix cap-v2.1), graded as cap-v2.2. The same two rows are graded; the rest stay open. Its four own-card AECI rows are superseded by aeci-v3.1 (`history/supersessions.json`) and are graded under their original rule all the same; the scorecard marks them.
- aeci-v3.1's and aeci-v3.2's predictions are graded by `python3 capability/aeci/grade.py`.

## When a new model ships

1. Add the release to `data/models.json` (the site's normal process) and its chart rows to `data/benchmarks.json`.
2. Refresh `capability/data/raw/eci_public.csv`, `eci_benchmarks.csv`, `eci_benchmark_difficulty.csv` and `eci_posterior_draws.csv.gz` from Epoch, all from the same download, and append the card's AECI rows to `aeci_all.csv`.
3. `python3 capability/grade.py` grades every open prediction that can now be resolved and appends to `scorecard.csv` (and `python3 capability/aeci/grade.py` for the AECI model). The first value seen for a quantity is stored in `history/first_values.csv` and is what gets graded. Predictions whose value is not published yet stay open; after their `expires` date they are recorded as expired.
4. A re-run is a reviewed step for the owner: set `AS_OF` (and the version, since a frozen snapshot is never rewritten) in `capmodel/common.py`, run `python3 capability/run.py --full` (the Epoch files feed the vintage refits), and commit. If the AECI model is re-run, cap's inputs change too (its hash covers the AECI output), so re-run cap after it.

Grade first, then re-run: the scorecard must be filled from predictions issued before the release.
