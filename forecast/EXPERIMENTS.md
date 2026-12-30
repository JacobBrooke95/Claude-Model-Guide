# Experiments: backlog and log

How the model is allowed to change. The daily run does **at most one** experiment a day, taken from the top of the backlog, and records the result below whether it passes or not. The protocol is in `DAILY_RUNBOOK.md` §10; the short form:

1. Selection on the tuning period (weekly origins 2024-06-03 → 2025-06-30): Opus/Sonnet/Haiku 30-day Brier must improve by ≥ 0.002.
2. No harm on the holdout (2025-07-07 → 2026-10-26): 30-day not worse by > 0.002 for either family group; 7- and 90-day not worse by > 0.005.
3. The holdout never chooses between variants or tunes a value. One pre-declared value per experiment.
4. Signal-layer changes (`--layer signal`): selection on the holdout's all-family 30-day Brier, margin 0.004, more blocks better than worse; adoption is provisional and reverts if the forward score is worse after two more resolved blocks.
5. No harm on the forward snapshots (> 0.005 worse is a veto).
6. A mechanism stated before the run.
7. Forward-only ideas (anything using market prices) wait for 8 resolved blocks, then go to Jacob.
8. One adoption per seven days; none on a release day or the day after.
9. Changes to what the headline means, to the page, or to these rules are Jacob's.
10. *(Jacob, 2026-12-21.)* A change that by construction acts only on Fable and/or Mythos is selected on the holdout's Fable/Mythos 30-day Brier instead of rule 1, with a margin of 0.004 and more blocks better than worse. Opus/Sonnet/Haiku must pass rule 2's no-harm limits on both the tuning period and the holdout. Rules 3, 5, 6 and 8 apply; adoption under this rule is provisional in the rule-4 sense.
11. *(Jacob, 2026-12-21.)* A cadence-layer change whose mechanism acts only after the 2025-06-01 change point (so the tuning period cannot see it) is selected on the holdout's Opus/Sonnet/Haiku 30-day Brier, margin 0.004, more blocks better than worse (`--layer post`). Opus/Sonnet/Haiku tuning 30-day is held to 0.002 and Fable/Mythos to rule 2 on the holdout. Rules 3, 5, 6 and 8 apply; adoption is provisional in the rule-4 sense. The margin is the same doubled margin as rules 4 and 10, set before the re-run below and not chosen against E17's earlier numbers.

Tool: `python3 tools/experiment.py --name <id> --set <ConfigField>=<value> [--layer signal]`. About a minute. It prints the table to paste here and a verdict.

Status values: `ready` (can be run as written), `needs code` (a Config flag has to be added first, default off), `needs data` (tabulate or collect first), `tracking` (forward-only, read off the scorecard), `adopted`, `rejected`, `done`.

## Backlog (in priority order)

**Order of preference, 2026-12-02** (written before any run that day). Jacob said "Improve the model" on 2026-12-02, which approves coding and running E13 and E11 (E11 was "not approved" until then). Rule 8 allows one adoption (the last was v3e on 2026-11-02; 2026-12-02 is not a release day or the day after one). Order: **E13 first, then E11.** Only the first in that order that passes every adoption rule is adopted; if both pass, E13 is adopted and E11 is recorded as `passed, not adopted (rule 8)`, to be proposed after seven days. E12 is not run (reference class too small; the judgement overlay handles the pause).

### E1. Market blend where a ladder exists — `tracking`
- **Hypothesis.** A log-odds blend of the model and the Polymarket ladder (weight 0.5, set a priori, already computed in `engine/market.py`) scores better than the model alone on questions where a market exists.
- **Mechanism.** Forecast combination; the market sees evidence the signal file does not (private desk checks, order flow) and has no slow-cadence prior. The model's known low bias in 2025–26 is corrected for free.
- **Evidence so far.** 2 blocks: model 0.077, blend 0.021, market 0.005 (`SCORECARD.md`, "What a blend would have scored"). On this record the market alone beats any blend, which is an argument about the model's weight, not about blending.
- **Metric and test.** Clustered Brier on market-paired primary questions, read from `SCORECARD.md` each day. No backtest is possible: there are no market prices before 2026-10-30.
- **Decision rule.** At 8 resolved blocks: if the blend beats the model in at least three quarters of blocks, propose to Jacob that the blend becomes the headline for families with a ladder. Do not fit the weight on fewer than 20 blocks.
- **Caveat.** If the headline is a market blend, "beating the market" has to be judged on the model's own number, which the log keeps recording.

