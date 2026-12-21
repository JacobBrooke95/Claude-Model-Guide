# Diagnostics not run before (data to 2026-12-21)

Reproduce: `cd forecast && python3 research/2027/data_crunch/diagnostics.py` (about 2 minutes). Full tables are in `diagnostics_tables.md` and the numbers in `diagnostics_results.json`. I checked `LEARNINGS.md` and `EXPERIMENTS.md` first; none of D1–D8 appears there in this form. D2a repeats the Fable 5.2 post-mortem table and is included only as context. Every number below comes from repo files. FACT means read from the data; INFERENCE means mine.

## Summary: the eight findings that matter

1. **The model is late at short leads, and the size is large.** In the backtest event view, the forecast made 7 days before each of 22 releases put the release below its own lower quartile **22 times out of 22** (PIT < 0.25). Its median was a median 54 days late. At 14 days before: 20 of 22, 48 days late. The EWMA's median error at the same leads was −4.5 days (D2c). Caveat: these rows condition on the outcome, which flatters "due now" models; a calibrated model would still have about 5–6 of 22 below 0.25, not 22.
2. **The model barely separates "release this week" from "release in three months."** In backtest window questions, for a release 0–6 days away it gave P(within 30 d) = 0.26 (tuning) and 0.34 (holdout). When the release was 60+ days away it gave 0.19 and 0.17. Cadence alone: 0.19–0.23 against 0.15–0.19. Signals add about +0.02 to +0.08. The EWMA gave 0.43 against 0.10–0.31 (D2d).
3. **In the signal layer the binding constraint is the false-alarm floor, not the cap.** Every class's λ sits on its 0.01-per-family-day floor. For any sighting older than about a week, q × lead density (0.004–0.026) is no larger than λ, so the raw likelihood ratio is 1.4–3.6 and the cap of 5 never binds. After the ρ = 0.5 tempering, a class can multiply a day's probability by at most 1.2–1.9. The cap bound only for a 1-day-old Fable client string (11-08) and the 3-day-old Opus first-party post (12-21) (D8). This is where the "seven A/B rows, never above 49%" failure comes from.
4. **Gaps are still shrinking after the model's change point.** On the 15 same-family gaps that ended on or after 2025-06-01, the pooled slope is −0.31 log-units a year (80% bootstrap −0.61 to −0.16): gaps about 27% shorter each year. The model holds the level flat after 2025-06-01. Opus drives this (444 → 60 d), and Sonnet is flat (D7). Company-level median gap between release days: 56 d (2024), 55 (2025), 21 (2026).
5. **Every Haiku release since Claude 3 came 9–16 days after a Sonnet release (4 of 4).** 4 of 9 Sonnet releases were followed by a Haiku within 21 days. The base rate is 0.07 (the share of days with a Haiku in the next 21) (D5b). Two of the four Haikus were announced on the Sonnet's launch day and shipped later. The model has no such link.
6. **Forward calibration by horizon** splits along the same line. Up to 30 days, nearly every question resolved NO and the model scored at or better than the market (Brier 0.151 against 0.188 at 15–30 d on 11 market rows). At 31–92 days the questions resolved YES (Fable/Mythos 5.2) and the market won by a wide margin (0.191 against 0.067; 0.194 against 0.004) (D1). Few blocks: read this as a pattern, not a measurement.
7. **The first grade A/B signal leads a release by a median of 14 days** (IQR 7–34; 68% within 30 d, 91% within 75 d; 22 releases). Codes ranked by median lead: EAP partner 4.5 d, client string 5, red team 9, cloud catalog 10, tipster 10, first-party doc 10.5, press 11, A/B routing 11 (D3). The open Opus 5.6 A/B routing row (28 days old) is already older than 84% of resolved true sightings (D3c).
8. **Weekday and month effects are weak beyond "no weekends, few Fridays".** Weekday chi-square p = 0.15. Tuesday rose from 1/5 and 1/6 days (2024, 2025) to 6/13 (2026). Month-of-year: p = 0.59, no power. The Dec 20 – Jan 4 freeze is supported only by three empty windows that had low expected counts (D6).

## D1. Forward log: calibration by horizon

