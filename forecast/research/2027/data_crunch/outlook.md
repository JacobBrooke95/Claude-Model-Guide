# 2027 outlook from the current model (v3e), origin 2026-12-21

Written 2026-12-21 by the data-crunch research agent. Nothing in the model was changed. The model's own output covers only each family's **next** release; everything about the second and later releases is a simulation layered on top, and is labelled as such.

## Reproduce

```
cd forecast
python3 research/2027/data_crunch/outlook_2027.py --origin 2026-12-21 --paths 20000             # ~75 s → outlook_results.json, outlook_tables.md
python3 research/2027/data_crunch/outlook_2027.py --origin 2026-12-21 --paths 20000 --seed 777  # Monte Carlo check → *_seed777.*
```

The script imports `engine/` and `tools/overlay.py` and writes only into this folder. It does not write `output/`, `history/`, `forecast_log.csv` or `overlay_log.csv`. It runs the forecast in-process, not through `live.py`, because `live.py` writes `output/forecast.json` and appends to the logs. The EWMA half of the pool calls `scripts/predict-releases.js --date 2026-12-20`, as the live run does.

## What is the model, and what is mine

| Piece | Source | Status |
|---|---|---|
| The next release per family: a daily pmf over 400 days (to 2028-01-24) | `engine.forecast.forecast` with the live configuration: stage-1b cadence `weibull\|changepoint\|w0.0\|hl0.75`, signals on (absence off, most-recent clock, same-day sightings), 30% EWMA pool for Opus/Sonnet/Haiku, 4 chains | **MODEL**, unchanged |
| P(generation 6 by date) | `engine.params.generation_clock`: log-t on the generation-debut gaps 119/237/444/383 d | **MODEL** (parameter layer) |
| Opus pause | `data/overlays.json` `opus-pause-2026-12`: hazard ×0.66 to 12-31, back to 1 by 2027-01-30. Applied with `tools/overlay.py`'s own `multiplier()` to the 400-day Opus pmf, not only the 180-day one | **JUDGEMENT OVERLAY** (approved by Jacob 2026-12-01), applied as defined |
| Coupling each path to one cadence posterior draw, weighted by p(first date \| draw) | Bayes' rule on the model's own 2,000 posterior draws (4 chains × 500) | **SIMULATION ASSUMPTION** |
| Second and later releases: Weibull renewal from that draw (log-scale μ_f, flat post-2025 trend, shape 1/σ), simulated day by day with the model's weekday profile and holiday/Thanksgiving/election factors | the model's cadence components, with no signals, no EWMA and no refit after each simulated release | **SIMULATION ASSUMPTION** |
| Families as independent clocks | the model's per-family numbers; totals are also shown with Mythos given Fable's dates ("shared clock", the engine's own aggregate convention; 3 of 3 GA Fable releases co-launched with Mythos) | **SIMULATION ASSUMPTION** |
| Labelling a release "6.x" | a gen-6 debut date drawn per path from the generation clock, independent of the family clocks; a release on or after it counts as 6.x | **SIMULATION ASSUMPTION** |
| Scenarios S1, S2, S3 | mine; not approved by anyone; shown only to measure sensitivity | **MY SCENARIOS** |

Monte Carlo error: two seeds of 20,000 paths agree to ±0.03 releases per family, ±0.005 on P(≥2), and within 7 days on the next-but-one medians (Haiku's next-but-one: 7 days apart).

## 1. Straight from the model: the next release per family

| Family | P(next by 2026-12-31) | P(next by 2027-12-31) | Median of next | Mass beyond 400 d |
|---|---|---|---|---|
| Opus | 21.5% | 99.9% | 2027-01-14 | 0.09% |
| Sonnet | 9.3% | 99.7% | 2027-02-02 | 0.27% |
| Haiku | 1.0% | 94.0% | 2027-07-09 | 4.6% |
| Fable | 5.1% | 99.5% | 2027-02-09 | 0.38% |
| Mythos | 4.1% | 99.7% | 2027-02-08 | 0.23% |
| Frontier (Opus or Fable/Mythos) | 25.9% | 100% | 2027-01-11 | 0 |
| Any | 33.4% | 100% | 2027-01-06 | 0 |

With the overlay, Opus by 2026-12-31 is 14.7% and the median 2027-01-20. For comparison (FACT, `data/raw/markets_2026-12-20.csv`, retrieved 2026-12-20 11:44 UTC), Polymarket had "Next Claude Opus (5.6+) by December 31, 2026" at 68.5% and by January 31, 2027 at 90.6%. The model is 47 points below the market on the year-end rung (diagnostics D2b).

**Generation clock (MODEL):** P(gen 6 debut) 3.8% by 2026-12-31, 54.2% by 2027-06-30, 75.1% by 2027-12-31, 84.0% by 2028-06-30. **P(debut inside calendar 2027) = 71.4%.** Anchoring gen 5 on Mythos Preview (2026-04-07, which the release table marks generation 5) instead of Fable 5 (2026-06-09) moves this by less than one point (75.5% by end-2027).

## 2. Calendar 2027 by family (simulation on top of the model)

"Next" and "next-but-one" are counted from the origin, so either can fall in 2026. Q1–Q4 is P(at least one release of that family in the quarter). The model-only and overlay rows differ only for Opus.

| Family | Run | Mean # in 2027 | 80% range | P(≥1) | P(≥2) | P(≥3) | Next: median (80%) | Next-but-one: median (80%) | Q1 | Q2 | Q3 | Q4 | P(a 6.x of the family in 2027) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Opus | model | 4.10 | 2–6 | 99.9% | 98.1% | 89.6% | 2027-01-14 (12-24 – 03-10) | 2027-04-15 (02-18 – 07-27) | 86% | 81% | 81% | 75% | 69% |
| Opus | + overlay | 4.03 | 2–6 | 99.8% | 97.9% | 88.6% | 2027-01-20 (12-28 – 03-23) | 2027-04-24 (02-23 – 08-09) | 87% | 80% | 79% | 74% | 69% |
| Sonnet | both | 3.33 | 2–5 | 99.6% | 95.7% | 76.4% | 2027-02-02 (01-02 – 04-13) | 2027-05-26 (03-11 – 09-29) | 82% | 70% | 71% | 64% | 67% |
| Haiku | both | 1.46 | 1–3 | 93.8% | 37.5% | 10.7% | 2027-07-09 (02-09 – 11-24) | 2028-02-29 (2027-07-11 – 2029-01-30) | 23% | 31% | 45% | 40% | 58% |
| Fable | both | 4.07 | 2–6 | 99.5% | 96.0% | 84.0% | 2027-02-09 (01-06 – 05-03) | 2027-05-10 (03-02 – 09-22) | 80% | 80% | 80% | 74% | 68% |
| Mythos | both | 4.47 | 2–7 | 99.7% | 96.9% | 87.1% | 2027-02-04 (01-06 – 04-26) | 2027-04-27 (02-25 – 09-06) | 84% | 83% | 84% | 78% | 69% |

Distribution of the number of releases in 2027 (model run; the overlay moves Opus by at most 1 point per cell):

| Family | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7+ |
|---|---|---|---|---|---|---|---|---|
| Opus | 0.1% | 1.8% | 8.5% | 22.6% | 31.3% | 22.4% | 9.0% | 4.4% |
| Sonnet | 0.4% | 4.0% | 19.2% | 35.3% | 26.5% | 10.2% | 3.2% | 1.2% |
| Haiku | 6.2% | 56.4% | 26.9% | 7.9% | 2.1% | 0.5% | 0.1% | 0.0% |
| Fable | 0.5% | 3.5% | 12.0% | 21.7% | 24.3% | 20.2% | 10.9% | 6.9% |
| Mythos | 0.3% | 2.8% | 9.9% | 17.5% | 21.9% | 20.9% | 14.5% | 12.2% |

## 3. Totals for 2027 (simulation)

| Run | Clocks | Models: mean | median (80%) | Distinct release days: mean | median (80%) | Frontier models (Opus+Fable+Mythos) | P(≥1 release) Q1 / Q2 / Q3 / Q4 | P(any 6.x release in 2027) |
|---|---|---|---|---|---|---|---|---|
| model | independent | 17.4 | 17 (14–21) | 16.9 | 17 (13–21) | 12.6 | 100 / 99.9 / 99.9 / 99.7% | 73.1% |
| model | shared Fable/Mythos | 17.0 | 17 (12–22) | 12.7 | 13 (10–16) | 12.2 | 99.6 / 99.3 / 99.4 / 98.7% | 72.6% |
| + overlay | independent | 17.3 | 17 (13–21) | 16.8 | 17 (13–21) | 12.5 | 99.9 / 99.8 / 99.9 / 99.7% | 73.3% |
| + overlay | shared Fable/Mythos | 16.9 | 17 (12–22) | 12.6 | 13 (9–16) | 12.1 | 99.6 / 99.2 / 99.3 / 98.5% | 72.8% |

The shared-clock row is the more realistic one for release days: Fable and Mythos have never shipped apart since Fable began. For scale (FACT, `data/anthropic_releases.csv`), calendar 2026 had 16 models on 13 distinct days; 2025 had 7 on 6; 2024 had 6 on 5. **The model's 2027 is, in effect, 2026 repeated:** about 17 models on about 13 days.

## 4. Sensitivity (my scenarios, not the model)

| Scenario | What it assumes | Opus mean / P(≥2) / next median | Fable next median | Total models (shared clock) | Days (shared clock) |
|---|---|---|---|---|---|
| model | as above | 4.10 / 98.1% / 01-14 | 02-09 | 17.0 | 12.7 |
| overlay | Jacob's Opus overlay | 4.03 / 97.9% / 01-20 | 02-09 | 16.9 | 12.6 |
| S1 | the overlay's multiplier applied to Fable and Mythos as well (the essay says "new frontier models") | 4.03 / 97.9% / 01-20 | 02-12 | 16.8 | 12.5 |
| S2 | ×0.66 on all three frontier families held to 2027-02-28, back to 1 by 03-30 | 3.88 / 96.6% / 01-25 | 02-25 | 16.2 | 12.2 |
| S3 | later gaps keep shrinking at −0.31 log-units a year, the post-2025-06 pooled slope in diagnostics D7 (80% interval −0.61 to −0.16) | 4.62 / 98.7% / 01-14 | 02-09 | 19.1 | 14.1 |

**How to read this.** Any pause the overlay can express shifts one release by days to weeks and costs at most about one model in a year: a multiplier on the hazard defers mass but cannot remove a release. Whether the cadence keeps accelerating (S3) matters more for 2027 counts than any pause of the overlay's size. A pause long enough to change the year would have to be modelled as a stopped clock (zero hazard for a stated span), and the overlay form does not support that.

## 5. Caveats a reader needs

1. **Quarter probabilities near 100% are an artifact of independent clocks.** With four or five independent renewal processes, an empty quarter is almost impossible. Anthropic has had empty quarters (FACT: no release day in Q2 2023 or Q3 2024), and a company-wide hold is a common shock that would hit every family at once. The pause announced 2026-11-30 is exactly such a shock. Read "P(≥1 release in a quarter)" as an upper bound. INFERENCE: a value nearer 90–95% for Q1 2027 is easier to defend than 99.6%. This is a judgement; the repo has no data to fit it.
2. **No learning after the first simulated release.** A path whose Opus ships late keeps its posterior draw (step 2 already conditions on that) but does not refit with the new gap and does not move the recency weights.
3. **Haiku's count rests on three gaps (236, 345, 357 d)**, and the model has no Sonnet-to-Haiku link. Every Haiku since Claude 3 came 9–16 days after a Sonnet release (diagnostics D5b; proposed experiment E20). With 3.3 Sonnet releases expected in 2027 and a 4-in-9 follow rate, that link implies about 1.5 Haikus, close to the simulation's 1.46, but it would move the dates: Haiku would cluster 1–3 weeks after a Sonnet, not near the cadence median of 2027-07-09.
4. **The model has no notion of the pretraining delay.** FACT (per the brief and `data/overlays.json`): the essay says next-model pretraining was "delayed … by at least six weeks, from November to January". UNKNOWN: which family or generation that model is, and how long Anthropic takes from pretraining start to release. The repo has no data on that interval. INFERENCE: if that model is the gen-6 base, a gen-6 debut in H1 2027 (the clock's 54% by June 30) looks optimistic. A pretraining run that starts in January would have to finish, be post-trained and pass safety evaluation in under six months. I would put more weight on H2 than the clock does, but I have not quantified this and it is not in any number above.
5. **The model sits below the market before releases** (diagnostics D1, D2). Every "P(next by …)" in the first half of 2027 is more likely low than high (LEARNINGS standing rule 1). The counts are less affected: a release that comes three weeks earlier rarely changes the year's total.
6. **Version labels:** "6.x" uses an independent generation clock and assumes every family moves to 6 at the debut. In fact (D4) families joined generation 5 over 0–183 days (Mythos 0, Fable 63, Sonnet 84, Opus 108, Haiku 183). So "P(a 6.x of this family in 2027)" is probably high for Haiku and Opus and about right for the first family to move.