### E2. A sighted model exists and will ship: an existence term — `rejected` (2026-11-13, see log; reopened with shrinkage as E16, adopted 2026-12-21)
- **Hypothesis.** Once a family has a grade A/B artifact (catalog row, EAP string, first-party page), the probability that its next release lands within about 75 days should be near the historical rate, about 16 of 17, whatever the cadence prior says.
- **Mechanism.** The signal layer only reshapes timing against a far-future reference; it cannot lift total probability mass much inside the window. A model that already has partner strings has finished training. Adversarial review finding 10; Fable 5.2 post-mortem lesson 1 (the model never exceeded 49% by Nov 30 with seven A/B rows visible).
- **Pre-registration (write before running).** One variant: with at least one visible A/B sighting in classes `infra` or `client`, mix the family's pmf with a "ships within 75 days of the first A/B sighting" component at weight q = 0.85 × (hits + 0.5)/(n + 1) computed from resolved sightings at the origin (no free parameter beyond the window, fixed at 75 from the review). Config flag `sig_exist` (default off).
- **Test.** `python3 tools/experiment.py --name E2-existence --set sig_exist=True --layer signal`.
- **Pre-registration, completed 2026-11-13 before any run** (the lines above left the component's shape and the hit count open; fixed here with no free number beyond the 75 days and the 0.85 already stated):
  - *Eligible sighting*: grade A or B, class `infra` or `client`, mapped to one of the five families, first seen before the origin.
  - *When it applies*: family f has an eligible sighting since its last release whose target has not shipped. Let a = days from the earliest such sighting to the origin. If a ≥ 75 the window has lapsed and nothing is done.
  - *Component*: the family's own pmf after the signal update, cut to the days still inside the window (origin + j with j + a ≤ 75) and renormalised. Result: pmf' = (1 − q)·pmf + q·component; mass beyond the horizon scaled by (1 − q). Aggregates follow through the existing survival-ratio step.
  - *q* = 0.85 × (hits + 0.5)/(n + 1). A case is one target (`release_id`, false targets included) with an eligible sighting before the origin, dated by its earliest one. Resolved at the origin if the target shipped before the origin (hit if within 75 days of that sighting, else miss) or if 75 days have passed without it (miss). Unresolved cases are not counted.
  - *Metric and pass rule*: protocol rule 4 (holdout all-family 30-day Brier better by ≥ 0.004, more blocks better than worse), rules 2 and 5 as printed by the tool. One run, this value only.
- **Risk.** Half of EAP codenames never map; the term must key on sightings mapped to a family, and the false rows (`sonnet-4-8`, Claude 3.5 Opus) have to count against q.

### E3. Calibrate the named-version weight — `rejected` (2026-11-16, see log)
- **Hypothesis.** The fixed 0.85 in `engine/params.py: apply_named_signals` is too high for names taken from catalogs, trailers and page headings.
- **Mechanism.** Those surfaces carry working names. First-party API identifiers do not.
- **Data to tabulate first** (from `data/raw/signals_research.csv`, rows with `specific = yes` and a version in the note): for each release since 2025, the name each pre-release artifact used, the surface, and whether that name shipped. Known cases to start: `claude-fable-5-5` Azure row and "Mythos 5.5" page heading (missed, shipped 5.2); `sonnet-4-8` in the Claude Code source (missed, line went 4.6 → 5); "Claude 3.5 Opus" first-party (never shipped); `claude-sonnet-5` Vertex/Fennec (hit); `claude-opus-5` Vertex (hit on name); `claude-fable-5` leak (hit); Opus 4.1 and Claude 4 web config (hits). Save as `data/name_artifacts.csv` with the source row id.
- **Variant.** Weight = (hits + 1)/(n + 2) per surface type (first-party API id, cloud catalog, client string, page text), replacing 0.85. No tuning.
- **Metric.** Mean log score of the shipped name over those cases, leave-one-out, against the fixed 0.85 and against no named-version rule. This is a parameter of the release-parameters layer, not the date model, so `tools/experiment.py` does not apply; show the tabulation and the three scores in the log.
- **Until then.** `named_versions.json` takes a name only from a first-party API identifier or two independent grade-A surfaces (`DAILY_RUNBOOK.md` §3, hygiene rule 7).
- **Data, 2026-11-15.** `data/name_artifacts.csv`: 21 artifacts, columns `source_rows` (line numbers in `signals_research.csv`), `surface`, `next_release_had_name`, `name_ever_shipped`. **Fixed before scoring** (the per-surface counts were printed while tabulating and have been seen; nothing else has): (1) a hit is `next_release_had_name` = 1, because that is the claim `apply_named_signals` makes (it gives the name to the family's *next* release); `name_ever_shipped` is recorded and not scored; (2) surfaces are the four in the file (`first_party_page`, `cloud_catalog`, `client_string`, `third_party_commit`); the entry's "first-party API id" surface has no cases and keeps the prior (0 + 1)/(0 + 2) = 0.5; (3) all 21 rows, grades A to C, one row one case; (4) the three scores are as written above. The result goes to Jacob as a proposal (it changes a number the page shows), not through `tools/experiment.py`.
- **Scoring rule, completed 2026-11-16 before any score was computed** (the entry left the scored event and the "no rule" comparison open; the per-surface counts were already seen on 11-15, no score was):
  - *Scored event, per case*: did the family's next release take the artifact's name (`next_release_had_name`, y = 1 or 0). Score = ln p if y = 1, ln(1 − p) if y = 0; mean over the 21 cases; higher is better.
  - *Variant*: p = (h + 1)/(n + 2) from the other cases on the same surface (the case itself left out). *Fixed*: p = 0.85. *No rule*: the name table without a named-version rule cannot be rebuilt at past origins (`generation_clock` is hard-wired to the current generation), so the stand-in is p = 0.5, a rule that claims to know nothing; it is a stand-in and is called one.
  - *Two references, reported and not used to choose*: one pooled weight for all surfaces, (h + 1)/(n + 2) leave-one-out; and the same three scores with cases averaged within the next release they point at before averaging across releases (the three October "5.5" rows are one release).
  - *Reading*: the variant is proposed to Jacob only if it beats both 0.85 and 0.5 on the case mean and on the per-release mean. Otherwise the entry is closed as `rejected` and the fixed weight and the hygiene rule stay. No other weight formula is tried.

### E4. Unfulfilled sightings age too fast: a heavier lead-time tail — `rejected` (2026-11-14, no effect; see log)
- **Hypothesis.** The log-normal lead-time density (median 5–12 days by class) discounts a sighting too quickly once it is 3–4 weeks old. Fable 5.2's A/B leads were 20–27 days.
- **Mechanism.** Launch slips are common and one-sided; the lead-time sample is dominated by short, specific, late sightings.
- **Pre-registration.** One variant: raise the floor on the pooled log-lead standard deviation in `engine/signals.py` from 0.6 to 1.0 (`g_sd` floor and the shrinkage target). Config flag `sig_sd_floor` (default 0.6).
- **Test.** `python3 tools/experiment.py --name E4-heavy-tail --set sig_sd_floor=1.0 --layer signal`.
- **Note.** E2 and E4 address the same miss. Run E2 first; if it is adopted, re-read E4 before running it.
- **Pre-registration, completed 2026-11-14 before any run** (E2 was rejected on 11-13, so E4 runs as written; nothing above is changed):
  - *The variant*: in `SignalModel.__init__` the pooled standard deviation of log(1 + lead days) over resolved true sightings is `g_sd = max(std, floor)`. The floor goes from 0.6 to 1.0. `g_sd` is also the target each class's variance is shrunk toward (weight k = 3), so the one number covers both places the entry names. Nothing else changes: class means, detection rates, false-alarm rates, cap and rho stay as they are.
  - *Why 1.0*: a log-sd of 1.0 puts the 90th percentile of lead time at about 3.6 times the median (0.6 gives 2.2 times). With class medians of 5-12 days that covers the 20-27 day leads seen before Fable 5.2 without a second parameter. One value; no other floor is run.
  - *Known limit, stated before looking*: the floor binds only at origins where the pooled std is below 1.0. If it is above 1.0 at most origins the variant changes little, and the entry is rejected as having no effect, not re-run with a larger number.
  - *Metric and pass rule*: protocol rule 4 (holdout all-family 30-day Brier better by at least 0.004, more blocks better than worse), rules 2 and 5 as printed by the tool. One run.

### E5. Regime bias: more weight on the fast-adapting part — `rejected` (2026-11-12, see log)
- **Hypothesis.** The model under-predicts in the current regime; raising the EWMA pool weight from 0.3 to 0.5 for Opus, Sonnet and Haiku reduces that without breaking 2024–25.
- **Mechanism.** The hierarchical cadence adapts slowly to a cadence shift; the EWMA adapts fast (README, v3). Holdout calibration intercept +0.74; the EWMA won the holdout at 90 days.
- **Pre-registration.** One value, 0.5 (equal weights, the default of the forecast-combination literature). Not a grid.
- **Test.** `python3 tools/experiment.py --name E5-ewma-half --set w_ewma=0.5`.
- **Expected difficulty.** The EWMA collapsed in the tuning period (the 444-day Opus gap), so rule 1 may fail. If it does, the honest reading is that the data cannot separate "regime changed for good" from "EWMA got lucky", and the entry is rejected until the forward log says otherwise.

### E6. EAP strings removed from a client as a launch tell — `needs data`
- **Hypothesis.** Removal of every `-eap` id from a client's model list raises next-day to next-week hazard.
- **Evidence.** Three events: removals on the day Fable 5.1 shipped and the day before Fable 5.2 shipped; five ids pruned 2026-10-23 with no launch for 17 days. 2 of 3.
- **Collect.** Log every removal as a `CLIENT_STRING` row whose note starts `EAP_REMOVED:` (full or partial removal, which client, version numbers). Revisit at 6 events. No model change before then.

### E7. Dated tipster calls: shift, do not trust — `needs data`
- **Hypothesis.** A dated call carries information about the date after a shift of about a week later and a wide spread.
- **Evidence.** Nine missed dated calls, all late: 5–6 days, about a week, 8 days, 10 days, 15 days, 3 weeks, 27 days, 34 days, 5–6 weeks.
- **Collect.** Put `CALLED: YYYY-MM-DD` in the note of every dated call, including the nine historical ones (and the calls that hit: the Cursor forum "tomorrow" post, lyra on Opus 5.5). At 15 calls, fit the offset distribution and test it as a soft-class likelihood.

### E8. Absence of evidence, from logged nulls — `needs data`
- **Hypothesis.** "Tier-1 and tier-2 sources checked today, nothing new" lowers the 7-day hazard.
- **Background.** The absence term was tested and switched off because it hurt in both periods; the cause was hindsight-collected detection rates (README). `data/raw/sweep_log.csv` now records real nulls from 2026-11-10.
- **Collect.** Nothing extra. Revisit after two releases have happened under daily logging: compare the null/changed pattern in the 14 days before each with the pattern in quiet stretches.

### E9. Haiku and the lineup-wide refresh — `needs code`
- **Hypothesis.** After Opus and Sonnet both move to a new version, Haiku's hazard rises (Opus 5.5 → Sonnet 5.5 → Haiku 5.5 took 15 days in 2026).
- **Mechanism.** Product-line completion. The model gives Haiku 4–5% by Dec 31 from three gaps of 236–356 days; the market says about 20% (adversarial review finding 10).
- **Status.** One observed refresh. Write the variant only after a second; until then note the gap in the weekly narrative.

### E10. False alarms the builder drops — `needs data`
- **Observation.** `tools/build_signals.py` drops some `FALSE:` rows on purpose (timing-only misses whose model shipped soon after: "Opus 5 ships 7/16", the McAteer call, the pitch-deck story). They are false alarms about a date and are not counted in the false-alarm rate, which sits on its floor of 0.01.
- **Question.** Should a missed dated call count as a false alarm for its class? Decide with E7's tabulation; no change before.

### E11. Corroboration breadth: several independent accounts on one sighting — `needs data` (proposed 2026-11-29; approved by Jacob 2026-12-02 to code and run; data step 2026-12-02 found 6 resolved rows with a count, see log)
- **Hypothesis.** A sighting reported by several accounts that each claim their own access is more likely to be followed by a release, and sooner, than the same sighting from one account.
- **Mechanism.** A wider A/B or partner test reaches more users, and wider tests come later in a release cycle. Today the signal layer keeps one sighting per class per family, so the 11-23 Opus routing report counts the same with one tester or with five (LEARNINGS 2026-11-25 afternoon: more testers and a regrade to B both moved nothing).
- **Evidence.** None tabulated. The 2026-09/10 routing waves had several testers and ended as Fable 5.2 under other names; the current Opus wave has at least four named testers and one denial; a Sonnet wave has five accounts and no row.
- **Collect first.** For every resolved `AB_ROUTING`, `EAP_PARTNER` and `TIPSTER` row, count the accounts that claimed first-hand access within 7 days of `first_seen_date` (from the row notes and the vault's Sightings files), and tabulate lead time against that count. Relays do not count. Fewer than about ten resolved rows with a count is too few to fit anything.
- **Variant, if approved.** One `Config` flag, default off (signal layer, so rule 4 applies and any adoption is provisional): the likelihood ratio of a `report`-class sighting is raised by one pre-declared factor when three or more first-hand accounts are recorded. The factor is to be written here before any run.
- **Risks to state.** Accounts in one wave are not independent (they quote each other and may share one route); counting them invites the row-multiplication the hygiene rules exist to stop; the count is collected after the fact for old rows.
- **Status.** Approved 2026-12-02 ("Improve the model"). Data step done the same day: too few counted rows; `needs data` (log, 2026-12-02).

### E12. First-party hold signal class: count a dated statement against a release — `closed` (2026-12-03: Jacob chose one judgement overlay per first-party delay statement instead of a model feature; the reference class is too small to fit; holds as a class reopened as data plus experiment E22 by Jacob's ruling of 2026-12-21)
- **Hypothesis.** A first-party statement that releases are paused or pushed back (an executive essay, a company post) lowers the daily release hazard of the affected family while it holds, and the effect fades once the stated work is done or the stated date passes.
- **Mechanism.** Anthropic gates launches on safety work (here, "until we can improve our misuse classifiers"). While the gate is closed, a finished model waits; the cadence clock and A/B sightings keep counting toward a release the company has said it is holding.
- **Why now.** The signal layer has no class that counts against a release (LEARNINGS 2026-12-01). Today that gap is filled by the judgement overlay `opus-pause-2026-12` (`data/overlays.json`): Opus hazard × 0.66 through 12-31, back to 1 over 30 days, its parameter set to express a judgement and not fitted. This entry would replace the overlay with a model feature; until it is adopted through §10, the overlay stands and is graded separately.
- **Evidence.** Almost none. The reference class is tiny: first-party statements that Anthropic paused or delayed a release, with a known outcome, number about one (this one, unresolved). Statements by other labs ("we are delaying the open-weights model", "pushed back for safety testing") could be tabulated, but they are another company's process. Nothing can be fitted from this; any multiplier would be a prior.
- **Collect first.** Every first-party or executive statement, at Anthropic and at the other frontier labs since 2023, that a release was paused or delayed, with the date, the wording (named model or not, end date or not) and the days until the delayed model shipped. Also record how the overlay scores against the model once its rungs resolve (`SCORECARD.md`).
- **Variant, if approved.** One `Config` flag, default off: a `hold` class whose rows multiply the family hazard by one pre-declared factor from `first_seen` to a stated or default end, fading over a pre-declared window. Signal layer, so rule 4 applies (provisional adoption, one value). The backtest cannot see it: there is no hold row in the tuning or holdout period, so only the forward log can judge it (rule 7 territory).
- **Risks to state.** One event; a statement that names no model has to be mapped to a family by judgement; the factor cannot be estimated; adopting it would move the headline on the strength of a prior. Replacing the overlay with this is a model change and Jacob's decision.
- **Status.** Proposed; not `ready`; the queue rules do not select it.

### E13. No family should be due again the day after it ships: a refractory period — `rejected` (2026-12-02; the reported flaw was a simulation artifact; see log)
- **Report that opened it (2026-12-01).** A throwaway simulation added "Claude Opus 5.6 released 2026-12-01" to `data/anthropic_releases.csv`, resolved the Opus 5.6 rumour rows in `tools/build_signals.py` (MAP; LIVE emptied) and ran the live config at origin 2026-12-02. Next Opus: 27% by Dec 31, 50% by Jan 31, median Feb 1, although cadence alone gave p30 = 0.04 and no signal pointed at Opus. Same-family Opus gaps are 444, 75, 111, 73, 70, 42, 57, 60 days. Suspected: the wave component (company renewal + family mix) placing mass on the family that has just shipped, which would also have inflated Fable/Mythos after 2026-11-09.
- **Diagnosis, 2026-12-02 (before any experiment).** Decomposed the pmf stage by stage (cadence with and without day modifiers, + signals, + the 30% EWMA pool, and the EWMA part alone), with `live.py`'s configuration (four chains):

  | Origin, family | Cadence + day mods p30 | + signals | + EWMA pool (live) | EWMA alone p30 | EWMA's input |
  |---|---|---|---|---|---|
  | 2026-11-10, Fable (real data, day after Fable 5.2) | 0.086 | 0.086 | 0.086 (no EWMA for Fable) | — | — |
  | 2026-11-10, Mythos | 0.092 | 0.092 | 0.092 | — | — |
  | 2026-12-02, Opus, simulation as reported (CSV row only) | 0.042 | 0.042 | **0.268** (by Jan 31 0.498, median Feb 1) | 0.796 | overdue, predicted 2026-11-20, spread 30 d |
  | 2026-12-02, Opus, simulation with the release registered as the runbook does (`data/models.json` + `scripts/build-site-data.py`) | 0.042 | 0.042 | **0.053** (by Jan 31 0.325, median Feb 14) | 0.079 | not overdue, predicted 2027-02-06, spread 34 d |
  | 2026-12-02, Opus, real data (no release) | 0.344 | 0.434 | 0.543 | 0.796 | overdue, predicted 2026-11-20 |

  Findings. (1) **It is not the wave component**: the live configuration has `w_wave = 0` (stage 1b, `output/tuning_v2_ranking.csv` row 1, `weibull|changepoint|w0.0|hl0.75`; the `Config` default of 0.5 is overridden), so wave.py contributes nothing to any live number; its inclusion model also already conditions on days since each family's last release. (2) **The whole lift is the EWMA half of the pool**, and only in the simulation as run: `engine/backtest.py: ewma_baseline` runs `scripts/predict-releases.js`, which reads the release block of `claude-models.html`, not `data/anthropic_releases.csv`. Both are generated from `data/models.json`. Editing the CSV alone left the EWMA believing Opus 5.5 was the latest Opus and 12 days overdue, so it put 80% of its mass in the next 30 days, and 0.3 × 0.80 + 0.7 × 0.04 ≈ 0.27. With the release registered the way `DAILY_RUNBOOK.md` §9 step 1 does it, the EWMA sees Opus 5.6, and the live number is 5% by Dec 31, 33% by Jan 31, median Feb 14. (3) The Fable/Mythos case does not happen: on the real 2026-11-10 origin nothing after cadence moved Fable or Mythos (no EWMA for those families, no signals left). (4) No plain bug: the two release sources cannot disagree in the repo, because `scripts/build-site-data.py --check` fails when either generated file is out of step with `data/models.json`. The divergence exists only in a hand-edited copy. Lesson for simulations: register a simulated release through `data/models.json` and `build-site-data.py`, never the CSV alone.
- **What remains of the idea.** A family-level refractory period is still a stated mechanism, independent of the artifact: a family's next model needs its own training, post-training, safety evaluation and launch cycle, and across 26 same-family gaps (Opus, Sonnet, Haiku, Fable, Mythos) none is shorter than 42 days. The Weibull cadence leaves about 2% within 14 days and 4% within 30 days of a release; a refractory period would move that mass later. The diagnosis says the expected effect is small, and the entry is run once so that the idea is on the record and not retried under another name.
- **Pre-registration (written 2026-12-02 before the run).** One variant, `Config.refractory = 0.5` (default 0.0 = off), layer `cadence` (protocol rules 1, 2, 5):
  - At each origin, m = floor(0.5 × the shortest same-family gap between consecutive releases of the five modelled families, both releases dated before the origin). If no such gap exists, nothing is done.
  - For each family f with last release L_f before the origin, the day-hazard multiplier is 0 on every forecast day t with (t − L_f) < m days, applied with the existing proportional-hazard step (`engine/modifiers.py: apply_hazard`) after the weekday/holiday modifiers and before the signal update, so the mass moves later and is not deleted. The aggregates (frontier, any) take the same survival ratio, with Fable standing for the shared Fable/Mythos clock, as the signal step already does.
  - Why 0.5: the guard should cover only the range the pooled record has never come near (within a factor of two of its shortest gap), so that a genuinely quick follow-up still gets mass after m. With the shortest gap 42 days (Opus 4.7 → 4.8) m is 21 today; it was 31 or more before 2026-05-28. Derived from data before each origin; no other fraction is run.
  - Metric and pass rule: tuning-period Opus/Sonnet/Haiku 30-day Brier improves by at least 0.002 (rule 1); rules 2 and 5 as printed. One run: `python3 tools/experiment.py --name E13-refractory --set refractory=0.5`.
  - Stated before looking: the variant only acts at origins within m days of a family's release, and the cadence already gives those days little mass, so a FAIL for "no effect" is the expected result; it is not a reason to try a larger fraction.

**Order of preference, 2026-12-21** (declared by the orchestrating session on 2026-12-21 and written here before any of the four was run). Jacob asked on 2026-12-21 for stronger predictions built from more data. The data-crunch pass (`research/2027/data_crunch/proposed_experiments.md`, evidence in `diagnostics.md`) proposed seven entries. Four are pre-registered below and run in this order: **E14, E16, E15, E20**. Each is run once, at its one value, against the v3e live configuration (`tools/experiment.py: live_config`). They are not stacked on one another. Rule 8: the last adoption was v3e on 2026-11-02, and 2026-12-21 is not a release day or the day after one (last release 2026-11-09). Only the first entry in that order that passes every applicable rule is adopted. A later entry that also passes is recorded as `passed, not adopted (rule 8)`; it would need a fresh run against the new live configuration before it could be proposed, because the four act on the same sightings. E17, E18 and E19 are not run: under rule 1 as written they cannot pass (the tuning period has no Fable or Mythos release and no gap after the 2025-06-01 change point), and how to judge such changes is Jacob's decision (rule 9). No other experiment is added.

### E14. False-alarm floor from the 2026 record, 0.01 → 0.006 — `rejected` (2026-12-21, see log; pre-registered the same day before the run)
- **Relation to the log.** Not tried before. E0 changed the cap (rejected: "do not retry a lower cap without new false-alarm data") and E4 the lead-time sd floor (no effect). This entry changes the false-alarm floor λ, the knob that diagnostics D8 found binding for every class at every origin. The data behind the value is the 2026 false-alarm record, which did not exist when the 0.01 floor was set a priori in the adversarial review.
- **Hypothesis.** The floor λ ≥ 0.01 per family-day is several times the false-alarm rate in the 2026 record. For any sighting older than about a week, q × lead density (0.004–0.026) is no larger than λ, so the raw likelihood ratio is held to about 1.4–3.6 (1.2–1.9 after tempering). That is why seven A/B rows never moved Fable 5.2 past 49%.
- **Mechanism (stated before the run).** In L = q·d(τ − s) + λ, λ is the background rate of misleading sightings. An inflated λ treats each real sighting as mostly noise, so its ratio against the far future cannot grow however specific it is. A floor set nearer the observed rate lets a real, well-mapped sighting concentrate mass near its expected lead.
- **The one value: 0.006.** Reason, not a score: the all-class false-alarm count for 2026 in `data/signals.csv`. Eight `FALSE:` rows were first seen 2026-01-01 → 2026-12-21 (s086, s087, s088, s091, s092, s093, s094, s095, three of them with family `unknown`; count re-checked 2026-12-21). Over 355 days × 4 family groups = 1,420 family-days, (8 + 0.5)/1420 = 0.0060. Using an all-class rate as a per-class floor stays conservative (about four times the per-class average). No other floor is run.
- **Config flag.** `sig_lambda_floor: float = 0.01` (the current value, so the default reproduces v3e exactly), passed to `SignalModel(lambda_floor=...)` in `engine/forecast.py: forecast`.
- **Command.** `python3 tools/experiment.py --name E14-lambda-floor --set sig_lambda_floor=0.006 --layer signal`
- **Pass rule.** Rule 4 (holdout all-family 30-day Brier better by ≥ 0.004, more blocks better than worse), with rules 2 and 5 as printed by the tool. Adoption, if any, is provisional (rule 4).
- **Known limits, stated before looking.** The false rows exclude missed dated calls (E10), so the true rate for the soft class is higher than 0.006. A lower floor also amplifies the false A-grade client rows of 2026 (`sonnet-4-8`, Numbat), so the holdout can get worse; that is what the test is for. The tuning period is blind to it (rule 4's reason). If it fails, no other floor is tried without a prospective false-alarm count from `sweep_log.csv`.

### E16. Existence term with case-count shrinkage, k = 3 (reopens E2) — `adopted` as v3f, provisional (2026-12-21, see log; pre-registered the same day before the run)
- **Relation to the log.** A retry of E2 (`sig_exist`, rejected 2026-11-13). E2 passed selection (holdout all-family 30-day −0.0079, 6 blocks better / 4 worse) and every holdout and forward check, and failed tuning 90-day no-harm (+0.0207). At a 2024-07-15 origin the term fired on the never-shipped "Claude 3.5 Opus" first-party line with q = 0.64 from one resolved case. E2's log states the reopen condition: "a q that is shrunk toward zero until a stated number of cases has resolved, the number fixed for a reason other than this result". This entry is that mechanism and changes nothing else in E2. What is new is the mechanism (q × n/(n + k)), not data. Stated honestly: k was chosen after E2's table was seen; its value is borrowed from the engine, not fitted, and no score was computed for it.
- **Hypothesis.** E2's existence component helps where many mapped sightings have resolved (2026). Shrinking q by n/(n + k) keeps that gain and removes the harm where q rests on one or two cases.
- **Mechanism (stated before the run).** q is an estimated hit rate. With n resolved cases, (hits + 0.5)/(n + 1) cannot tell "this rule works" from "one lucky case" at n = 1. Shrinking toward zero (no existence effect) by n/(n + k) gives the term weight in proportion to the evidence behind it. D3b supports the premise: 91% of 22 releases had their first A/B signal within 75 days.
- **The one value: k = 3.** Reason: the shrinkage weight the signal layer already uses for each class's lead-time mean and variance (`SignalModel.__init__`, `k = 3.0`). At n = 1, q is cut to a quarter (0.64 → 0.16 in the 2024-07-15 case); with the 21–23 cases resolved by late 2026, q keeps about 0.88 of its value.
- **Config flag.** `sig_exist_k: float = 0.0` (0 = no shrinkage, which is E2 exactly; with `sig_exist` False by default the live model is unchanged). In `SignalModel.existence`, q is multiplied by n/(n + k) when k > 0. Everything else is E2's pre-registration (window 75 days, eligible sightings, component, q formula, resolution rule).
- **Command.** `python3 tools/experiment.py --name E16-exist-shrunk --set sig_exist=True --set sig_exist_k=3 --layer signal`
- **Pass rule.** Rule 4, with rules 2 and 5 as printed (including tuning 90-day no worse than +0.005). Adoption, if any, is provisional.
- **Known limits, stated before looking.** The selection gain may shrink below 0.004, because 2025 origins also have small n. If so the entry fails and no other k is tried. If it fails tuning no-harm again, the existence idea waits for forward evidence (further releases), not another shrinkage form.

### E15. No tempering for the infra class, ρ_infra = 0 — `rejected` (2026-12-21, see log; pre-registered the same day before the run)
- **Relation to the log.** Not tried before. `split_fp` (rejected 2026-11-01) gave first-party pages their own class with their own lead times and detection rate; E0 changed the cap. This entry keeps the classes as they are and changes only how strongly the infra class's evidence is counted.
- **Hypothesis.** The tempering ρ = 0.5 corrects for classes relaying the same source. That reason applies to the client, report and soft classes, which share TestingCatalog and X relays (D3: TestingCatalog supplies client, red-team and tipster rows). It applies much less to infra rows read straight from Anthropic's or a cloud provider's own surface (2 of 20 infra rows came via TestingCatalog). Halving infra's log-ratio throws away independent evidence.
- **Mechanism (stated before the run).** Product-of-experts tempering is a correction for dependence. Applied to an independent class it biases the posterior toward the cadence prior, which is the observed direction of error (D2c: the model is late at short leads).
- **The one value: ρ_infra = 0** (no tempering); every other class keeps ρ = 0.5. Reason: the value that follows from the stated independence, not a tuned one.
- **Config flag.** `rho_infra: float = -1.0` (negative = use `rho`, as now). In `SignalModel.likelihood` the exponent is (1 − ρ_c) per class, ρ_c = `rho_infra` for the infra class when it is ≥ 0.
- **Command.** `python3 tools/experiment.py --name E15-infra-untempered --set rho_infra=0 --layer signal`
- **Pass rule.** Rule 4, with rules 2 and 5 as printed. Adoption, if any, is provisional.
- **Known limits, stated before looking.** The never-shipped "Claude 3.5 Opus" first-party line (2024-06-20, grade A, infra) gets full weight at tuning origins; that is the row that sank E2, so a tuning no-harm failure is plausible. With the λ floor still binding (D8), the gain per sighting is at most a factor √(raw ratio), about ×1.2–1.9. If it fails, no other ρ_infra is run.

### E20. Haiku follows Sonnet — `rejected` (2026-12-21, see log; pre-registered the same day before the run)
- **Relation to the log.** Not a retry of E9. E9 (`needs code`) keys on a lineup-wide refresh (Opus and Sonnet both moved) and waits for a second such event. This entry keys on a single Sonnet release, a narrower mechanism with four cases on file (diagnostics D5b), which is new data and a new mechanism. E9 stays as it is.
- **Hypothesis.** A Haiku release is much more likely in the 21 days after a Sonnet release than in an arbitrary 21-day window. All four Haiku releases since Claude 3 came 9, 13, 16 and 9 days after a Sonnet release; four of nine Sonnet releases were followed by a Haiku within 21 days, against about 0.07 for any 21-day window.
- **Mechanism (stated before the run).** Haiku is distilled from, or trained alongside, the same generation as its Sonnet and ships when that work finishes, shortly after the Sonnet, not on a renewal clock of its own. Haiku's long gaps (236–357 days) are the time between those Sonnet events, so the cadence model spreads its mass thinly where the record says it should be concentrated.
- **Pre-declared form (no free value beyond the window; everything from releases dated before the origin).**
  - Sonnet cases: Sonnet releases s with s + 21 days < origin (window closed). n = their number; k = the number with a Haiku release in (s, s + 21 days]. p_follow = (k + 0.5)/(n + 1).
  - Base rate: p_base = the share of days t with 2024-03-04 ≤ t and t + 21 days < origin that have a Haiku release in (t, t + 21 days].
  - M = min(p_follow / p_base, 5), 5 being the signal layer's existing cap. If n = 0 or p_base = 0, M = 1 (nothing done). M is applied as computed, also if it is below 1.
  - Haiku's day-hazard is multiplied by M on every forecast day whose date is 1–21 days after a Sonnet release dated before the origin, with `apply_hazard`, after the weekday/holiday step and before the signal update (where E13 acted); the frontier and any aggregates follow by survival ratio (`_carry_ratio`).
  - Why 21 days: the longest observed follow-up was 16 days, plus one working week. Not fitted. No other window is run.
- **Config flag.** `haiku_follow: bool = False`.
- **Command.** `python3 tools/experiment.py --name E20-haiku-follows-sonnet --set haiku_follow=True` (cadence/calendar layer).
- **Pass rule.** Rule 1 (tuning Opus/Sonnet/Haiku 30-day Brier better by ≥ 0.002), with rules 2 and 5 as printed. The tuning period contains Sonnet 3.5 (2024-06-20, no Haiku followed within 21 days) and Sonnet 3.5 (new) (2024-10-22, Haiku 3.5 13 days later), so rule 1 can see it: one hit and one miss.
- **Known limits, stated before looking.** The term acts only at origins within 21 days of a Sonnet release, about 10% of origins, so a 30-day gain of 0.002 averaged over three families may be out of reach even if the idea is right; then it fails as written and the pattern goes to the weekly narrative, not into another window. At early origins M rests on one or two Sonnet cases and the cap of 5 will bind (the E2 failure mode). Live today it changes nothing (last Sonnet 2026-09-28); it matters when the next Sonnet ships.

**Order of preference, 2026-12-21, second batch** (written and committed before any of these was run). Jacob's rulings of 2026-12-21 (log, "Owner rulings"): rule 10 for E17–E19 (ruling 2), and the four new signal kinds to be recorded as data and tested as pre-registered experiments (ruling 5). Run order: **E19, E17, E18** (rule 10), then **E21, E22, E23** (rule 4). E24 (capacity and calendar) is a backlog entry only and is not run. Each is run once, at its one value, against the v3f live configuration (`tools/experiment.py: live_config`); none is stacked on another. **Rule 8:** v3f was adopted on 2026-12-21, so nothing can be adopted before 2026-12-28. An entry that passes every applicable rule is logged `passed, held for rule 8` and proposed to Jacob; it is not adopted today and no live setting, `live.py`, `live_config` or `MODEL_VERSION` changes. If more than one passes, only the first in this order is proposed for 2026-12-28; the others would need a fresh run against whatever configuration is then live, because E17, E18 and E19 all act on the Fable/Mythos cadence and E21/E22 on the same Fable/Mythos origins. Default-off proof for every new flag: the live forecast for origin 2026-12-20 computed in memory (`live.py`'s FULL configuration, nothing written) must be identical to the same computation before the code change. Tool: `--layer fm` applies rule 10 (holdout Fable/Mythos 30-day better by ≥ 0.004 with more blocks better than worse; tuning Opus/Sonnet/Haiku 30-day not worse by > 0.002; every other rule-2 row on both periods as printed); `--layer signal` applies rule 4.

**Which rule for E17 and E18, stated before running.** Rule 10 is written for changes that "by construction act only on Fable and/or Mythos". E19 does. E17 (a second slope shared by all families) and E18 (the shared hierarchical fit) also move Opus, Sonnet and Haiku. Jacob's ruling names E17–E19 for rule 10, so they are judged under it here, with Opus/Sonnet/Haiku held to rule 2 on both periods as rule 10 says. Rule 1 (tuning Opus/Sonnet/Haiku 30-day better by ≥ 0.002) is reported for E17 and E18 for information and is not a pass condition. Whether rule 10 is the right rule for a change that moves every family is Jacob's question (rule 9); any proposal will say so.

### E19. EWMA pool for Fable and Mythos — `adopted` as v3g, provisional (2026-12-28, see log; passed 2026-12-21; pre-registered the same day before the run; rule 10)
- **Relation to the log.** E5 (pool weight 0.3 → 0.5 for Opus/Sonnet/Haiku) was rejected; this keeps 0.3 and extends the pool to the two families that are not pooled at all. A different change, not another weight.
- **Hypothesis.** Fable and Mythos forecasts rest on two or three gaps each, shrunk toward the slower families (cadence "median gap now" 96–100 d against observed 63–84 d). The EWMA, which `scripts/predict-releases.js` already computes for both, adapts faster.
- **Mechanism (stated before the run).** The forecast-combination argument that justified the v3 pool. The miss it targets is diagnostics D2a (the Fable median 22–36 days late in every snapshot).
- **The one value: w_ewma = 0.3 for Fable and Mythos**, the live weight; nothing new is chosen. The EWMA part is pooled at every origin where the script returns a row for the family and the engine forecasts it (the same rule as for Opus/Sonnet/Haiku; Fable has no forecast before its first release, 2026-06-09). In the frontier and any aggregates, Fable's change stands for the shared Fable/Mythos clock, as in the signal step.
- **Config flag.** `ewma_fm: bool = False` (`engine/forecast.py`, EWMA block).
- **Command.** `python3 tools/experiment.py --name E19-ewma-fable-mythos --set ewma_fm=True --layer fm`
- **Pass rule.** Rule 10, with rules 2 and 5 as printed. Adoption, if any, is provisional in the rule-4 sense, and not before 2026-12-28 (rule 8).
- **Backtest visibility.** Tuning: none (no Fable or Mythos release), so the tuning rows are identical by construction. Holdout: Fable/Mythos 30-day questions in 8 blocks (43 rows), all from 2026-04 on.
- **Known limits, stated before looking.** The EWMA for Fable at origins with one Fable release extrapolates from other families; early Fable/Mythos origins are where it is weakest. Eight blocks are few; a 0.004 gain can be one block.

### E17. A second slope after the change point — `rejected` (2026-12-21, see log; pre-registered the same day before the run; rule 10 by Jacob's ruling)
- **Relation to the log.** Not a re-tune of the 27 stage-1 configs: those chose among `linear`, `changepoint` and `none`; this adds a term for data the tuning period never had (15 same-family gaps ending after 2025-06-01) and a mechanism for it. The README lists the hard-coded change point as a known weakness.
- **Hypothesis.** Same-family gaps kept shrinking after 2025-06-01 (D7: −0.31 log-units a year, 80% interval −0.61 to −0.16, Opus carrying most of it). The flat post-break level makes the model slow in the regime it now forecasts (holdout calibration intercept +0.74).
- **Mechanism (stated before the run).** Cadence is still adjusting as the lineup widens and training runs overlap; a level frozen at the change point lags that, and the 0.75-year recency half-life only partly compensates.
- **Pre-declared form, completing the proposal.** The proposal (`research/2027/data_crunch/proposed_experiments.md`) set z₂ = (interval start − origin) in years after the break and 0 before it. Read literally that puts a jump of β₂ × (years since the break) into the level at the break, which is not part of the stated mechanism. The form run here is the continuous hinge: log-gap = μ_f + β₁·z₁ + β₂·z₂, z₁ as now (years before 2025-06-01, 0 after), **z₂ = (max(start, 2025-06-01) − max(origin, 2025-06-01)) in years**. So μ_f stays the log-gap at the origin, the level is piecewise linear and continuous at the break, and at origins on or before 2025-06-01 z₂ is 0 for every interval and the fit is the changepoint fit exactly (the β₂ dimension is not added, so the chain is unchanged). β₁ keeps its prior N(0, 0.6); **β₂ ~ N(0, 0.4)**, the `linear` option's existing prior: that is the one pre-declared value. β₂ is estimated at each origin; nothing is fitted to a score.
- **Config.** `trend="changepoint2"` (`engine/cadence.py: _trend_z2`, `CadenceData.has_beta2`, `log_post`, `CadencePosterior.pmf`); the default stays `changepoint`.
- **Command.** `python3 tools/experiment.py --name E17-changepoint2 --set trend=changepoint2 --layer fm`
- **Pass rule.** Rule 10 (see above), rules 2 and 5 as printed. Rule 1 reported for information.
- **Backtest visibility.** Tuning: identical at the 52 origins up to 2025-05-26; the 5 origins of 2025-06-02 → 06-30 differ slightly (only open intervals reach past the break). Holdout: every origin.
- **Known limits, stated before looking.** The slope is Opus's; Sonnet is flat and Fable/Mythos flat or slightly longer (D7). Rule 10 selects on Fable/Mythos, where the mechanism has the least support, so a selection FAIL is plausible even if the idea helps Opus; the Opus/Sonnet/Haiku holdout rows are reported and act as no-harm only. Extrapolating acceleration can overshoot when a pause intervenes, as now. If it fails, no other prior or break form is run.

### E18. One cadence clock for Fable and Mythos — `rejected` (2026-12-21, see log; pre-registered the same day before the run; rule 10 by Jacob's ruling)
- **Hypothesis.** Fable and Mythos enter the hierarchical fit as two families with the same release days (2026-06-09, 09-01, 11-09; Mythos also has Mythos Preview, 2026-04-07). That counts one release process twice, makes τ and σ look more certain and pulls μ₀ toward the Fable/Mythos level for every family.
- **Mechanism (stated before the run).** Duplicated observations in a partially pooled model inflate the evidence for the shared parameters. The engine's aggregates already treat the two as one clock.
- **Pre-declared form; no free value.** In `CadenceData`, Fable and Mythos are replaced by one family `fable_mythos` whose history is the union of their release days before the origin (in practice Mythos's history, since every Fable day is also a Mythos day: gaps 63, 84, 69). Both Fable's and Mythos's cadence pmfs are read from it. Fable still has no forecast before its own first release (the engine's per-family rule is unchanged).
- **Config flag.** `fm_one_clock: bool = False` (`engine/cadence.py`, `engine/forecast.py: FitCache`).
- **Command.** `python3 tools/experiment.py --name E18-fm-one-clock --set fm_one_clock=True --layer fm`
- **Pass rule.** Rule 10, rules 2 and 5 as printed; rule 1 reported for information.
- **Backtest visibility.** Tuning: identical by construction (no Fable or Mythos release before 2026-04-07). Holdout: Fable/Mythos from 2026-04; Opus/Sonnet/Haiku change from 2026-06 on through μ₀, τ, σ.
- **Known limits, stated before looking.** Fable's forecast becomes Mythos's exactly (they differ today only through signals). Removing Fable's duplicate gaps widens τ and σ, which can make every family's forecast flatter; rule 2's Opus/Sonnet/Haiku rows are the main readout.

### E21. Gate cleared: a first-party "safeguards ready" post raises the gated family's hazard — `rejected` (2026-12-21, see log; pre-registered the same day before the run; new signal kind, ruling 5; rule 4)
- **Mechanism (stated before the run).** When a release is held on safety work, the held model is finished; a first-party post that the work is done or nearly done (the "far stronger safeguards" Glasswing update of 2026-05-22, the Opus 4.8 post of 2026-05-28: "Mythos-class models ... in the coming weeks") marks the gate opening, and the release follows within weeks (12 and 18 days; first-party research H2: 7–21 days). The cadence clock and the signal layer have no way to say "the gate is open".
- **Data source.** `data/signal_kinds.csv` (new file, copied from `research/2027/new_signal_kinds_staging.csv`, every row VERIFIED 2026-12-21; `signals.csv` untouched). Kind `GATE_CLEARED`: k04 (2026-05-22) and k05 (2026-05-28), Fable/Mythos, scope `new_model`; k03 (2026-06-30, the Fable 5 redeploy) is scope `restoration` (access to a model that had shipped) and is not used by this term.
- **The one value: hazard × 5 on forecast days 0–21 after the post**, for each family the post names, while the family has not released since the post (`engine/signal_kinds.py: gate_mult`, applied after the weekday/holiday step and before the signal update, aggregates by survival ratio). 5 is the signal layer's cap, the largest ratio the engine lets one kind of evidence carry (as E20 used it); 21 days is H2's upper end, not fitted. Overlapping windows are not compounded.
- **Config flag.** `sk_gate: bool = False`.
- **Command.** `python3 tools/experiment.py --name E21-gate-cleared --set sk_gate=True --layer signal`
- **Pass rule.** Rule 4 (holdout all-family 30-day better by ≥ 0.004, more blocks better than worse), rules 2 and 5 as printed. Adoption, if any, provisional and not before 2026-12-28.
- **Backtest visibility.** Tuning: 0 rows. Holdout: 3 rows (2 used), acting at three origins (2026-05-25, 06-01, 06-08) on Mythos only (Fable has no forecast before 2026-06-09). Forward snapshots: none. Live today: no gate-cleared row exists for any family, so it would change nothing now.
- **Hindsight, stated before looking.** Both used rows were picked as "precedents" in December 2026 because a release followed them; any holdout gain is that selection, not evidence. Both posts are already live as `FIRST_PARTY_DOC` sightings (s038, s040), so the term also counts the same evidence twice. With three Mythos rows out of 241 all-family 30-day rows, a gain of 0.004 is probably out of reach even if the idea is right; then it fails as written and no other multiplier or window is run. The real test is forward: the first gate-cleared post for the held Opus.

### E22. Holds as a class: a first-party hold lowers the family's hazard until the gate clears — `rejected` (2026-12-21, see log; pre-registered the same day before the run; reopens E12 as data plus experiment, ruling 5; rule 4)
- **Relation to the log.** E12 was closed on 2026-12-03 when Jacob chose a judgement overlay per delay statement. Ruling 5 asks for holds to be recorded as data and tested. The `opus-pause-2026-12` overlay stays as it is until its 12-31 review (ruling 3) and is not touched; no row for the November pause exists in the new file, so the class and the overlay cannot double count it.
- **Mechanism (stated before the run).** A first-party statement that a family's release or access is held means a finished model waits; the cadence clock and the sightings keep counting toward a release the company has said it is holding.
- **Data source.** `data/signal_kinds.csv`, kind `HOLD`: k02 (2026-06-12, the directive suspending access to Fable 5 and Mythos 5), k01 (2026-12-10, "Models 5, 6, and 7 ... have not been publicly released", no family named: inert until Jacob maps it, as `applied_rows_2026-12-21.md` left it). A `GATE_CLEARED` row of any scope ends a hold (k03 ends k02).
- **The one value: hazard × 0.66**, the factor of the `opus-pause-2026-12` overlay (Jacob's judgement, not fitted), with the overlay's form: from the statement until the first gate-cleared row for the family public at the origin, or 30 days if none is, then linearly back to 1 over 30 days (`engine/signal_kinds.py: hold_mult`, before the signal update). A hold is spent once the family releases after it.
- **Config flag.** `sk_hold: bool = False`.
- **Command.** `python3 tools/experiment.py --name E22-hold-class --set sk_hold=True --layer signal`
- **Pass rule.** Rule 4, rules 2 and 5 as printed.
- **Backtest visibility.** Tuning: 0 rows. Holdout: 1 active row (k02), acting at about seven origins (2026-06-15 → 07-27) on Fable and Mythos, which had shipped on 06-09; their cadence hazard in those weeks is already small. Forward snapshots: none (k01 is inert).
- **Hindsight, stated before looking.** The row was collected after the fact, and its end (06-30) comes from a post that is used only once it was public. Expected result: no effect, so a FAIL for "no improvement". That is not a reason to try another factor; the class needs Anthropic holds with known outcomes (one on file, plus the open November pause).

### E23. Competitor previews: a restricted preview raises Anthropic's hazard for 21 days — `rejected` (2026-12-21, see log; pre-registered the same day before the run; new signal kind, ruling 5; rule 4)
- **Relation to the log.** The competitor term (major21, sota30) was tested in 2026-10 and excluded (γ slightly negative). This is a different event, the preview before a competitor's general release, on new data; it reuses the same estimation machinery and is not a re-tune of those rules.
- **Mechanism (stated before the run).** A restricted or preview release means the competitor's general release is close (staged preview → GA lags 12, 19, 13, 13 and 5 days). If Anthropic times launches against competitors (first-party finding 10: commercial pressure could shorten a hold), its hazard should rise in the following weeks.
- **Data source.** `data/signal_kinds.csv`, kind `COMPETITOR_PREVIEW`, the eight staged rows exactly as verified (k07–k14). `competitor_releases.csv` has earlier preview-type rows that were not staged (o1-preview 2024-09-12, Gemini 2.5 Pro Preview 2025-05-06, Llama 4 Behemoth preview); they are not added now, because choosing rows after the staged list was made is selection.
- **The one value: a 21-day exposure window** (day 1–21 after a preview public at the origin), the primary competitor rule's window. Hazard × exp(γ·x_t) on every target, as the competitor term does; γ is estimated at each origin from family-days since 2024-03-04 before the origin (`engine/modifiers.py: estimate_gamma`, MAP with a N(0, 0.5) prior, rule `preview21`). No other value is chosen.
- **Config flag.** `sk_preview: bool = False`.
- **Command.** `python3 tools/experiment.py --name E23-competitor-preview --set sk_preview=True --layer signal`
- **Pass rule.** Rule 4, rules 2 and 5 as printed: a day modifier, not a signal-layer change, but its data exist almost only in the holdout (rule 4's stated reason). Rule 1 reported for information.
- **Backtest visibility.** Tuning: 1 row (k07, 2025-06-05). Holdout: 4 rows (k08–k11). After the holdout: 3 (k12–k14; forward snapshots only).
- **Hindsight, stated before looking.** Competitor dates are public facts, but the list was assembled in December 2026 by a worker who knew Anthropic's release dates, so previews near Anthropic launches may be over-represented; a holdout gain could be that. With four exposure windows γ will sit near its prior; the expected result is no effect.

### E25. Opus–Sonnet coupling: a shared sighting links the two families' timing — `needs data` (proposed 2026-12-21 from the Opus 5.6 / Sonnet 5.6 post-mortem; not run)
- **Hypothesis.** When one A/B test, tipster post or build artifact names the next Opus and the next Sonnet together, they ship together more often than the 25% co-launch base rate says, so the later-looking family's hazard should follow the earlier one's.
- **Evidence so far.** Opus 5.6 and Sonnet 5.6 (2026-12-21): every Sonnet signal of the cycle was shared with Opus (TokenGremlin 11-09 named both; the Opus Next and Sonnet Next tests were reported four days apart and paused and resumed together on 12-02), and the model kept Sonnet 22–43 days late all cycle (block Brier 0.350 vs market 0.200). Earlier co-launches: Claude 3 Opus/Sonnet, Opus 4 + Sonnet 4.
- **Data it would need.** For each past Opus or Sonnet release since 2024, whether a pre-release signal named both families, and whether they shipped within 7 days; at least ten such cycles. One release is one data point.
- **Test, when the data exist.** Sonnet hazard × M for the days after a joint sighting while Opus is unreleased (and the reverse), M estimated per origin; rule 4. Not coded.

### E24. Capacity and calendar — `needs data` (backlog only, not run; ruling 5)
- **Mechanism, as proposed.** Compute coming online (Google/Broadcom TPU, AMD, Trainium, Colossus) or a dated company calendar (earnings, a 10-Q/10-K, the 2027-01-15 pace-policy deliverable, Risk Reports) shifts the release hazard: capacity enables serving a large model; calendar dates attract or repel launches.
- **Null result on file.** `research/2027/compute_and_business/analysis.md` §2: no reliable evidence that capacity coming online leads release bursts. Raw lag-2/3-month correlations (Anthropic ρ ≈ 0.45, OpenAI 0.30–0.35) do not survive detrending; xAI, the cleanest case, shows nothing; 4–6 capacity steps per lab and 21 tests run. The one link seen is to serving (2026-05-06: a capacity deal and a same-day rate-limit doubling), not to releases.
- **Data source and visibility.** No rows: no capacity or calendar row was among the verified proposal files, so `signal_kinds.csv` has none. Tuning 0, holdout 0.
- **Data it would need.** Dated `CAPACITY_ONLINE` events (rate-limit or price changes citing new capacity, with source), dated calendar events (earnings, filings, policy deadlines) since 2024, collected prospectively or from first-party dates fixed before release dates are looked at; at least ten events with a known following release; and, before any term, a detrended effect that replicates across labs (the research's H5 threshold, ρ ≥ 0.4).
- **Pre-declared form, for when the data exist.** One calendar indicator (days 1–21 after an event) entering like the competitor term, γ estimated per origin with a N(0, 0.5) prior; rule 4. Not coded.

## Voice-model forecast: assumptions held open (`voice.py`, `data/voice_params.json`)

Added 2026-11-10 at Jacob's request. None of these can be backtested: the event has not happened, and the reference class is seven launches at other labs. They are assumptions, stated so they can be judged. Changing one is a model change (bump `MODEL_VERSION` in `voice.py`, log it here) and, like E1, a decision for Jacob. Status of all six: `tracking`. V7 was opened and decided on 2026-11-17.

### V1. The base rate is the geometric mean of the pooled lab rate and Anthropic's own rate
- **Assumed.** Pooled 0.55 a year, Anthropic alone 0.14, used 0.28. The pooled rate ignores that Anthropic has waited longer than any lab did; its own rate ignores every other lab.
- **Would calibrate it.** Nothing soon. A proper frailty model needs more labs than exist. Revisit only if the reference class changes (a row was wrong, a lab is added).

### V2. Program evidence earns the pooled rate (×2.0)
- **Assumed.** A grade A/B sign of a staffed speech effort (the Audio research posting, the Krieger statement) moves the hazard from 0.28 to 0.55 a year.
- **Would calibrate it.** For each reference lab, the date its speech effort became public and the time from there to launch. Collect into `data/voice_reference_class.csv` (`signal_date`, mostly blank today: only OpenAI's and xAI's are filled, and both are launch demos, not hiring).

### V3. Preparation multipliers: grade weights (A 1, B 1, C 0.5), specificity weights (yes 1, partial 0.5, no 0.25)
- **Assumed.** cap 5 and ρ 0.5 are the family model's; the weights inside the exponent are not measured. Today they give ×1.46 for the voice-recording opt-in and ×1.10 for the hidden Voice item.
- **Would calibrate it.** Anthropic product launches with a first-party preparation artifact beforehand (data-use changes, hidden interface items) and their leads. One case on file: the 2025 voice mode, 43 days from the first hidden-interface report to launch, 126 from the CEO's statement. Tabulate five or more product launches (voice mode, memory, web search, computer use, Claude in Chrome) from TestingCatalog's archive before touching the weights.

### V4. Preparation signals fade with a 365-day half-life
- **Assumed.** Chosen long on purpose: the Fable 5.2 post-mortem found the family model aged its sightings too fast (standing rule 2).
- **Would calibrate it.** The same tabulation as V3.

### V5. Rungs B and C from A: 90-day mean delay to general availability; speech-to-speech follows at the pooled rate when it is not first
- **Assumed.** The shares (67% open on day one, 67% speech-to-speech first) are measured on seven launches; the delays rest on one case each.
- **Would calibrate it.** Anthropic's own preview-to-GA gaps for products (not models), and the reference labs' later launches.

### V6. Market weight 0.75 (liquid) or 0.5 (thin)
- **Assumed.** No market exists. The lean toward the market comes from the family scorecard (market 0.005, model 0.077 over two blocks) and from this model having no record.
- **Would calibrate it.** A market opening. Until one has resolved against this forecast, the weight is a prior. E1's rule applies: do not fit a weight on fewer than 20 blocks.

### V7. A dated statement that names no model counts at half weight (`unnamed_statement_weight` 0.5; decided by Jacob 2026-11-17, voice-v1.1, `tracking`)
- **The case.** Anthropic to Engadget, 2026-07-23: "We're continuing to invest in voice and we'll have more to share later this year" (signal V9). The `dated_months` rule was calibrated on statements naming a model; this one names none, and a voice product already exists, so a feature update would keep the promise.
- **Decided.** Jacob, 2026-11-17: "use some middle strength". Implemented as an explicit weight, not a regrade: published = (1 − w) × the forecast without V9's clock + w × the forecast with the clock at full strength, w = 0.5, medians and intervals read from the mixed curve (`voice.py`, `statement_rows`, `compute`; `data/voice_params.json`, `signals.unnamed_statement`). The weight is a judgement between two readings, not a measurement. The same change settles two of the questions opened earlier that day: a dated clock now needs `specific` yes or partial to run in full, and a press-printed statement (grade B) is admitted to the weighted route only.
- **All three, origin 2026-11-18, rung A / B / C** (no effect | published | full strength). By 2026-12-31: 8 | 18 | 28%, 6 | 13 | 21%, 5 | 12 | 19%. By 2027-03-31: 24 | 40 | 57%, 20 | 34 | 48%, 17 | 28 | 40%. By 2027-06-30: 37 | 52 | 67%, 33 | 48 | 62%, 27 | 38 | 50%. By 2027-12-31: 55 | 66 | 78%, 53 | 64 | 76%, 42 | 52 | 61%. Medians: A 2027-10-23 | 2027-06-09 | 2027-03-01; B 2027-11-28 | 2027-07-20 | 2027-04-08; C 2028-04-22 | 2027-11-29 | 2027-07-05. `python3 voice.py --selftest` asserts that w = 0 equals the frozen 2026-11-17 snapshot exactly and w = 1 equals the full-strength column.
- **Lapse.** V9 carries `expires` 2026-12-31. From the 2027-01-01 origin the weighted half is dropped and the forecast is the no-effect column again; the row is then marked `lapsed` by hand and the miss recorded (runbook §12, Voice watch 4). The weight is fixed until then, not run down as days pass, so the numbers step down on that day: rung A by 2027-03-31 from about 33% (origin Dec 31) to about 18% (origin Jan 1).
- **Known tension.** The year-end tracking question below stands at about 35% for *any* material voice update; the published rung A stands at 18% for a *speech model* by the same date. Together they say that more than half of any voice news this year would be a first-party speech model, which is high. That is the price of w = 0.5 and one reason to revisit it.
- **What would revise w.** (1) Anthropic says what "more" is: a named speech model on a first-party page makes it a full `dated` row (w no longer applies); a feature-only update delivers the promise without a rung and V9 is closed as `resolved` with no clock. (2) A count of Anthropic's forward statements about a product area that named no product, and what followed: five or more cases would let w be (hits + 0.5)/(n + 1) for "the thing that followed was a new model". None is on file. (3) The lapse itself is a data point for `dated_months` p_hit (1 delivered of 3).
- **Still open.** V3's `specific` is `partial` on the strength of in-app wording seen only through relays; on the help article alone it is `no` (prep ×1.32 instead of ×1.59). Google's reference-class row dates its first speech model to the Live API (2024-12-11); Gemini 1.5 Pro took audio input from 2024-04-09 (Google Developers Blog, opened 2026-11-17), which fits rung A's wording better. The date was not changed: it moves the pooled rate.
- **Tracking question (informational, on the page since 2026-11-17, not graded with the rungs).** `data/voice_tracking.json`, `voice_update_2026`: "By 2026-12-31, does Anthropic ship or officially announce a material voice update?" Judgement of 2026-11-17: 35% (25%–45%). Kept by rule between judgements: the anchor's constant daily rate over the effective days left, so it runs to zero at the deadline; a run may append a new anchor with a reason. Logged daily in `voice_tracking_log.csv`; listed under the voice block of `SCORECARD.md` and scored on its own once resolved.

**Also open.** The model has no absence-of-evidence term (as E8) and no term for Anthropic choosing a deeper partnership instead; rung A depends on Anthropic saying the model is its own, which the model treats as certain if one ships.

## Done (mechanical, not experiments)

| Date | What | Where |
|---|---|---|
| 2026-11-10 | Release-day rule: a run on a release day takes the next day as origin (proposal 1 of the 2026-11-10 weekly note). | `daily.py` |
| 2026-11-10 | One forecast per origin: a second run on the same day restores the frozen snapshot and does not recompute. | `weekly.py: forecast_and_snapshot` |
| 2026-11-10 | Market ladder regex reads the threshold version from the question and drops ladders about a model that has shipped (proposal 3). Verified: same parsed ladders on all four market files, identical 2026-11-10 forecast. | `engine/market.py`, `live.py` |
| 2026-11-10 | `build_signals.py` warns when a row's target is in no table, so a new unreleased target cannot be dropped silently. Output file unchanged. | `tools/build_signals.py` |
| 2026-11-10 | Weekly summary no longer crashes when a median lies beyond the 400-day horizon. | `weekly.py` |
| 2026-11-14 | Market ladder: isotonic weights get a floor of 1e-6. Two adjacent zero-volume rungs divided by zero (NaN for the new Fable 5.3+ ladder's January and February rungs). Verified: every earlier market file parses to the same ladders; today's Fable ladder becomes 0.425 / 0.585 / 0.585. The 2026-11-14 snapshot was frozen before the fix and keeps its two NaN market values. | `engine/market.py` |

Still open from the 2026-11-10 note: proposal 5 (the SWE-bench Pro table lives in `engine/params.py`; it is data and may belong in `data/`). Left for Jacob; it would move a file the page builder does not read, so nothing depends on it.

## Log (newest first; rejected ideas stay here so they are not retried)

### 2026-12-30 — Owner ruling: v3g is judged against v3f on the same days
Jacob ruled that v3g is kept or reversed on a same-day comparison, for Fable and Mythos only, after two further Fable/Mythos launches; it is reversed if its Brier score over them is worse. Reason: the rule-4 wording compared the average error of each version's own days, which cover different stretches of the calendar, and counted blocks of Opus, Sonnet and Haiku, which E19 does not change. Set before any v3g row had resolved. `tools/version_check.py` freezes both versions' numbers on every full run (`version_pairs.csv`, from 2026-12-29). The 12-29 rows for v3f were computed on 12-30: no signal, release or competitor row was added in between, and the recomputed v3g figures match the frozen snapshot. No forecast changes.

### 2026-12-28 — Adoption: E19 becomes v3g (provisional)
Approved by Jacob on 2026-12-21 ("Owner rulings on the second batch") for the first day rule 8 allows. Checked first: 2026-12-28 is not a release day or the day after one (last release 2026-12-21; the API release notes and models overview showed no new model at 13:30 UTC), and the live configuration had not changed since v3f. Re-run against it, `python3 tools/experiment.py --name E19-ewma-fable-mythos-recheck --set ewma_fm=True --layer fm`: PASS on all twelve checks, with the same figures as E19b (holdout Fable/Mythos 30-day 0.1875 → 0.1655, 5 blocks better, 1 worse; forward log worse by 0.0026, limit 0.005). E19 is adopted as **v3g**: `ewma_fm=True` in `live.py` (`FULL`) and `tools/experiment.py` (`live_config`), `MODEL_VERSION = "v3g"`, README section v3g and EWMA-pool row, the current-model lines in the runbooks, and the `page_text.json` model label and method text (which also stops calling v3f provisional, as Jacob made it permanent). **Provisional** (rules 4 and 10): reverted if the forward scorecard for v3g is worse than v3f's after two further resolved blocks. Recomputed at origin 2026-12-28 without writing anything: Fable by Jan 31 0.429 → 0.472, by Feb 28 0.708 → 0.765; Mythos 0.449 → 0.486 and 0.745 → 0.792; Opus, Sonnet and Haiku unchanged. No snapshot or log row was written; the next daily run makes the first v3g forecast. Rule 8: no further adoption before 2027-01-04.

### 2026-12-27 — E19b. Pre-adoption check of E19 on the current data — `passed` (check only; not an adoption)
**Pre-registration (written before the run).** E19 is approved for adoption on 2026-12-28 (owner rulings, 2026-12-21) and is **not adopted today**. No backlog entry is `ready`, so today's one experiment is this check. The live configuration has not changed since E19 ran (v3f), so the rulings do not require a re-run; what has changed is the data: Opus 5.6 and Sonnet 5.6 shipped on 12-21, their signal rows were resolved, and the forward log went from 139 to 341 resolved primary rows. Same flag, same value, one run: `python3 tools/experiment.py --name E19b-ewma-fm-precheck --set ewma_fm=True --layer fm`. It adds no selection evidence (the holdout is the same one E19 passed on) and **can only veto**: if any rule-10, rule-2 or rule-5 check now fails, tomorrow's run is told not to adopt before Jacob has seen the result; if all pass, the 12-28 adoption stands as approved.

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1250 / 0.2673 | +0.0000 | 0 / 0 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1250 / 0.2673 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0529 | 0.0529 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 30 d | 207 | 16 | 0.1682 | 0.1682 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 90 d | 192 | 14 | 0.1716 | 0.1716 | +0.0000 | 0 / 0 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0553 | 0.0509 | -0.0044 | 5 / 1 |
| lock | fable/mythos | 30 d | 49 | 9 | 0.1875 | 0.1655 | -0.0220 | 5 / 1 |
| lock | fable/mythos | 90 d | 39 | 7 | 0.1964 | 0.1498 | -0.0466 | 4 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0534 | 0.0525 | -0.0008 | 5 / 1 |
| lock | all five | 30 d | 256 | 16 | 0.1719 | 0.1677 | -0.0042 | 5 / 1 |
| lock | all five | 90 d | 231 | 14 | 0.1758 | 0.1679 | -0.0079 | 4 / 0 |
| forward | primary questions | ≤ 92 d | 341 | 5 | 0.0473 | 0.0499 | +0.0026 | |

Verdict: PASS on all twelve checks; no veto. The 30-day gain is smaller than on 12-21 (-0.0220 against -0.0320) and one block is now worse, because holdout questions still open then have since resolved. The forward log is again worse by 0.0026 (limit 0.005). Nothing was adopted or changed; E19 stands as approved for 2026-12-28, unless that is a release day or the day after one.

### 2026-12-21 — E17b: E17 re-run under rule 11 — FAIL
`python3 tools/experiment.py --name E17b-changepoint2-rule11 --set trend=changepoint2 --layer post`, one run against v3f, as pre-registered below. Selection: holdout O/S/H 30-day −0.0028 against the 0.004 needed (10 blocks better, 5 worse); every other check passed, including no-harm (tuning O/S/H 30-day −0.0004; holdout Fable/Mythos 30-day +0.0002; forward +0.0041, inside the 0.005 veto). Same numbers as the rule-10 run, as expected. Learned: the second slope helps Opus/Sonnet/Haiku consistently but by less than the margin; the 90-day gains (O/S/H −0.0044, Fable/Mythos −0.0213) are larger, and the forward snapshots go the other way. Not adopted. To reopen: forward evidence that the live model is late on O/S/H at 30 days after v3g, not another margin. `trend` stays `changepoint` live.

### 2026-12-21 — Owner rulings on the second batch, and E17 re-registered under rule 11
(1) **E19 approved for adoption on 2026-12-28** (rule 8's first permitted day), provisional with the rule-4 revert: reverted if the forward scorecard for v3g is worse than v3f's after two further resolved blocks. If 12-28 is a release day or the day after one, it moves to the next permitted day; if anything else changes the live configuration first, E19 is re-run against it before adoption. (2) The 2026-12-10 risk-update hold row in `data/signal_kinds.csv` stays **unmapped** (context only); the opus-pause overlay already carries the Opus effect. (3) Jacob asked for a rule under which E17 can be judged and a re-run: rule 11 is added. **Pre-registration (written before the re-run):** E17 unchanged in form and value (`trend=changepoint2`, β₂ ~ N(0, 0.4)), one run against the v3f live configuration, `python3 tools/experiment.py --name E17b-changepoint2-rule11 --set trend=changepoint2 --layer post`. Known before the re-run, and stated so the reader can weigh it: the rule-10 run reported holdout O/S/H 30-day −0.0028, short of 0.004. The re-run is the same computation judged by a different rule, so it adds no new evidence; it records the verdict under the rule Jacob chose. If it passes it is held for rule 8 behind E19 (earliest 2027-01-04) and must be re-run against v3g first.

### 2026-12-21 — Second batch (rule 10 and the new signal kinds): E19 `passed, held for rule 8`; E17, E18, E21, E22, E23 `rejected`
Pre-registered and committed before any run (commit "Experiments: pre-register the second 2026-12-21 batch before any run"), run in the declared order E19, E17, E18, E21, E22, E23, each once against the v3f live configuration, none stacked. The default-off proof held for all six flags: the live forecast for origin 2026-12-20 computed in memory with `live.py`'s FULL configuration (four chains, nothing written) was identical to the same computation before the code change (largest difference 0.0 over every target's pmf and tail); overlay self-test and `build-site-data.py --check` passed. E24 (capacity and calendar) was not run (`needs data`). Nothing was adopted: v3f was adopted today, so rule 8 allows no adoption before **2026-12-28**. No live setting, `live.py`, `live_config` or `MODEL_VERSION` was changed.

**Proposed to Jacob (E19, the first and only entry of the batch to pass):** on or after 2026-12-28, and not on a release day or the day after one, set `ewma_fm=True` in `live.py` (`FULL`) and `tools/experiment.py` (`live_config`), `MODEL_VERSION = "v3g"`, a README section v3g, the README layer table's EWMA-pool row ("for all five families"), the `WEEKLY_RUNBOOK.md` current-model line, and the `page_text.json` model label and method text. Provisional in the rule-4 sense (rule 10): reverted if the forward scorecard for v3g is worse than v3f's after two further resolved blocks. If anything else changes the live configuration before then, E19 is re-run against it first. Live effect, computed in memory at origin 2026-12-20 without writing anything: Fable by 2027-01-31 0.403 → 0.464 and by 03-31 0.815 → 0.869, median 2027-02-09 → 02-02; Mythos 0.395 → 0.458 and 0.828 → 0.877, median 02-09 → 02-02; frontier by 2026-12-31 0.273 → 0.290; Opus, Sonnet and Haiku unchanged. Two points for Jacob with the proposal: (1) the EWMA's constants were set knowing the record (README results table, "Old EWMA (in-sample constants)") and the entry was proposed after diagnostics D2a looked at the same holdout misses, so part of the holdout gain may be in-sample; (2) the forward check moved the wrong way (0.0156 → 0.0182, inside the 0.005 veto).

**For Jacob (rule 9), from E17 and E18.** Both were judged under rule 10 by his ruling, although both also move Opus/Sonnet/Haiku. E17's gain is where its mechanism says it should be (Opus/Sonnet/Haiku holdout 30-day −0.0028, 10 blocks better and 5 worse; 90-day −0.0044) and rule 10 does not select on that; rule 1 cannot see it either (tuning 30-day −0.0004). If Jacob wants changes that act through the post-2025 regime judged on the Opus/Sonnet/Haiku holdout, that is a new rule for him to write; E17 would then need a fresh pre-registration and run, not a re-reading of this table.

### 2026-12-21 — E23. Competitor previews: hazard × exp(γ) for 21 days after a restricted preview (`sk_preview`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): the eight staged `COMPETITOR_PREVIEW` rows (k07–k14) as exposure events, window 21 days (the primary competitor rule's), γ estimated at each origin with the competitor term's machinery (N(0, 0.5) prior); metric: holdout all-family 30-day Brier (rule 4; rule 1 reported); rules 2 and 5 as printed. One run, against the v3f live configuration. Parameter check before the run (not a score): γ was −0.01 (2025-06-09), −0.07 (2025-09-08), −0.20 (2026-04-27), −0.26 (2026-06-29), −0.23 (2026-10-05) and −0.21 (2026-12-20), sd 0.38–0.50, with 0, 0, 0, 0, 1 and 2 Anthropic release days inside an exposure window.
Command: `python3 tools/experiment.py --name E23-competitor-preview --set sk_preview=True --layer signal`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0336 | 0.0336 | -0.0000 | 1 / 0 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1250 | 0.1250 | -0.0000 | 1 / 0 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2673 | 0.2673 | -0.0000 | 1 / 0 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1250 / 0.2673 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0529 | 0.0531 | +0.0002 | 4 / 2 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1742 | 0.1745 | +0.0003 | 1 / 4 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1781 | 0.1781 | +0.0000 | 3 / 1 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0553 | 0.0544 | -0.0009 | 5 / 0 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.1842 | 0.1831 | -0.0012 | 4 / 0 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2183 | 0.2203 | +0.0020 | 0 / 3 |
| lock | all five | 7 d | 256 | 16 | 0.0534 | 0.0533 | -0.0000 | 4 / 2 |
| lock | all five | 30 d | 241 | 15 | 0.1760 | 0.1761 | +0.0001 | 3 / 2 |
| lock | all five | 90 d | 201 | 13 | 0.1835 | 0.1837 | +0.0003 | 0 / 4 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0156 | 0.0152 | -0.0005 | |

Verdict: FAIL, on one check of eleven. Selection: holdout all-family 30-day worse by 0.0001 where an improvement of 0.004 was needed (3 blocks better, 2 worse); rule 1 for information: tuning 30-day −0.0000. Every no-harm check passed. Learned: Anthropic rarely shipped in the three weeks after a staged competitor preview (two release days in eight windows: Sonnet 5 four days after the 2026-06-26 preview, Haiku 5.5 seven days after the 09-30 one; none before 2026-06-30), fewer than its base rate over the exposed family-days, so γ came out negative and near its prior, the same direction as the excluded competitor term; the term moves scores by under 0.001 anywhere. No sign that previews lead Anthropic launches. Not adopted; no other window is run. The rows stay as data (with the caveat that the list is incomplete and was assembled knowing Anthropic's dates).

### 2026-12-21 — E22. Holds as a class: hazard × 0.66 until the gate clears, 30-day fade (`sk_hold`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): `HOLD` rows in `data/signal_kinds.csv` multiply the named family's hazard by 0.66 (the `opus-pause-2026-12` overlay's factor) from the statement to the first gate-cleared row public at the origin, or 30 days, then back to 1 over 30 days; k01 (2026-12-10, no family named) inert; metric: holdout all-family 30-day Brier (rule 4); rules 2 and 5 as printed. One run, against the v3f live configuration. The overlay was not touched. Parameter check before the run: the term acts at seven origins, 2026-06-15 → 07-27, on Fable and Mythos (k02, ended by k03 once 06-30 was public).
Command: `python3 tools/experiment.py --name E22-hold-class --set sk_hold=True --layer signal`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0336 | 0.0336 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1250 | 0.1250 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2673 | 0.2673 | +0.0000 | 0 / 0 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1250 / 0.2673 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0529 | 0.0529 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1742 | 0.1742 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1781 | 0.1781 | +0.0000 | 0 / 0 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0553 | 0.0552 | -0.0001 | 3 / 0 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.1842 | 0.1820 | -0.0022 | 3 / 0 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2183 | 0.2286 | +0.0103 | 0 / 3 |
| lock | all five | 7 d | 256 | 16 | 0.0534 | 0.0533 | -0.0000 | 3 / 0 |
| lock | all five | 30 d | 241 | 15 | 0.1760 | 0.1756 | -0.0004 | 3 / 0 |
| lock | all five | 90 d | 201 | 13 | 0.1835 | 0.1848 | +0.0014 | 0 / 3 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0156 | 0.0156 | +0.0000 | |

Verdict: FAIL, on two checks of eleven. Selection: holdout all-family 30-day better by 0.0004 against 0.004 (3 blocks better, none worse). No-harm: holdout Fable/Mythos 90-day worse by 0.0103 against a limit of 0.005 (0 / 3 blocks). Learned: the one hold on file was an access suspension three days after Fable 5 and Mythos 5 shipped; holding their hazard down in June and July helped the 30-day questions (no release then) and hurt the 90-day questions that reached Fable 5.1 on 09-01, because the mass it pushed later partly left the 90-day window. One event cannot say anything about a factor. Not adopted; no other factor is run. The overlay stays the way the November pause is handled (rulings 3 and the E12 decision). To reopen: holds with known outcomes (the November pause once it resolves; k01 once Jacob maps it).

### 2026-12-21 — E21. Gate cleared: hazard × 5 for 21 days after a first-party "safeguards ready" post (`sk_gate`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): `GATE_CLEARED` rows of scope `new_model` in `data/signal_kinds.csv` (k04 2026-05-22, k05 2026-05-28) multiply the named family's hazard by 5 (the signal layer's cap) on days 0–21 after the post while the family has not released since; metric: holdout all-family 30-day Brier (rule 4); rules 2 and 5 as printed. One run, against the v3f live configuration. Parameter check before the run: the term acts at exactly the three origins stated (2026-05-25, 06-01, 06-08), on Mythos only.
Command: `python3 tools/experiment.py --name E21-gate-cleared --set sk_gate=True --layer signal`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0336 | 0.0336 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1250 | 0.1250 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2673 | 0.2673 | +0.0000 | 0 / 0 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1250 / 0.2673 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0529 | 0.0529 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1742 | 0.1742 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1781 | 0.1781 | +0.0000 | 0 / 0 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0553 | 0.0543 | -0.0010 | 1 / 1 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.1842 | 0.1693 | -0.0150 | 2 / 0 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2183 | 0.2158 | -0.0025 | 2 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0534 | 0.0532 | -0.0002 | 1 / 1 |
| lock | all five | 30 d | 241 | 15 | 0.1760 | 0.1733 | -0.0027 | 2 / 0 |
| lock | all five | 90 d | 201 | 13 | 0.1835 | 0.1831 | -0.0003 | 2 / 0 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0156 | 0.0156 | +0.0000 | |

Verdict: FAIL, on one check of eleven. Selection: holdout all-family 30-day better by 0.0027 against the 0.004 needed (2 blocks better, none worse). Every no-harm check passed; the forward figure did not move (no gate-cleared row after the holdout). Learned: where it acts it helps (Fable/Mythos 30-day −0.0150, 2 / 0 blocks), but three Mythos origins cannot carry an all-family margin, as stated before the run. The gain is also the least trustworthy kind: both rows were chosen as precedents because a release followed, and both are already counted as `FIRST_PARTY_DOC` sightings (s038, s040). Not adopted; no other multiplier or window is run. The rows stay as data. What would test it: the first gate-cleared post for the held Opus, read forward (hypothesis H2 of the first-party research: release within 7–21 days of such a post, and not before one).

### 2026-12-21 — E18. One cadence clock for Fable and Mythos (`fm_one_clock`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): Fable and Mythos replaced in the hierarchical fit by one family whose history is the union of their release days, both pmfs read from it; no free value; metric: holdout Fable/Mythos 30-day Brier (rule 10, by Jacob's ruling); rules 2 and 5 as printed. One run, against the v3f live configuration.
Command: `python3 tools/experiment.py --name E18-fm-one-clock --set fm_one_clock=True --layer fm`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0336 | 0.0336 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1250 | 0.1250 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2673 | 0.2673 | +0.0000 | 0 / 0 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1250 / 0.2673 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0529 | 0.0530 | +0.0001 | 4 / 2 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1742 | 0.1736 | -0.0006 | 3 / 2 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1781 | 0.1775 | -0.0006 | 2 / 1 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0553 | 0.0567 | +0.0015 | 1 / 5 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.1842 | 0.1763 | -0.0080 | 1 / 4 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2183 | 0.1616 | -0.0566 | 3 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0534 | 0.0537 | +0.0003 | 2 / 4 |
| lock | all five | 30 d | 241 | 15 | 0.1760 | 0.1741 | -0.0019 | 1 / 4 |
| lock | all five | 90 d | 201 | 13 | 0.1835 | 0.1753 | -0.0081 | 3 / 0 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0156 | 0.0142 | -0.0014 | |

Verdict: FAIL, on one check of twelve. The margin passed (holdout Fable/Mythos 30-day better by 0.0080) but more blocks were worse than better (1 better, 4 worse), so the gain is one block. Every no-harm check passed. Learned: removing Fable's duplicate gaps barely touches the other families (Opus/Sonnet/Haiku holdout within 0.0006 everywhere), so the "duplicates pull μ₀" part of the mechanism is small. For Fable/Mythos it moves mass from the near weeks to later (7-day worse in 5 of 6 blocks that moved, 90-day −0.0566 in 3 of 3), which helps the long questions and hurts most short ones. Not adopted. The duplicate counting is real but not what makes the Fable/Mythos forecast late; E19 addressed that directly. Do not retry another way of merging the two clocks without a new mechanism.

### 2026-12-21 — E17. A second slope after the 2025-06-01 change point (`trend=changepoint2`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): log-gap = μ_f + β₁·z₁ + β₂·z₂ with the continuous hinge z₂ = (max(start, 2025-06-01) − max(origin, 2025-06-01)) in years, β₂ ~ N(0, 0.4) (the `linear` option's prior), estimated at each origin; metric: holdout Fable/Mythos 30-day Brier (rule 10, by Jacob's ruling; rule 1 reported for information); rules 2 and 5 as printed. One run, against the v3f live configuration. Parameter check before the run (not a score): the posterior median β₂ was −0.01 a year at origin 2026-01-05, −0.25 at 2026-07-06 and −0.37 at 2026-10-26 (D7's pooled post-break slope: −0.31).
Command: `python3 tools/experiment.py --name E17-changepoint2 --set trend=changepoint2 --layer fm`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0336 | 0.0336 | -0.0000 | 1 / 0 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1250 | 0.1246 | -0.0004 | 1 / 0 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2673 | 0.2654 | -0.0019 | 1 / 0 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1246 / 0.2654 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0529 | 0.0528 | -0.0001 | 8 / 8 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1742 | 0.1714 | -0.0028 | 10 / 5 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1781 | 0.1737 | -0.0044 | 7 / 6 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0553 | 0.0568 | +0.0015 | 2 / 7 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.1842 | 0.1844 | +0.0002 | 2 / 6 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2183 | 0.1970 | -0.0213 | 4 / 2 |
| lock | all five | 7 d | 256 | 16 | 0.0534 | 0.0536 | +0.0002 | 9 / 7 |
| lock | all five | 30 d | 241 | 15 | 0.1760 | 0.1737 | -0.0023 | 10 / 5 |
| lock | all five | 90 d | 201 | 13 | 0.1835 | 0.1768 | -0.0067 | 8 / 5 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0156 | 0.0197 | +0.0041 | |

Verdict: FAIL, on both selection checks of twelve. Rule 10: holdout Fable/Mythos 30-day worse by 0.0002 where an improvement of 0.004 was needed (2 blocks better, 6 worse). Every no-harm check passed; the forward figure got worse by 0.0041 (limit 0.005). For information, rule 1 would also have failed (tuning 30-day −0.0004, the five post-break tuning origins only). Learned: the second slope does what D7 said, for the families D7 said: Opus/Sonnet/Haiku holdout 30-day −0.0028 (10 / 5 blocks) and 90-day −0.0044, all-family 30-day −0.0023 (which would also miss rule 4's 0.004). For Fable/Mythos, whose own gaps are flat, it helps only at 90 days (−0.0213) and is slightly worse at 7 and 30 days in most blocks, as stated before the run. Not adopted; no other prior or break form is run. To reopen: a selection rule from Jacob for regime changes that act on every family (see the summary entry), then a fresh pre-registration.

### 2026-12-21 — E19. EWMA pool for Fable and Mythos, weight 0.3 (`ewma_fm`) — `passed, held for rule 8`
Pre-registered (backlog entry, committed 2026-12-21 before the run): the 30% EWMA pool extended to Fable and Mythos at the live weight, Fable standing for the shared clock in the aggregates; one value (0.3, nothing new chosen); metric: holdout Fable/Mythos 30-day Brier (rule 10); pass rule: rule 10 with rules 2 and 5 as printed. One run, against the v3f live configuration.
Command: `python3 tools/experiment.py --name E19-ewma-fable-mythos --set ewma_fm=True --layer fm`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0336 | 0.0336 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1250 | 0.1250 | +0.0000 | 0 / 0 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2673 | 0.2673 | +0.0000 | 0 / 0 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0336 / 0.1250 / 0.2673 | 0.0336 / 0.1250 / 0.2673 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0529 | 0.0529 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1742 | 0.1742 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1781 | 0.1781 | +0.0000 | 0 / 0 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0553 | 0.0509 | -0.0044 | 5 / 1 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.1842 | 0.1523 | -0.0320 | 5 / 0 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2183 | 0.1726 | -0.0457 | 3 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0534 | 0.0525 | -0.0008 | 5 / 1 |
| lock | all five | 30 d | 241 | 15 | 0.1760 | 0.1703 | -0.0057 | 5 / 0 |
| lock | all five | 90 d | 201 | 13 | 0.1835 | 0.1773 | -0.0061 | 3 / 0 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0156 | 0.0182 | +0.0026 | |

Verdict: PASS, on all twelve checks. Selection: holdout Fable/Mythos 30-day better by 0.0320 against the 0.004 needed (5 blocks better, none worse); 7-day −0.0044 (5 / 1) and 90-day −0.0457 (3 / 0) moved the same way. Opus/Sonnet/Haiku are identical on both periods, as they must be by construction. The forward figure got worse by 0.0026 (veto limit 0.005). Learned: the Fable/Mythos cadence is slow because it rests on two or three gaps shrunk toward the slower families, and the EWMA, which reads the same few gaps without that shrinkage, corrects much of the lateness D2a found; the gain is large and in every 30- and 90-day block that moved. Caveats stated with the result: the EWMA's constants are in-sample, the entry was motivated by holdout misses (D2a), and the 8 Fable/Mythos blocks come from four release days. Not adopted today (rule 8); proposed to Jacob for 2026-12-28 (summary entry above).

### 2026-12-21 — Owner rulings
Jacob ruled on the items raised by the 2027 research pass. (1) v3f is **permanent**: the rule-4 revert after two resolved blocks is waived for E16; the forward scorecard is still reported and Jacob can still veto. (2) New rule 10: changes acting only on Fable/Mythos (E17–E19) are judged on the holdout Fable/Mythos 30-day Brier, margin 0.004, with Opus/Sonnet/Haiku held to rule 2 on both periods. Rule 8 still holds: v3f was adopted 2026-12-21, so no further adoption before 2026-12-28. (3) The opus-pause-2026-12 overlay stays as it is until its 12-31 review. (4) Proposed data rows in `research/2027/` are to be applied after each source is re-checked. (5) All proposed new signal kinds (gate cleared, holds as a class, competitor previews, capacity/calendar) are to be recorded as data and tested as pre-registered experiments; none carries weight until one passes. (6) A 2027 section is to be added to the forecast page.

### 2026-12-21 — Adoption: E16 becomes v3f (provisional)
The order declared for 2026-12-21 was E14, E16, E15, E20, each run against v3e. E14 failed selection (−0.0035 against −0.004), E16 passed every check, E15 failed selection and Fable/Mythos 7-day no-harm, E20 failed rule 1 and tuning 90-day no-harm. No later entry passed, so nothing is recorded as `passed, not adopted (rule 8)`. Rule 8: the last adoption was v3e on 2026-11-02; 2026-12-21 is not a release day or the day after one (last release 2026-11-09). E16 is adopted as **v3f**: `sig_exist=True, sig_exist_k=3.0` in `live.py` (`FULL`) and `tools/experiment.py` (`live_config`), `MODEL_VERSION = "v3f"`, `forecast.json` gains an `existence` key showing where the term fired, README section v3f, `WEEKLY_RUNBOOK.md` current-model line, `page_text.json` model label and the Signals sentence of the method text. **Provisional** (rule 4): reverted if the forward scorecard for v3f is worse than v3e's after two further resolved blocks. Recomputed at origin 2026-12-20 without writing anything: Opus by Dec 31 0.219 → 0.234, by Jan 31 0.698 → 0.762; Sonnet 0.098 → 0.120 and 0.478 → 0.613; Haiku, Fable, Mythos unchanged. No snapshot or log row was written; the next daily run makes the first v3f forecast. Jacob can veto (flag back to False, version bump, a line here).

### 2026-12-21 — E20. Haiku follows Sonnet: Haiku hazard × M for 21 days after each Sonnet release (`haiku_follow`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): M = min(p_follow / p_base, 5) from releases before each origin (p_follow = (k + 0.5)/(n + 1) over closed Sonnet windows, p_base = share of days since 2024-03-04 with a Haiku in the next 21), applied to Haiku's day-hazard on days 1–21 after each Sonnet release, before the signal update; window 21 days, not fitted. Metric: tuning Opus/Sonnet/Haiku 30-day Brier (rule 1); rules 2 and 5 as printed. One run, against the v3e live configuration. The default-off proof held: with the flag off the live forecast for origin 2026-12-20 was identical to `output/forecast.json` apart from the new config keys; overlay self-test and `build-site-data.py --check` passed. Parameter check before the run (not a score): the cap binds at every origin looked at (M = 5 at 2024-06-03, 2024-06-24, 2024-10-28, 2025-10-06, 2026-10-05 and 2026-12-21; the uncapped ratio was 5.8–12).
Command: `python3 tools/experiment.py --name E20-haiku-follows-sonnet --set haiku_follow=True`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0334 | 0.0350 | +0.0016 | 1 / 4 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1234 | 0.1289 | +0.0055 | 2 / 3 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2634 | 0.2696 | +0.0062 | 2 / 3 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0334 / 0.1234 / 0.2634 | 0.0350 / 0.1289 / 0.2696 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0528 | 0.0517 | -0.0012 | 2 / 4 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1816 | 0.1820 | +0.0004 | 2 / 3 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1884 | 0.1897 | +0.0013 | 1 / 3 |
| lock | fable/mythos | 7 / 30 / 90 d | 9 / 8 / 6 | 0.0588 / 0.2107 / 0.2373 | same | +0.0000 | 0 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0540 | 0.0530 | -0.0009 | 2 / 4 |
| lock | all five | 30 d | 241 | 15 | 0.1868 | 0.1871 | +0.0004 | 2 / 3 |
| lock | all five | 90 d | 201 | 13 | 0.1950 | 0.1961 | +0.0011 | 1 / 3 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0305 | 0.0305 | +0.0000 | |

Verdict: FAIL, on two checks of ten. Rule 1: tuning 30-day worse by 0.0055 where an improvement of 0.002 was needed (2 blocks better, 3 worse). Rule 2: tuning 90-day worse by 0.0062 against a limit of 0.005. The holdout moved little either way (30-day +0.0004) and the forward log not at all (no Sonnet release within 21 days of any frozen origin). Learned: the four Haiku-after-Sonnet cases are real, but a Sonnet release is not enough to predict one: five of nine Sonnet releases had no Haiku within 21 days, including Sonnet 3.5 in the tuning period (2024-06-20; Haiku 3.5 came 137 days later), and a multiplier of 5 on every Sonnet window spends more on those misses than it earns on the hits. Which Sonnet window caused the tuning loss was not isolated. Not adopted, and no other window or cap is run. To reopen it needs a mechanism that says which Sonnet releases bring a Haiku (for example a new generation or half-step, or a Haiku sighting), stated before a run; E9 stays as it was.

### 2026-12-21 — E15. No tempering for the infra class, ρ_infra = 0 (`rho_infra`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): the infra class's log likelihood ratio counted in full (ρ = 0) because its rows come mostly from Anthropic's and the clouds' own surfaces, not from shared relays; every other class keeps ρ = 0.5. One value; metric: holdout all-family 30-day Brier (rule 4); pass rule: rules 2, 4 and 5 as printed. One run, against the v3e live configuration (not stacked on E16). The default-off proof held: with `rho_infra` = −1 the live forecast for origin 2026-12-20 was identical to `output/forecast.json` apart from the new config keys; overlay self-test and `build-site-data.py --check` passed.
Command: `python3 tools/experiment.py --name E15-infra-untempered --set rho_infra=0 --layer signal`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0334 | 0.0330 | -0.0004 | 2 / 2 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1234 | 0.1231 | -0.0003 | 3 / 1 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2634 | 0.2638 | +0.0004 | 2 / 2 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0334 / 0.1234 / 0.2634 | 0.0330 / 0.1231 / 0.2638 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0528 | 0.0522 | -0.0006 | 4 / 1 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1816 | 0.1793 | -0.0023 | 5 / 0 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1884 | 0.1879 | -0.0005 | 4 / 0 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0588 | 0.0647 | +0.0059 | 1 / 2 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.2107 | 0.2046 | -0.0061 | 2 / 0 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2373 | 0.2333 | -0.0040 | 2 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0540 | 0.0546 | +0.0006 | 5 / 3 |
| lock | all five | 30 d | 241 | 15 | 0.1868 | 0.1839 | -0.0029 | 7 / 0 |
| lock | all five | 90 d | 201 | 13 | 0.1950 | 0.1940 | -0.0010 | 6 / 0 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0305 | 0.0227 | -0.0078 | |

Verdict: FAIL, on two checks of eleven. Selection: holdout all-family 30-day better by 0.0029, under the 0.004 needed (7 blocks better, none worse). No-harm: holdout Fable/Mythos 7-day worse by 0.0059 against a limit of 0.005 (1 block better, 2 worse). Learned: counting infra evidence in full helps a little at 30 and 90 days wherever it acts, but for Fable/Mythos it put too much mass in the first week (7-day worse in 2 of 3 blocks that moved); which infra rows did that was not traced today. The tuning period did not show the feared "Claude 3.5 Opus" damage (90-day +0.0004). Not adopted; no other ρ_infra is run. To reopen it needs a different mechanism (for example tempering by source, not by class), stated before a run.

### 2026-12-21 — E16. Existence term with q shrunk by n/(n + 3) (`sig_exist`, `sig_exist_k`; reopens E2) — `passed`
Pre-registered (backlog entry, committed 2026-12-21 before the run): E2's existence term unchanged (75-day window, grade A/B infra/client sightings, q = 0.85 × (hits + 0.5)/(n + 1)) with q multiplied by n/(n + k), k = 3, the signal layer's existing shrinkage weight; the mechanism E2's log named as its reopen condition. One value; metric: holdout all-family 30-day Brier (rule 4); pass rule: rules 2, 4 and 5 as printed. One run, against the v3e live configuration. The default-off proof held: with `sig_exist_k` = 0 (and `sig_exist` off) the live forecast for origin 2026-12-20 was identical to `output/forecast.json` apart from the new config keys; overlay self-test and `build-site-data.py --check` passed.
Command: `python3 tools/experiment.py --name E16-exist-shrunk --set sig_exist=True --set sig_exist_k=3 --layer signal`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0334 | 0.0336 | +0.0002 | 2 / 2 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1234 | 0.1250 | +0.0016 | 3 / 1 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2634 | 0.2673 | +0.0040 | 3 / 1 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0334 / 0.1234 / 0.2634 | 0.0336 / 0.1250 / 0.2673 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0528 | 0.0530 | +0.0002 | 4 / 5 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1816 | 0.1780 | -0.0036 | 6 / 3 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1884 | 0.1812 | -0.0073 | 8 / 0 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0588 | 0.0560 | -0.0028 | 2 / 2 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.2107 | 0.1852 | -0.0255 | 3 / 0 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2373 | 0.2187 | -0.0186 | 2 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0540 | 0.0536 | -0.0004 | 5 / 6 |
| lock | all five | 30 d | 241 | 15 | 0.1868 | 0.1793 | -0.0075 | 7 / 3 |
| lock | all five | 90 d | 201 | 13 | 0.1950 | 0.1862 | -0.0088 | 8 / 0 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0305 | 0.0156 | -0.0149 | |

Verdict: PASS, on all eleven checks. Selection: holdout all-family 30-day better by 0.0075 (7 blocks better, 3 worse). The check that sank E2 now passes with little room: tuning 90-day worse by 0.0040 against a limit of 0.005 (E2: +0.0207), tuning 30-day worse by 0.0016 (not a checked rule for a signal-layer change; E2: +0.0127). Learned: the shrinkage removed about four fifths of E2's tuning-period harm and kept nearly all of its holdout gain (all-family 30-day −0.0075 against E2's −0.0079), which is what the mechanism predicted: the harm came from q resting on one or two cases, the gain from 2025–26 origins where many cases had resolved. The tuning period is still slightly worse, so the term is not free where sightings are sparse and badly mapped. The forward figure (0.0305 → 0.0156) can only veto (rule 5). First in the 2026-12-21 order to pass every rule (E14 before it failed), so it is adopted as v3f, provisionally (rule 4); see the adoption entry above.

### 2026-12-21 — E14. False-alarm floor 0.01 → 0.006 per family-day (`sig_lambda_floor`) — `rejected`
Pre-registered (backlog entry, committed 2026-12-21 before the run): one value, 0.006, the 2026 all-class false-alarm rate (8 `FALSE:` rows first seen in 2026, (8 + 0.5)/1420 family-days); metric: holdout all-family 30-day Brier (rule 4); pass rule: rules 2, 4 and 5 as printed. One run, against the v3e live configuration. The default-off proof held: with the flag at 0.01 the live forecast for origin 2026-12-20 was identical to `output/forecast.json` apart from the new config key; the overlay self-test and `build-site-data.py --check` passed.
Command: `python3 tools/experiment.py --name E14-lambda-floor --set sig_lambda_floor=0.006 --layer signal`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0334 | 0.0332 | -0.0002 | 2 / 2 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1234 | 0.1230 | -0.0003 | 3 / 1 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2634 | 0.2636 | +0.0002 | 3 / 1 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0334 / 0.1234 / 0.2634 | 0.0332 / 0.1230 / 0.2636 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0528 | 0.0518 | -0.0010 | 8 / 5 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1816 | 0.1790 | -0.0026 | 12 / 0 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1884 | 0.1874 | -0.0010 | 10 / 0 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0588 | 0.0612 | +0.0024 | 2 / 5 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.2107 | 0.2033 | -0.0074 | 3 / 3 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2373 | 0.2335 | -0.0038 | 4 / 0 |
| lock | all five | 7 d | 256 | 16 | 0.0540 | 0.0536 | -0.0004 | 9 / 4 |
| lock | all five | 30 d | 241 | 15 | 0.1868 | 0.1833 | -0.0035 | 11 / 1 |
| lock | all five | 90 d | 201 | 13 | 0.1950 | 0.1936 | -0.0014 | 10 / 0 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0305 | 0.0242 | -0.0063 | |

Verdict: FAIL, on one check of eleven. Selection needed the holdout all-family 30-day Brier to improve by 0.004; it improved by 0.0035 (11 blocks better, 1 worse). Every no-harm check passed, and the forward figure (0.0305 → 0.0242) can only veto. Learned: lowering the floor moves the model in the right direction almost everywhere a sighting exists (holdout Opus/Sonnet/Haiku 30-day 12 blocks better and none worse, 90-day 10 / 0), but the effect is small: a 40% cut in λ bought 0.0035. Why it is small was not measured today; the likely reasons are the ρ = 0.5 tempering and the short class lead times, which still limit any sighting older than a week. The floor is one of the brakes, not the whole of the "seven A/B rows, never above 49%" failure. The only place it hurt was Fable/Mythos at 7 days (+0.0024, 5 blocks worse), the first sign of the false client rows being amplified. Not adopted, and no other floor is run (the entry said so before the run): a different value needs a prospective false-alarm count from `sweep_log.csv`. The flag `sig_lambda_floor` stays in `engine/forecast.py`, default 0.01, so the live model is unchanged.

### 2026-12-02 — E13. Family refractory period, floor(0.5 × shortest same-family gap) days of zero hazard (`refractory`) — `rejected`
Pre-registered (backlog entry, written 2026-12-02 before the run, after the diagnosis that the reported post-release lift was a simulation artifact): after each family's last release, day-hazard multiplier 0 for m = floor(0.5 × the shortest same-family gap before the origin) days (21 today), applied as a proportional-hazard step before the signal update, aggregates carried by survival ratio; one value; metric: tuning-period Opus/Sonnet/Haiku 30-day Brier (rule 1); rules 2 and 5 as printed. One run.
Command: `python3 tools/experiment.py --name E13-refractory --set refractory=0.5`

| Period | Group | Horizon | Rows | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 171 | 6 | 0.0334 | 0.0333 | -0.0000 | 5 / 0 |
| tune | opus/sonnet/haiku | 30 d | 171 | 6 | 0.1234 | 0.1227 | -0.0007 | 5 / 0 |
| tune | opus/sonnet/haiku | 90 d | 171 | 6 | 0.2634 | 0.2628 | -0.0005 | 3 / 2 |
| tune | all five | 7 / 30 / 90 d | 171 | 6 | 0.0334 / 0.1234 / 0.2634 | 0.0333 / 0.1227 / 0.2628 | as above | as above |
| lock | opus/sonnet/haiku | 7 d | 207 | 16 | 0.0528 | 0.0527 | -0.0001 | 13 / 0 |
| lock | opus/sonnet/haiku | 30 d | 198 | 15 | 0.1816 | 0.1815 | -0.0001 | 11 / 1 |
| lock | opus/sonnet/haiku | 90 d | 174 | 13 | 0.1884 | 0.1894 | +0.0010 | 4 / 7 |
| lock | fable/mythos | 7 d | 49 | 9 | 0.0588 | 0.0585 | -0.0003 | 4 / 0 |
| lock | fable/mythos | 30 d | 43 | 8 | 0.2107 | 0.2070 | -0.0038 | 4 / 0 |
| lock | fable/mythos | 90 d | 27 | 6 | 0.2373 | 0.2503 | +0.0130 | 0 / 3 |
| lock | all five | 7 d | 256 | 16 | 0.0540 | 0.0539 | -0.0001 | 15 / 0 |
| lock | all five | 30 d | 241 | 15 | 0.1868 | 0.1860 | -0.0008 | 13 / 1 |
| lock | all five | 90 d | 201 | 13 | 0.1950 | 0.1976 | +0.0026 | 4 / 8 |
| forward | primary questions | ≤ 92 d | 139 | 5 | 0.0305 | 0.0304 | -0.0001 | |

Verdict: FAIL, on two checks. Rule 1: the tuning 30-day score improved by 0.0007, under the 0.002 needed (five of six blocks better, all by small amounts). Rule 2: the holdout Fable/Mythos 90-day score got worse by 0.0130 against a limit of 0.005 (three blocks worse, none better). Every other check passed. Learned: as the diagnosis predicted, the cadence already gives the first weeks after a release very little mass, so removing it gains little at 7 and 30 days; the mass the guard moves goes somewhere, and for Fable/Mythos (gaps 63–84 days, a refractory of 31 days before 2026-05-28) it lands in the days that a 90-day question counts, where the next release did not come. The flaw that opened the entry does not exist in the model (see the backlog entry: the lift was the EWMA reading `claude-models.html`, which a CSV-only simulation leaves stale). Not adopted; no other fraction is run. To reopen: a post-release forecast that is high in the real model (a release registered through `data/models.json`), not in a simulation. The flag `refractory` stays in `engine/forecast.py`, default 0.0, so the live model is unchanged.

### 2026-12-02 — E11. Corroboration breadth: data step — `needs data` (not coded, not run)
Approved by Jacob today; the entry says to collect first and not to fit on fewer than about ten resolved rows with a first-hand account count. Done from `data/raw/signals_research.csv` notes and the vault's `2-Areas/Claude-Rumors/Sightings/` files (which begin 2026-10-10, so they cover only the Fable 5.2 cycle and the open Opus 5.6 wave). Rows in scope: 28 (`AB_ROUTING` 4, `EAP_PARTNER` 5, `TIPSTER` 19); 26 resolved (22 true, 4 `FALSE:`), 2 open (Opus 5.6).

| Resolved rows | Count |
|---|---|
| Claim first-hand access and the accounts can be counted within 7 days of `first_seen` | **6**: Fable 5.1 routing 8-23 (1–2: leo, the TestingCatalog test report), Opus 5.5 EAP 9-20 (1, lyra), Sonnet 5.5 EAP 9-24 (1–2, lyra / Lumina), Fable 5.2 routing 9-18 (2, @chetaslua and @notjazii), Fable 5.2 EAP 10-15 (1 on the day; lyra, LuminaBench, AiBattle_, Haleeeemahh and damageboy are relayed together on 10-17, and whether each claimed access is not recorded), Fable 5.2 routing 10-29 (original post not opened; at least 1) |
| Of those, 3 or more first-hand accounts recorded | 0 certain, 1 possible (Fable 5.2 EAP, if the 10-17 relay's five posters each claimed access) |
| Claim access but no count can be made | 2 (Claude 1 launch partners, a company list with no date; Opus 4.8 partner evals, a relay) |
| Relays, insider claims, predictions (no first-hand access; count 0 by definition) | 18 (all `TIPSTER` rows) |

Verdict: `needs data`. Six resolved rows with a count is below the entry's floor of about ten, and the variant's trigger (three or more accounts) is met by at most one resolved row, so the backtest could not see the flag at all; the only current case is the open Opus 5.6 wave (four named testers in the 11-25 Sightings file). Not coded, not run. Collect going forward: when a routing or partner-access wave is logged, record in the row note `ACCOUNTS: n` (first-hand claims within 7 days, relays excluded, names listed). Revisit at ten resolved rows with a count, at least three of them at n ≥ 3.

### 2026-11-16 — E3. Named-version weight per surface, (hits + 1)/(n + 2) — `rejected`
Pre-registered (backlog entry; scoring rule completed 2026-11-16 before any score was computed): scored event "the family's next release took the artifact's name" over the 21 rows of `data/name_artifacts.csv`; variant p = (h + 1)/(n + 2) from the other cases on the same surface (leave-one-out); against a fixed 0.85 and against a know-nothing 0.5 standing in for "no rule"; pass only if the variant beats both, by case and by release. Not a date-model change, so `tools/experiment.py` does not apply; computed with a throwaway script from the CSV.

| Rule | Mean log score, 21 cases | Mean log score, 17 releases |
|---|---|---|
| Variant: per-surface, leave-one-out | -0.738 | -0.715 |
| Fixed 0.85 | -0.658 | -0.622 |
| No rule (stand-in, 0.5) | -0.693 | -0.693 |
| Reference: one pooled weight, leave-one-out (about 0.70) | -0.645 | -0.626 |

Full-sample weights the variant would have set: client string 0.78, cloud catalog 0.63, first-party page 0.63, third-party commit 0.50 (pooled 0.70).

Verdict: FAIL. The per-surface weights score worse than the fixed 0.85 and worse than knowing nothing, by case and by release. Learned: (1) with 2 to 7 cases per surface, leaving one out moves the weight the wrong way for the very case being scored (the Sonnet 4.8 miss is scored at 0.875, the Fable 5.1 hit at 0.33), so a surface split costs more in noise than it gains; 21 rows cannot support four weights. (2) The fixed 0.85 is not shown to be too high by this record: 15 of 21 artifacts (12 of 17 releases, counting a release as a hit only if every artifact was) named the next release correctly, and 0.85 and a pooled 0.70 are indistinguishable (0.013 by case, opposite sign by release). The Fable 5.5 miss was one release, not a pattern the tabulation confirms. (3) "No rule" here is a stand-in; the real comparison (the name table with and without the rule) cannot be made at past origins. Nothing changes: `apply_named_signals` keeps 0.85, hygiene rule 7 keeps deciding what may enter `named_versions.json` (it is empty today), and nothing goes to Jacob as a proposal. Do not retry a per-surface split or another pooled constant on this file. To reopen: about 40 artifacts, or a forward record of the rule's own calls (the scorecard's name-calls table, 0 of 2 so far, both from one launch).

### 2026-11-15 — E3. Named-version weight: data collected — `ready` (no experiment run)
No backlog entry was `ready` (E5, E2, E4 rejected on 11-12, 11-13, 11-14; E1 forward-only; E6–E10 need data or code), so the day went to E3's tabulation, as protocol step 2 says. `data/name_artifacts.csv` lists every pre-release artifact in `data/raw/signals_research.csv` that carried a version name: 21 rows from 2024-03 to 2026-11, built from the `specific = yes` rows with codes `FIRST_PARTY_DOC`, `CLOUD_CATALOG`, `CLIENT_STRING`, `EAP_PARTNER` (where an API-style id was quoted) and `OTHER` (commit messages), plus the two `FALSE:` name rows. Left out, and why: press and tipster rows that name a model with no artifact (Opus 4.7, Opus 4.8, the Fable 5.1 routing reports), market rows, codenames with no version ("Claude Kayak", the `-eap` ids), the Mythos draft post (a tier name, no version), and the Haiku 3.5 availability row (after the announcement).

| Surface | Next release took the name | Name ever shipped |
|---|---|---|
| client string | 6 of 7 | 6 of 7 |
| cloud catalog row | 4 of 6 | 5 of 6 |
| first-party page text | 4 of 6 | 4 of 6 |
| third-party commit | 1 of 2 | 1 of 2 |
| first-party API identifier | 0 cases | 0 cases |

What the tabulation shows without any scoring: (1) the hygiene rule adopted after Fable 5.2 trusts "a first-party API identifier", and the record holds no such artifact before any release, which matches the note that public ids have never pre-staged; the rule is a prior with no cases behind it. (2) First-party page text is not safer than a client string on this record (Claude 3.5 Opus and the Mythos 5.5 heading are both misses). (3) The backlog entry counted the February Vertex `claude-sonnet-5` as a hit; the next Sonnet was 4.6, so it is a miss on the question the 85% rule answers and a hit only on "ever shipped". (4) The three "5.5" artifacts of October are three rows about one release, so the effective number of misses is nearer four releases (3.5 Opus, Sonnet 4.8, Sonnet 5 in February, Fable/Mythos 5.5) than six rows. Six of the 21 rows are grade C. Next: score it as fixed in the backlog entry (one day), then propose to Jacob.

### 2026-11-14 — E4. Heavier lead-time tail: sd floor 0.6 → 1.0 (`sig_sd_floor`) — `rejected` (no effect)
Pre-registered (backlog entry; completed 2026-11-14 before the run): floor on the pooled log-lead standard deviation, which is also the class shrinkage target, raised from 0.6 to 1.0; one value; metric: holdout all-family 30-day Brier (rule 4); pass rule: rules 2, 4 and 5 as printed. The entry said in advance that a floor that does not bind is a rejection, not a reason to try a larger number.
Command: `python3 tools/experiment.py --name E4-heavy-tail --set sig_sd_floor=1.0 --layer signal`

| Period | Group | Horizon | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 / 30 / 90 d | 6 | 0.0334 / 0.1234 / 0.2634 | same | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 7 / 30 / 90 d | 16 / 15 / 13 | 0.0528 / 0.1816 / 0.1884 | same | +0.0000 | 0 / 0 |
| lock | fable/mythos | 7 / 30 / 90 d | 9 / 8 / 6 | 0.0588 / 0.2107 / 0.2373 | same | +0.0000 | 0 / 0 |
| lock | all five | 30 d | 15 | 0.1868 | 0.1868 | +0.0000 | 0 / 0 |
| forward | primary questions | ≤ 92 d | 4 | 0.0271 | 0.0271 | +0.0000 | |

Verdict: FAIL (selection: no improvement; every no-harm check passed trivially). The variant is identical to the base at every origin because the floor never binds. Checked on parameters only, at seven origins from 2024-06-03 to 2026-11-14: the pooled standard deviation of log(1 + lead) is 1.65, 1.67, 1.67, 1.61, 1.43, 1.28 and 1.23, always above 1.0, and the class values (0.96–1.75) are the same under both floors. Learned: the entry's premise was wrong. The lead-time density is already wide (a log-sd of 1.2 puts the 90th percentile at about 4.7 times the median); the floor of 0.6 is dead code at every origin since mid-2024. So the too-fast ageing of the October Fable sightings does not come from a thin tail set by this floor. Where it does come from was not established today; candidates to state in advance before any run are the class medians themselves (short, because most resolved rows are late client strings) and the way a sighting's likelihood ratio is discounted against the cadence reference. Do not retry with a larger floor: any value above about 1.3 would be a different experiment (forcing the tail wider than the data) and needs its own mechanism. The flag `sig_sd_floor` stays in `engine/forecast.py`, default 0.6, so the live model is unchanged.

### 2026-11-13 — E2. Existence term for a sighted model (`sig_exist`) — `rejected`
Pre-registered (backlog entry; shape of the component and the hit count completed 2026-11-13 before the run): with a grade A/B `infra` or `client` sighting less than 75 days old, mix the family's pmf with itself cut to the rest of the 75-day window, weight q = 0.85 × (hits + 0.5)/(n + 1) from cases resolved at the origin; metric: holdout all-family 30-day Brier (rule 4); pass rule: rules 2, 4 and 5 as printed. One run.
Command: `python3 tools/experiment.py --name E2-existence --set sig_exist=True --layer signal`

| Period | Group | Horizon | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 6 | 0.0334 | 0.0360 | +0.0026 | 2 / 2 |
| tune | opus/sonnet/haiku | 30 d | 6 | 0.1234 | 0.1361 | +0.0127 | 3 / 1 |
| tune | opus/sonnet/haiku | 90 d | 6 | 0.2634 | 0.2841 | +0.0207 | 3 / 1 |
| lock | opus/sonnet/haiku | 7 d | 16 | 0.0528 | 0.0534 | +0.0006 | 4 / 5 |
| lock | opus/sonnet/haiku | 30 d | 15 | 0.1816 | 0.1785 | -0.0031 | 5 / 4 |
| lock | opus/sonnet/haiku | 90 d | 13 | 0.1884 | 0.1800 | -0.0085 | 8 / 0 |
| lock | fable/mythos | 7 d | 9 | 0.0588 | 0.0555 | -0.0033 | 2 / 2 |
| lock | fable/mythos | 30 d | 8 | 0.2107 | 0.1805 | -0.0302 | 3 / 0 |
| lock | fable/mythos | 90 d | 6 | 0.2373 | 0.2164 | -0.0209 | 2 / 0 |
| lock | all five | 30 d | 15 | 0.1868 | 0.1789 | -0.0079 | 6 / 4 |
| forward | primary questions | ≤ 92 d | 4 | 0.0271 | 0.0068 | -0.0203 | |

Verdict: FAIL, on one check of eleven. The selection rule passed (holdout all-family 30-day better by 0.0079, 6 blocks better / 4 worse) and so did every holdout and forward no-harm check, but the tuning-period 90-day score got worse by 0.0207 against a limit of 0.005 (30-day worse by 0.0127 as well; three tuning blocks better, one worse). The term does fire in the tuning period: at a 2024-07-15 origin it applies to Opus on the first-party "Claude 3.5 Opus" line of 2024-06-20, a target that never shipped, with q = 0.64 computed from a single resolved case; whether that block is the whole of the damage was not isolated. The forward figure (0.027 → 0.007) can only veto (rule 5: today's signal file carries after-the-fact mappings) and is not evidence for the term. Learned: the idea helps where sightings are dense and well mapped (2026) and is unsafe where q rests on one or two cases. Not adopted and not re-run with another window, weight or minimum-case threshold chosen after seeing this table. To reopen it needs a different mechanism stated in advance (for example a q that is shrunk toward zero until a stated number of cases has resolved, the number fixed for a reason other than this result) or forward evidence from further releases. The flag `sig_exist` stays in `engine/forecast.py`, default off. E4 (heavier lead-time tail) addresses the same miss and is now the next signal-layer candidate; it needs its flag written first.

### 2026-11-12 — E5. EWMA pool weight 0.3 → 0.5 — `rejected`
Pre-registered (backlog entry, written 2026-11-10): one value, 0.5, equal weights; metric: tuning-period Opus/Sonnet/Haiku 30-day Brier; pass rule: protocol rules 1, 2 and 5.
Command: `python3 tools/experiment.py --name E5-ewma-half --set w_ewma=0.5`

| Period | Group | Horizon | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 7 d | 6 | 0.0334 | 0.0339 | +0.0005 | 1 / 4 |
| tune | opus/sonnet/haiku | 30 d | 6 | 0.1234 | 0.1302 | +0.0068 | 1 / 4 |
| tune | opus/sonnet/haiku | 90 d | 6 | 0.2634 | 0.2874 | +0.0240 | 1 / 4 |
| lock | opus/sonnet/haiku | 7 d | 16 | 0.0528 | 0.0530 | +0.0001 | 8 / 8 |
| lock | opus/sonnet/haiku | 30 d | 15 | 0.1816 | 0.1738 | -0.0078 | 13 / 2 |
| lock | opus/sonnet/haiku | 90 d | 13 | 0.1884 | 0.1621 | -0.0264 | 11 / 2 |
| lock | fable/mythos | 7 / 30 / 90 d | 9 / 8 / 6 | 0.0588 / 0.2107 / 0.2373 | same | +0.0000 | 0 / 0 |
| forward | primary questions | ≤ 92 d | 4 | 0.0271 | 0.0271 | +0.0000 | |

Verdict: FAIL. Rule 1 failed (tuning 30-day worse by 0.0068 where an improvement of 0.002 was needed) and the tuning 90-day score got worse by 0.024, past the 0.005 no-harm limit. The holdout improved at 30 and 90 days, as the entry expected, and that cannot be used to choose (rule 3). Learned: the two periods pull the pool weight in opposite directions, so the backtest cannot tell a lasting regime change from the EWMA having been lucky in 2025–26; the forward log showed no difference at all (four blocks, identical to four decimals). Do not retry another pool weight. To reopen this needs forward evidence: several resolved Opus/Sonnet/Haiku blocks on which the EWMA part alone beats the pooled model, or a mechanism that sets the weight from the data at each origin and is not a fixed number.

### 2026-11-10 — E0. Signal likelihood-ratio cap 5 → 3 — `rejected` (harness check)
Run to validate `tools/experiment.py`, not as a serious candidate. Mechanism offered: with false-alarm rates on their floor every sighting hits the cap, so the cap is doing the work (adversarial review finding 5). `python3 tools/experiment.py --name E0-cap3 --set cap=3 --layer signal`.

| Period | Group | Horizon | Blocks | Base | Variant | Diff | Blocks better / worse |
|---|---|---|---|---|---|---|---|
| tune | opus/sonnet/haiku | 30 d | 6 | 0.1234 | 0.1234 | +0.0000 | 0 / 0 |
| lock | opus/sonnet/haiku | 30 d | 15 | 0.1816 | 0.1822 | +0.0006 | 0 / 8 |
| lock | fable/mythos | 30 d | 8 | 0.2107 | 0.2130 | +0.0023 | 1 / 3 |
| lock | all five | 30 d | 15 | 0.1868 | 0.1877 | +0.0009 | 0 / 10 |
| forward | primary questions | ≤ 92 d | 4 | 0.0271 | 0.0293 | +0.0022 | |

Verdict: FAIL. Slightly worse everywhere a sighting exists. Two things learned: the tuning period is blind to signal-layer settings (every tune row is identical to four decimals), which is why rule 4 exists; and the base holdout score (0.1816) reproduces the README's v3d figure (0.1821 with a different chain count), so the harness matches the earlier backtest. Do not retry a lower cap without new false-alarm data.

### Before the daily process (from `README.md`; do not retry without new data or a new mechanism)

| When | Idea | Result |
|---|---|---|
| 2026-10 | Wave model (company-level renewal with co-launch mix), weight 0.5 or 1 | Lost on tuning and lockbox; weight zero. |
| 2026-10 | Competitor-release hazard multiplier, two pre-registered definitions | Made scores worse; γ slightly negative. Excluded. `competitor_releases.csv` is still logged. |
| 2026-10 | Absence-of-evidence term in the signal layer | Hurt in both periods (hindsight detection rates). Off. See E8. |
| 2026-10 | 27 stage-1 configs (error family × trend × wave weight) | Selection among them is mostly noise (probability of backtest overfitting 0.83). Do not re-tune these. |
| 2026-11-01 | Separate first-party signal class (`split_fp`) | Slightly worse in both periods. Not adopted; flag remains, default off. |
| 2026-11-01 | Signal clock from the most recent A/B sighting; same-day sightings in live runs | Adopted as v3d (neutral to slightly better everywhere). |
| 2026-11-02 | US election day as a low-hazard day | Adopted as v3e (a prior, not fitted). |

### Entry template

```
### YYYY-MM-DD — E<n>. <title> — adopted | rejected | needs data
Pre-registered: <variant, one value, why that value>; metric; pass rule (protocol rules 1–5 or 4).
Command: python3 tools/experiment.py --name ... --set ...
<table as printed>
Verdict: PASS/FAIL. <one or two sentences: what was learned, and what would have to be different to try again>
```
