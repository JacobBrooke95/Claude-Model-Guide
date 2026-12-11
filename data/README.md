# data/

The site's numbers live here. `scripts/build-site-data.py` writes them into the
places that use them:

| Source | Generates |
|---|---|
| `models.json` | `modelData` and the pricing chart rows in `claude-models.html`; all of `forecast/data/anthropic_releases.csv` |
| `benchmarks.json` | every benchmark chart's data in `claude-models.html` (Anthropic ECI, SWE-bench Pro, Terminal-Bench 2.1, OSWorld, Vending-Bench 2, Vending-Bench Arena, GDPval-AA, RLI, ARC-AGI-2, ARC-AGI-3, Humanity's Last Exam, ForecastBench, Capability Profile) |
| `board-checks.json` | the Board Coverage section of `claude-models.html` |
| `../capability/aeci/output/aeci_forecast.json` (not in `data/`; the AECI forecast model's output) | `aeciForecast` in `capability-forecast.html` (its AECI view: fans, next-release cases and caveats); only the parts that page draws. The model guide's Anthropic ECI chart no longer draws the forecast |

```
python3 scripts/build-site-data.py            # rebuild
python3 scripts/build-site-data.py --check    # exit 1 if anything is stale
python3 scripts/build-site-data.py --list     # what is generated from what
```

In the page, generated blocks sit between `// >>> generated:NAME` and
`// <<< generated:NAME`. Don't edit inside them: the next build overwrites the
edit, and the pre-commit hook (`.githooks/pre-commit`, wired by
`scripts/install-hooks.sh`) refuses a commit while `--check` fails. The data is
written into the HTML rather than fetched at runtime because
`scripts/predict-releases.js` and `forecast/engine/backtest.py` read the release
block straight out of the page.

## To add a model

1. **`models.json`**: append one object to `releases` (two for a co-launch,
   sharing a `colaunch_group`). Copy the previous release in the family and
   change `id`, `date`, `model`, `version`, prices, `url`, `note`. Keep the list
   in date order.
   That one entry puts the model on the family card, the release calendar,
   timeline and shipping-pace charts, into the cadence forecast and
   `predict-releases.js`, and into the forecast engine's CSV. It also moves the
   pricing chart: the bars follow the newest generally available release in each
   family, and the dashed "previous price" mark is derived from the family's
   price history. And it queues the model as *pending, never checked* on every
   tracked board in Board Coverage.
2. **`benchmarks.json`**: add a row to each chart you have a figure for, with
   `source`, `as_of` and, where a reader needs it, a `note`. Append a line to
   the chart's `history` saying what you read and when. A row's `date` must be
   the model's release date; the build checks it against `models.json`.
3. **`board-checks.json`**: for each board you looked at, add a check for the
   model (`listed` with a `value`, or `pending`) and set the board's
   `last_checked` to today. See below.
4. Run `python3 scripts/build-site-data.py`, then look at the page.

## To record a board re-check

- Looked and found nothing new: set that board's `last_checked` to today. Every
  pending row of the board picks it up.
- The model is now listed: change its check to `"status": "listed"`, add
  `value`, and add the chart row in `benchmarks.json`. For the date:
  - `first_listed` only when the listing date is really known: the board states
    it, or you read the board on release day and the entry was there. Say which
    in `first_listed_basis`.
  - otherwise `first_seen_by_site`: the day of your read. It is an upper bound
    on the listing date and is shown as "≤Nd". It never feeds the typical-lag
    median, which needs three known dates per board.
  - `not_listed_as_of` is the last read that found nothing, if there was one.
- Never put a guessed date in `first_listed`.

Then rebuild. `matrix.since` in `board-checks.json` sets which releases get a
column in the table; move it forward when the table gets too wide for a phone.

## Charts with their own rules

- **Anthropic ECI (`aeci`) is one fit, never a splice.** (The main panel now
  plots `released_dec4_post`, one scale from Anthropic's post; see below. The
  rules for `points` still hold for the card record.) Each system card refits
  the whole scale, and the card says values from different fits are not
  comparable. When a new card publishes a new table, **replace** `points` whole
  with that card's fit; never append a row from a newer or older card. Earlier
  cards' values live in `earlier_fits` and are not plotted. Rows flagged
  `figure_read` were measured off the card's figure; rows flagged `estimated`
  are this site's own one-hop rescaling of an earlier card's value (their
  `derivation` shows the arithmetic). Drop or re-derive both when the fit
  changes.
  The second panel (`aeci.drift`) is the opposite case: it is append-only.
  When a card prints AECI values, add a column to `drift.fits` and one
  `drift.values` row per value printed, with `"own": true` on the card's own
  model. Only printed values go in; a model shown as an unlabelled dot in a
  figure gets no cell. The estimates' overlap pairs must be cells of this
  matrix, and the two panels and the note must agree on every number.
  `aeci.internal_models` is a third, separate series: Anthropic's unreleased,
  unnamed internal models from Jared Kaplan's post of 2026-12-04 (Figure 2),
  drawn as double rings on the main panel and on the capability forecast's
  AECI view (which fetches it from this file). It is on that post's own,
  unstated fit and at internal dates, so it is never merged into `points`,
  never rescaled, and kept off the drift panel. `same_figure` holds the post's
  values for released models, for comparison on the same scale; the capability
  forecast reads it.
  `aeci.released_dec4_post` is what the main AECI panel plots since 2026-12-05:
  every Anthropic released model in the same figure (`series` "top" or "other",
  the post's "other released models" being striped), with the post's value,
  its internal month and day (`internal_month`, `internal_date`, from the
  figure's x), the public `date` and `release_id` from models.json, and the
  source. Together with `internal_models` it is one scale. The build checks
  each row against models.json and against `same_figure`. `points` (the
  November 6 card fit) is no longer drawn on the main panel; keep it, with
  `drift`, as the card record.
  Three more arrays feed the same panel (since 2026-12-05):
  `aeci.post_openai` is the figure's "OpenAI: top released models" series,
  as published, with the post's month and this site's day for its x
  coordinate; drawn as small grey context dots (public settings, not
  like-for-like, per Anthropic's caption), labelled only where
  `labelled_by_anthropic` is true and there is room.
  `aeci.post_unplotted_anthropic_rows` records the check for Anthropic rows
  in the post not yet plotted (none on 2026-12-05); add any it finds to
  `released_dec4_post`.
  `aeci.converted_nov6` is the one place a value is moved between scales:
  released Claude models the post does not plot, taken from `points`
  (November 6 fit) and mapped onto the post's scale, drawn hollow. Its
  `mapping` (piecewise-linear, hinge fixed at 160, fitted on every
  `released_dec4_post` row with `nov6` set) and each row's `score` and `pm`
  (`sqrt(rmse^2 + nov6_pm^2)`) are recomputed by the build, which fails if
  they disagree, so after any change to the pairs run the build and copy the
  numbers it asks for. `no_value` lists released models with no AECI
  anywhere and `left_out` the ones deliberately not drawn (the Mythos twins,
  whose card values are the Fable pairs themselves). A model the post later
  plots moves to `released_dec4_post` and out of this list (the build refuses
  a conversion of a model the post scores).
- **Humanity's Last Exam (`hle`) plots Anthropic's no-tools figures only.**
  With-tools runs, per-effort runs and the two outside boards (Artificial
  Analysis, Scale/CAIS) are recorded under the rows' notes and `other_sources`
  and are never joined to the line. If a later card restates an earlier model
  under the newer setup, plot the restated figure and keep the own-card figure
  in the row note.
- **ARC-AGI-3 (`arc_agi_3`)**: `series` is each model's best Standard-harness
  score, `adapter` its best Provider Adapter score (hollow, never joined), and
  `configurations` every Claude run on the board.
- **ForecastBench (`forecastbench`) plots the tournament board, one best run per
  model.** `series` is each model's best Overall Brier Index among the rows the
  ForecastBench team ran on the tournament board, with the setup in `config` and
  `tools: true` on a run with web search (drawn with a white centre); setups
  differ by model, so every Claude row goes in `configurations`. `reference`
  carries that board's two human rows. The no-tools baseline board the chart
  plotted until 2026-12-11 is no longer published (its data file returns 404);
  its last read is frozen under `discontinued_baseline` and not drawn, since
  that board used a different difficulty adjustment. Outside teams' rows and the
  dataset-only preliminary board are recorded and not plotted. To re-pull: fetch
  `assets/js/leaderboard_tournament_full.js` and `leaderboard_preliminary_full.js`
  and read the `const data` literal; the rows carry no dates, so a new listing
  is `first_seen_by_site`.
- **A first-party figure on a board-sourced chart** gets `"reported_by":
  "anthropic"` on its row (none today; Fable 5.2 on `rli` carried it from
  2026-11-09 to 2026-12-11). The chart draws it hollow on a dashed segment. When
  the board lists the model, switch `score` and `source` to the board's and
  delete the flag; the point turns solid. Its Board Coverage row stays `pending`
  until then.

## Still manual

- **Prose.** The notes under each chart, the section sub-heads and the intro
  lines in `claude-models.html` are hand-written. That includes sentences that
  hard-code a check date ("board checked November 9, 2026", "has no run yet"):
  Board Coverage updates from the JSON, those sentences do not.
- **The `lastUpdated.textContent` stamp** in `claude-models.html`.
- **Dated captions in sub-heads** ("read November 9, 2026" under ARC-AGI-3,
  "a single fit, dated November 6, 2026" under Anthropic ECI).
- **Chart furniture**: legends (a family's first appearance on a chart needs a
  legend entry), axis ranges and headroom constants such as `maxPrice`, the
  "Announcement" link rows, and which models the Capability Profile plots
  (`models` in `benchmarks.json` is data, but the swap is a decision).
- **A price change without a new model.** The pricing chart is derived from
  launch prices; a mid-life change has no place in `models.json` yet.
- **The forecast runbook's other steps** (`forecast/WEEKLY_RUNBOOK.md`):
  `named_versions.json`, `raw/signals_research.csv`, the `MAP` in
  `tools/build_signals.py`, markets, `weekly.py`, the narrative.
- **System cards** (`system-cards/`, `scripts/build-system-cards.py`) are a
  separate pipeline.

## Fields

Each file opens with `_about` and `_fields`. Briefly: anything on a benchmark
row named `source`, `source_url`, `as_of`, `note` or `caveats` is provenance and
stays in the JSON; every other key is chart data and is copied into the page
exactly as written. The pull logs that used to sit in code comments above each
array are each chart's `history`.