Resolved rows only (a checkpoint passed, or a release happened). Per-family targets from `forecast_log.csv`. Horizon = checkpoint − origin.

| Horizon | Rows | Blocks | Mean p | Happened | Brier (rows) | Brier (block mean) | Rows with market | Model on those | Market |
|---|---|---|---|---|---|---|---|---|---|
| 0–7 d | 45 | 5 | 0.027 | 0.00 | 0.002 | 0.002 | 10 | 0.008 | 0.008 |
| 8–14 d | 35 | 4 | 0.071 | 0.00 | 0.011 | 0.013 | 7 | 0.048 | 0.058 |
| 15–30 d | 40 | 5 | 0.178 | 0.15 | 0.058 | 0.069 | 11 | 0.151 | 0.188 |
| 31–60 d | 11 | 4 | 0.502 | 0.73 | 0.133 | 0.083 | 5 | 0.191 | 0.067 |
| 61–92 d | 8 | 1 | 0.746 | 1.00 | 0.073 | 0.073 | 1 | 0.194 | 0.004 |
| 93+ d | 32 | 1 | 0.901 | 1.00 | 0.014 | 0.014 | 0 | | |

Blocks: Fable+Mythos before 11-09 (54 of 56 rows yes), and four blocks with every resolved row no (Opus, Sonnet, Haiku, Fable+Mythos after 11-09). The only YES questions in the forward record are from one release day. On those the model averaged 0.70–0.85 and the market 0.88–0.93. INFERENCE: the model wins short-horizon NO questions because it is low in general, not because it is sharp. The forecast that will test this is the open Opus year-end rung (D2b).

## D2. How the forecasts moved before releases

**D2a, Fable/Mythos 5.2 (forward).** From the four frozen snapshots: Fable P(by Nov 30) went 0.38 → 0.49 → 0.45 → 0.45 while the market stayed at 0.83–0.89. P(by the release day) fell from 0.26 to 0.06 in the last week. (This repeats `LEARNINGS.md` 2026-11-10.)

**D2b, the open Opus cycle (forward).** P(next Opus by 2026-12-31), every third origin:

| Origin | Model | Market | Overlay | Market − model |
|---|---|---|---|---|
| 10-30 | 0.65 | 0.89 | | +0.24 |
| 11-13 | 0.63 | 0.90 | | +0.26 |
| 11-28 | 0.60 | 0.92 | | +0.33 |
| 12-01 | 0.54 | 0.72 | 0.40 | +0.18 |
| 12-11 | 0.50 | 0.53 | 0.37 | +0.03 |
| 12-14 | 0.36 | 0.57 | 0.25 | +0.21 |
| 12-19 | 0.23 | 0.73 | 0.16 | +0.50 |

The model has fallen steadily as the year end approaches with no release; the market fell after the pause essay and then recovered after the 12-18 safeguards post. This is the largest model–market gap on record. One way or the other it resolves on 12-31 and is worth a dedicated post-mortem whichever way it goes.

**D2c, backtest event view** (`output/final_events.pkl`, v3c-post-review): the forecast made N days before each release.

| When made | n | Mean PIT | PIT < 0.25 | PIT > 0.75 | Median error, model (d) | In 80% | Median error, EWMA (d) | EWMA in 80% |
|---|---|---|---|---|---|---|---|---|
| day after previous release | 22 | 0.49 | 18% | 23% | +6.5 | 86% | −0.5 | 88% |
| 60 d before | 19 | 0.36 | 26% | 0% | +32 | 95% | −4 | 87% |
| 30 d before | 22 | 0.23 | 55% | 0% | +40.5 | 95% | −4.5 | 94% |
| 14 d before | 22 | 0.15 | 91% | 0% | +48.5 | 73% | −4.5 | 94% |
| 7 d before | 22 | 0.10 | 100% | 0% | +54.5 | 45% | −4.5 | 94% |

INFERENCE: from the day after the previous release the model is calibrated (mean PIT 0.49). It becomes biased late the closer the release is. The cadence hazard is too flat (Weibull shape about 2.2–2.4 at σ ≈ 0.42–0.45) to concentrate mass, and the signal layer cannot concentrate it either (D8). That is the mechanism behind the known failure. It is not the same as "the cadence is too slow", which is a separate and smaller effect (D7).

**D2d, backtest window questions**, P(within 30 d) by days until the next release (v3c `final` column, per-family targets):

| Days to next | Period | Rows | Model (final) | Cadence | + signals | EWMA | Climatology |
|---|---|---|---|---|---|---|---|
| 0–6 | tune / lock | 6 / 15 | 0.26 / 0.34 | 0.19 / 0.23 | 0.20 / 0.31 | 0.44 / 0.43 | 0.10 / 0.16 |
| 7–13 | tune / lock | 6 / 16 | 0.25 / 0.31 | 0.19 / 0.24 | 0.20 / 0.28 | 0.43 / 0.41 | 0.10 / 0.16 |
| 14–29 | tune / lock | 14 / 42 | 0.26 / 0.26 | 0.21 / 0.23 | 0.21 / 0.24 | 0.42 / 0.35 | 0.12 / 0.17 |
| 30–59 | tune / lock | 26 / 68 | 0.19 / 0.22 | 0.15 / 0.20 | 0.15 / 0.20 | 0.28 / 0.26 | 0.12 / 0.19 |
| 60+ | tune / lock | 119 / 94 | 0.19 / 0.17 | 0.15 / 0.19 | 0.15 / 0.20 | 0.31 / 0.10 | 0.08 / 0.14 |

In the holdout, signals moved the 0–6-day bucket from 0.23 to 0.31. That is the only bucket where they did real work.

## D3. Which signals led releases

From `data/signals.csv`: true sightings with a lead, Fable+Mythos co-launch rows counted once, 79 sighting-release pairs.

| Code | n | Releases | Median lead | IQR | Range | ≤ 7 d | ≤ 30 d | Share A/B |
|---|---|---|---|---|---|---|---|---|
| EAP_PARTNER | 4 | 4 | 4.5 | 3.5–10 | 2–25 | 75% | 100% | 0% |
| CLIENT_STRING | 23 | 17 | 5 | 1–16 | 0–70 | 57% | 96% | 74% |
| RED_TEAM | 6 | 5 | 9 | 7–23 | 4–32 | 33% | 83% | 83% |
| CLOUD_CATALOG | 7 | 6 | 10 | 5–22 | 0–149 | 29% | 86% | 29% |
| TIPSTER | 15 | 10 | 10 | 1–35 | 0–88 | 40% | 73% | 47% |
| FIRST_PARTY_DOC | 12 | 11 | 10.5 | 8–14 | 0–45 | 17% | 92% | 92% |
| PRESS_REPORT | 8 | 8 | 11 | 7–98 | 2–332 | 25% | 75% | 88% |
| AB_ROUTING | 3 | 2 | 11 | 10–32 | 9–52 | 0% | 67% | 33% |

- By grade the leads hardly differ (median A 12, B 9.5, C 8 d). Grade predicts existence, not timing (LEARNINGS rule 3 agrees).
- By source: the owner's vault desk checks (27 pairs, median 12 d) and TestingCatalog (16, median 6) together supply over half of all leads. TestingCatalog feeds client strings, red-team and tipster rows, which supports the tempering between those classes. Infra rows (first-party docs, cloud catalogs) come from TestingCatalog only 2 times in 20 (FACT, source URLs in `signals.csv`).
- **First signal per release** (D3b): first grade A/B signal median 14 d (IQR 7–34). The longest A/B leads: Claude 3 (a 2023 pitch-deck story, 332 d), Fable 5 (client string, 70 d), Opus 5 (first-party doc, 45 d), Fable 5.1 (tipster, 49 d). The last A/B sighting before launch is usually 0–2 days out, so `sig_recent` shortens the class leads by construction. Four releases have no logged signal: Haiku 4.5, Sonnet 3.5, Sonnet 3.5 (new), Sonnet 4.5.
- **Open sightings on 2026-12-21** (D3c): Opus 5.6 A/B routing (C, 28 d old; only 16% of resolved true sightings ran longer); Opus tipster (C, 42 d; 27%); Sonnet 5.6 client string (A, 17 d; 17%); Haiku 5.6 client string (C, 22 d; 13%); the Opus first-party post (A, 3 d; 92%). Of the historical sightings that did run longer than these ages, 50–75% shipped within the next 30 days. INFERENCE: on hindsight-collected leads, the Sonnet and Opus artifacts are in the upper tail but not outside it. Fable 5.2's 20–27-day leads were in the same place.

## D4. Version steps and generation gaps

- Steps since Claude 3 (24 same-family steps): +0.1 eleven times (median gap 75 d), +0.5 five (108 d), +0.4 once (Opus 4.1 → 4.5, 111 d), new generation seven (133 d). Since 2025: +0.1 ten times at a median of 74 d. **Small steps come faster than big ones**, consistent with "x.1 is a refresh, x.5 and N.0 are new training runs" (INFERENCE).
- Opus within generation 4: 4 → 4.1 → 4.5 → 4.6 → 4.7 → 4.8 (six releases). Generation 5 so far: 5, 5.5. Fable/Mythos 5 → 5.1 → 5.2 (+0.1 each). Sonnet alternates +0.5 / +0.1 / new generation. Haiku makes only half-steps or new generations (3 → 3.5 → 4.5 → 5.5) and is always the last family to move.
- Generation debuts: 2023-03-14, 2023-07-11, 2024-03-04, 2025-05-22, 2026-04-07 (Mythos Preview; the release table marks it generation 5, `engine/params.py` uses Fable 5 on 2026-06-09). Gaps: 119, 237, 444, 320 (or 383) d. On 2026-12-21, 258 (or 195) days have passed since the gen-5 debut. The clock is insensitive to that choice (75.1% against 75.5% by end-2027).
- Lag from a generation's debut to each family's first release in it: gen 4: Opus 0, Sonnet 0, Haiku 146 d. Gen 5: Mythos 0, Fable 63, Sonnet 84, Opus 108, Haiku 183 d. **A new generation rolls through the lineup over three to six months; it does not land all at once.**

## D5. Co-launch patterns

- 24 distinct release days for 29 modelled-family models. Same-day combinations: Fable+Mythos 3 times (every GA Fable release), Opus+Sonnet twice (Claude 3, Claude 4), otherwise single families. Haiku has never shared a day with another family.
- 2026 release-day gaps: 12, 49, 9, 42, 12, 21, 24, 39, 21, 6, 9, 33 days (median 21, longest 49).
- Transitions (which family ships next): after Sonnet, Haiku 4 times out of 9, Opus 3, others 2. After Opus, Sonnet 3 of 7, Opus 2, Fable 2.
- **D5b, Haiku after Sonnet**: Haiku 3 came 9 d after Sonnet 3; Haiku 3.5 13 d after Sonnet 3.5 (new); Haiku 4.5 16 d after Sonnet 4.5; Haiku 5.5 9 d after Sonnet 5.5. That is 4 of 4 Haiku releases, and 4 of 9 Sonnet releases had a Haiku within 21 d, against a base rate of 0.07 for any 21-day window. The first two were announced together with the Sonnet and shipped later (`anthropic_releases.csv` notes). → proposed experiment E20.

## D6. Weekday and month effects

| Weekday | Release days (n = 24) | Share | Posterior 80% interval |
|---|---|---|---|
| Mon | 7 | 29% | 17–39% |
| Tue | 8 | 33% | 20–42% |
| Wed | 3 | 13% | 6–22% |
| Thu | 5 | 21% | 12–31% |
| Fri | 1 | 4% | 2–13% |

No weekend release, ever. Chi-square against uniform Mon–Fri: p = 0.15 (0.03 with the three legacy releases). Tuesday by year: 1/5 (2024), 1/6 (2025), 6/13 (2026), so the profile is changing. The engine's weekday profile pools all years with α = 1 smoothing, so it is already close to these shares.

Month of year (release days per observed month, 2024-03 → 2026-12): every month's 80% interval overlaps the overall rate of 0.71; p = 0.59. December and January have 0 release days in 2–3 observations each; February has 3 in 2. The freeze (Dec 20 – Jan 4, ×0.25) has three empty windows behind it, but at 2024–25 rates the expected count per window was about 0.2–0.3. At the last-12-month rate (13 release days a year) one window expects 0.57, and P(0) = 0.57. Weak support, consistent with a prior.

## D7. Are gaps shrinking? (2023 → 2026)

| Family | Gaps (d) | Slope (log-units a year) | 80% interval | Gap multiplier a year |
|---|---|---|---|---|
| Opus | 444, 75, 111, 73, 70, 42, 57, 60 | −1.19 | −1.77 to −0.61 | 0.30 |
| Sonnet | 108, 124, 125, 87, 130, 141, 133, 90 | 0.00 | −0.13 to 0.13 | 1.00 |
| Haiku | 236, 345, 357 | +0.21 | −0.11 to 0.54 | 1.24 |
| Mythos | 63, 84, 69 | (3 gaps) | — | — |
| Fable | 84, 69 | (2 gaps) | — | — |

- Pooled with family fixed effects (Mythos dropped as a duplicate of Fable, 21 gaps): −0.18 a year (80% bootstrap −0.53 to +0.04), a multiplier of 0.84.
- **Gaps ending after 2025-06-01 only (15 gaps): −0.31 a year (−0.61 to −0.16)**, a multiplier of 0.73 (0.54–0.85). The model's change-point form assumes a slope of 0 in this period. The model's own posterior β (0.72, 90% interval 0.03–1.26) applies only before the break. INFERENCE: Opus's fall from 111 to 42–60 days carries most of this, and both Sonnet and Fable/Mythos are flat or slightly longer, so "Anthropic is accelerating" is true at company level (more families, release days 56 → 21 d apart) more than within a family.
- Company level: release days per year 5 (2024), 6 (2025), 13 (2026); models 6, 7, 16. Half-years: 3, 4, 8, 8 models from 2025 H1 to 2026 H2, flat across 2026.

## D8. Which constraint binds in the signal layer

At each origin and family, for each visible sighting: q (detection rate), λ (false-alarm rate, floor 0.01), the largest q × lead density over the next 60 days, the raw ratio against the far-future value, and the most the class can multiply a day's probability by after the cap (5) and tempering (power 0.5). Live configuration, EWMA left out.

| Origin, family | Class (code, grade, age) | q | λ | max q·pdf | Raw ratio | After cap and tempering | P30 cadence → + signals |
|---|---|---|---|---|---|---|---|
| 10-30 Fable | report (press B, 10 d) | 0.56 | 0.010 | 0.015 | 2.5 | 1.59 | 0.29 → 0.44 |
| | client (B, 11 d) | 0.77 | 0.010 | 0.019 | 2.9 | 1.71 | |
| | soft (tipster B, 13 d) | 0.40 | 0.010 | 0.007 | 1.7 | 1.32 | |
| | infra (catalog A, 17 d) | 0.56 | 0.010 | 0.009 | 1.9 | 1.38 | |
| 11-08 Fable | client (B, 1 d) | 0.77 | 0.010 | 0.090 | 10.0 → cap 5 | 2.24 | 0.26 → 0.50 |
| | infra (first-party A, 7 d) | 0.56 | 0.010 | 0.026 | 3.6 | 1.89 | |
| | report (B, 19 d) | 0.56 | 0.010 | 0.008 | 1.8 | 1.33 | |
| | soft (B, 22 d) | 0.40 | 0.010 | 0.004 | 1.4 | 1.17 | |
| 12-21 Opus | infra (first-party A, 3 d) | 0.58 | 0.010 | 0.043 | 5.3 → cap 5 | 2.24 | 0.37 → 0.49 |
| | soft (C, 16 d) | 0.48 | 0.010 | 0.007 | 1.7 | 1.32 | |
| | report (A/B routing C, 28 d) | 0.63 | 0.010 | 0.005 | 1.5 | 1.24 | |
| 12-21 Sonnet | client (A, 17 d), soft, report | 0.78 | 0.010 | 0.008 | 1.8 | 1.35 | 0.23 → 0.28 |

- λ is on its floor for every class at every origin. The fitted rates are 4–7 times lower (for example client: 2 resolved false rows in the era, (2 + 0.5)/1460 ≈ 0.0017).
- The cap binds only for very fresh sightings. Everything else is limited by λ, then halved again in log terms by ρ.
- INFERENCE: lowering the cap (E0, rejected) could only hurt, and raising it alone would change almost nothing. The levers are λ, the tempering, and an existence term, which are proposed experiments E14, E15 and E16.
