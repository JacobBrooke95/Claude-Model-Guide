# Competitor release dynamics vs Anthropic: analysis

Folder: `forecast/research/2027/competitors/`. Written 2026-12-21. Code: `analysis.py` (same folder). Data: `forecast/data/competitor_releases.csv` merged with `proposed_competitor_releases.csv` (corrections applied, additions appended), `forecast/data/anthropic_releases.csv`, and `leadership_timeline.csv` (built from Epoch AI's ECI CSV, fetched 2026-12-21 13:20 UTC).

## 0. Pre-registration (written before any of the event-study numbers below were computed)

This section was written and saved before `analysis.py` computed any statistic in §3b. Nothing in it was changed afterwards; anything added later is marked "post hoc".

**Question.** After a competitor release takes the frontier top score, does the hazard of an Anthropic release change over the next 7, 30 and 60 days relative to Anthropic's baseline rate? And the reverse: after an Anthropic release (or an Anthropic release that takes the top score), does the hazard of a competitor flagship release change?

**Anthropic outcome series (A).** Distinct calendar dates in `anthropic_releases.csv` (all families, GA and restricted), 2023-03-14 → 2026-12-21. Co-launches on one day count once. Secondary: GA-only dates.

**Competitor event sets.**
- **E1 (primary, independent):** competitor releases that became the #1 model on Epoch's ECI at release (a new running maximum in `leadership_timeline.csv`, lab ≠ Anthropic). Uses Epoch's current-vintage scores applied retroactively.
- **E2 (secondary, the repo's own label):** competitor rows with `took_sota = 1` in the merged table (any tier). Same-day duplicates collapse to one event.

**Statistic.** For window W ∈ {7, 30, 60} days: S = number of Anthropic release dates in (t, t+W] summed over events t, divided by the expected count under the baseline rate (Anthropic release days ÷ study-period days × exposed days). Windows are truncated at 2026-12-21 and exposure counted accordingly. Reported as a rate ratio (RR).

**Null and test.** Permutation test: shift all event dates together by a uniform random offset, circularly within the study period (preserves event spacing and Anthropic's own clustering), 10,000 draws; two-sided p = share of draws with |log RR| ≥ observed |log RR|. Interval: 95% percentile bootstrap over events (resample events with replacement, 5,000 draws).

**Reverse direction.** Same machinery with roles swapped: events = Anthropic release dates (R1) and Anthropic releases that set a new ECI maximum (R2); outcome = distinct dates of competitor flagship releases (`is_major = 1`, any lab).

**Lead/follow check.** For every competitor flagship release, signed gap to the nearest Anthropic release date; compare the share falling in [−7, −1] vs [+1, +7] days (sign test), and the same-day share vs permutation.

**What would count as an effect.** RR outside [0.67, 1.5] with permutation p < 0.05 at 30 days, in both E1 and E2. Anything else is "no detectable effect". Multiple windows and two event sets mean ~12 tests; with alpha 0.05 roughly one false positive is expected, so a single significant cell is not a finding.

**Expected power (stated up front).** E1 will have roughly 10–15 events and Anthropic about 30 release dates in ~1,380 days (≈0.022/day, ≈0.65 per 30 days). An RR of 2 at 30 days is near the edge of detectability; anything smaller is not. This test is weak by construction, and a null does not show that there is no effect.

**Other pre-stated analyses (descriptive, no hypothesis test):** (a) per-lab inter-release gap distributions for `is_major = 1` releases by year; (c) count of frontier releases (any lab, `is_major = 1` plus all `tier = flagship`) with dates in Dec 18 → Jan 5 of each winter, against a uniform expectation of 19/365 of the year's releases; (d) 2027 expected flagship counts per lab under the 2025-01-01 → 2026-12-21 rate and the full-history rate, with Poisson 80% intervals.

---

*Everything below was written after running `analysis.py` (2026-12-21 ~14:00 UTC). Section 0 above is unchanged.*

## 1. Data used

- Merged competitor table: 118 original rows + 13 corrections + 30 additions = 161 rows (`merged_competitor_releases.csv`). Corrections and additions, each with an opened source, are in `proposed_competitor_releases.csv`.
- Anthropic: 27 distinct release dates (26 GA dates), 2023-03-14 → 2026-11-09.
- Leadership: 24 ECI leadership spells, 2023-02-24 → today (`leadership_timeline.csv`, `leadership_timeline.png`).

## 2. Frontier leadership (Epoch ECI, current vintage)

| Lab | Days holding ECI #1, 2023-01-01 → 2026-12-21 | Spells |
|---|---|---|
| OpenAI | 1,097 (≈79%) | 15 |
| Anthropic | 242 (≈17%) | 6 |
| Google DeepMind | 39 (≈3%) | 2 |
| Meta | 18 | 1 |

FACT (Epoch CSV): Anthropic held the top ECI from 2026-06-09 (Fable 5) to 2026-09-03 (GPT-6 Astra), and again 2026-11-09 (Fable 5.2, 172.5) → 2026-12-11 (GPT-6.3 Astra, 174.7, CI 171.0–178.9). In 12 of 23 leadership changes the new leader's CI low end was not above the previous leader's point score (two of those 12 have no CI in the Epoch file), so about half of all "new #1" events are within noise. Leadership changed 7–8 times a year in 2024–2026 (2 in 2023). The frontier ECI rose 19.7 points in 2024, 16.1 in 2025, 17.3 in 2026 to date: no sign of a plateau on this index.

FACT (Artificial Analysis leaderboard page, fetched 2026-12-21): the current Intelligence Index top is Claude Fable 5.2 (Max) 61.6 vs GPT-6.3 Astra (Max) 61.5, Gemini 4 Neon (Xhigh) 59.1. So the two independent aggregators disagree on who leads today; the lead is within noise on both. AA history was not available, so the timeline uses Epoch only.

Google never set a new ECI maximum in 2026 (Gemini 4 Argon 166.5 < GPT-6 Astra 169.1; Neon 170.5 < Fable 5.2 172.5), although its posts and the repo's `took_sota` column credit Argon with LMArena #1. "Took the top score" depends heavily on which leaderboard.

The repo's `benchmark_leadership.csv` ECI rows are stale relative to the current Epoch vintage: they end at GPT-6 Astra "→ 2026-10-30", miss Fable 5.2 (11-09) and GPT-6.3 Astra (12-11), and list GPT-5.3 Codex as a 2026-02-05 leader, which the current vintage no longer has (GPT-5.2 Pro 157.4 stays ahead). Epoch revises scores; any leadership label should carry its fetch date.

## 3a. Inter-release gaps (is_major = 1; `gaps_by_year.png`)

Pooled across nine competitor labs, median gap between a lab's consecutive major releases (by year of the later release):

| Year | n gaps | median (days) | IQR |
|---|---|---|---|
| 2023 | 3 | 210 | 144–237 |
| 2024 | 11 | 145 | 99–233 |
| 2025 | 18 | 108.5 | 83–188 |
| 2026 | 26 | 83.5 | 52–144 |

Major releases per year, all competitor labs: 7 (2023), 13 (2024), 21 (2025), 27 (2026 to date, plus Amazon). Per lab, 2026 median gaps: OpenAI 77 d, xAI 59 d, Alibaba 75 d, Google 93 d, Moonshot 99 d. Anthropic's gap between any two releases: median 133 → 99 → 75 → 21 days (2023 → 2026); its 2026 cadence (13 release dates) is far faster than any competitor's major cadence, though that compares all Anthropic releases with competitors' majors only.

INFERENCE: the industry is still speeding up, not plateauing; the gap shrank ~25% a year. But the 2026 compression comes partly from labelling: labs ship numbered point releases every 1–3 months (GPT-6.1/6.2/6.3, Qwen 3.6/3.7/3.8, Grok 4.5/4.6/4.7), and the `is_major` coding is not consistent across labs (every Qwen point release is major; Gemini 4 Neon and GPT-6.2/6.3 are not). Generation steps (GPT-5 → GPT-6: 13 months; Gemini 3 → 4: 10.5 months; DeepSeek V3 → V4: 16 months) have not compressed as much.

## 3b. Event study (pre-registered in §0)

Rate ratio (RR) = observed Anthropic release dates in the window ÷ expected at the baseline rate (0.59 per 30 days). p = circular-shift permutation (10,000); 95% interval = bootstrap over events. `event_study.png`.

| Events → outcome | n events | 7 d RR [95%] p | 30 d RR [95%] p | 60 d RR [95%] p |
|---|---|---|---|---|
| E1 competitor takes ECI #1 → Anthropic release | 17 | 0.43 [0–1.29] 0.35 (1 obs / 2.3 exp) | **0.42 [0–0.91] 0.04** (4 / 9.6) | 1.05 [0.72–1.40] 0.78 (20 / 19.0) |
| E2 competitor `took_sota=1` → Anthropic release | 27 | 1.35 [0.27–2.43] 0.59 | 0.69 [0.38–1.07] 0.22 | 0.85 [0.60–1.13] 0.51 |
| E1 → Anthropic GA dates (secondary) | 17 | 0.45 0.36 | 0.43 [0–0.97] 0.054 | 1.04 0.87 |
| R1 Anthropic release → competitor major | 27 | 1.63 [0.98–2.39] 0.16 | 1.35 [0.94–1.75] 0.14 | 1.34 [1.12–1.55] 0.04 |
| R2 Anthropic takes ECI #1 → competitor major | 6 | 0.98 1.00 | 1.14 0.77 | 1.32 0.34 |

**Verdict under the pre-stated rule: no detectable effect in either direction.** The rule needed RR outside [0.67, 1.5] with p < 0.05 at 30 days in both E1 and E2; only E1 qualifies (E2 RR 0.69, p 0.22). Two of 15 cells have p < 0.05, about what chance gives across 15 tests.

Post hoc, labelled as such (`posthoc.py`, `posthoc.json`):
- The E1 30-day dip is not suppression of Anthropic's output: the 60-day window is back at RR 1.05, because 16 Anthropic releases fall in days 31–60 after a competitor takes #1 (≈9.4 expected). If anything, this hints Anthropic ships 1–2 months after being overtaken rather than within a month. With 17 events this is a hypothesis, not a finding. It matches the sign of the repo's excluded competitor term (γ slightly negative).
- The R1 60-day "effect" is a trend artefact: both series accelerate over 2023–2026, so they co-cluster in late periods. With a local baseline (outcome rate within ±180 days of each event), R1 falls to RR 1.11 at 30 and 60 days; E1 30-day stays low (0.38).
- Lead/follow: of 67 competitor major-release dates, 14 fell 1–7 days after an Anthropic release and 9 fell 1–7 days before (sign test p = 0.41). Same-day coincidences: 2 (GPT-4 / Claude 1 on 2023-03-14; Grok 4.20 / Sonnet 4.6 on 2026-02-17) vs 1.3 expected (p = 0.37). Neither "Anthropic leads" nor "Anthropic follows" is detectable.

Sample-size warning: 17 and 27 events, 27 outcome dates. The minimum detectable RR at 30 days is about 2 (or about 0.4). The test cannot rule out a real ±30–50% effect.

## 3c. Clustering around holidays and conferences

Frontier releases (`is_major = 1` or `tier = flagship`) from any lab dated Dec 18 → Jan 5:

| Winter | Frontier releases | Uniform expectation | Releases | Anthropic |
|---|---|---|---|---|
| 2023/24 | 0 | 0.6 | none | none |
| 2024/25 | 2 | 1.2 | o3 announcement (OpenAI, 12-20, not available until 2025-04-16); DeepSeek-V3 (12-26) | none |
| 2025/26 | 1 | 1.6 | GLM-4.7 (Z.ai, 12-22) | none |
| 2026/27 (to 12-21) | 0 | 1.3 for the full window | none (only Gemini Helium mid-tier and Muse Glimmer 1.5 small, both 12-18) | none |

Any tier adds Gemini 2.0 Flash Thinking (12-19-2024) and GPT-5.2-Codex (12-18-2025). FACT: no Anthropic release has ever fallen in Dec 18 → Jan 5 (4 winters; Anthropic's latest-in-year release dates were 2023-11-21, 2024-11-04, 2025-11-24, 2026-11-09). No US lab has shipped a generally available frontier model in the window; the window's frontier releases are Chinese open-weight labs (DeepSeek, Z.ai) and an OpenAI announcement. The window looks like a mild trough for US labs, not a pre-holiday surge. The ramp sits just before it: Dec 1–17 held DeepSeek-V3.2, Mistral Large 3, GPT-5.2 and Gemini 3 Flash in 2025, and Amazon Ergo, GPT-6.3 Astra, Gemini Titanium, Mistral 5 in 2026.

Conference weeks (±3 days; conference dates for 2023–2025 from memory, not re-verified; 2026 dates from the repo's own notes): Google I/O 3 frontier release-days vs 1.85 uniform; OpenAI DevDay 3 vs 1.85; NeurIPS opening 3 vs 1.39. All are small counts with weak enrichment. Weekdays (2025–26 frontier release-days): Tue 20, Wed 13, Thu 13, Mon 10, Fri 7, weekend 3. Anthropic: Tue 11, Mon 7, Thu 5, Wed 3, Fri 1.

## 3d. 2027 reference class (expected flagship / `is_major` releases in 2027; Poisson 80% interval)

| Lab | 2025–26 rate | 80% PI | Full-history rate | 80% PI | 2026 actual |
|---|---|---|---|---|---|
| OpenAI | 4.6 | 2–7 | 3.7 | 1–6 | 4 |
| xAI | 4.1 | 2–7 | 3.5 | 1–6 | 5 |
| Alibaba | 4.1 | 2–7 | 4.2 | 2–7 | 5 |
| Google DeepMind | 2.5 | 1–5 | 2.5 | 1–5 | 3 |
| Moonshot AI | 2.5 | 1–5 | 3.5 | 1–6 | 4 |
| DeepSeek | 2.0 | 0–4 | 2.3 | 0–4 | 1 |
| Meta | 1.5 | 0–3 | 1.8 | 0–4 | 2 |
| Z.ai | 1.5 | 0–3 | 2.5 | 1–5 | 1 |
| Mistral AI | 1.0 | 0–2 | 1.4 | 0–3 | 1 |
| **Anthropic, all release dates** | 9.7 | 6–14 | 7.2 | 4–11 | 13 |
| **Anthropic, Opus/Fable/Mythos/legacy dates** | 6.1 | 3–9 | 4.2 | 2–7 | 9 |

INFERENCE: these are flat-rate reference classes. With rates rising ~25–30% a year, the 2025–26 rate likely understates 2027 for competitors. For Anthropic, the 2026-11-30 pause and the pretraining delay of at least six weeks (common brief) are a regime break that no rate here captures.

## 4. Caveats

- The `is_major` and `took_sota` labels were coded by different runs with different rules (LMArena, SWE-bench, ECI), and LMArena could not be checked (blocked). E1 uses Epoch only for that reason.
- ECI is applied retroactively with current-vintage scores, so "who led at the time" is reconstructed, not observed. Epoch dates some models by API date, not announcement date (e.g. Gemini 4 Argon 10-13 vs announcement 09-30).
- Date conventions differ by row: restricted preview (Gemini 4 Argon/Carbon) vs GA (GPT-5.6). In 2026 both Google and OpenAI moved to preview-then-GA, 13 days apart, the same shape as Anthropic's Mythos.
- 2026-12-21 is mid-window for the last events; windows are truncated and exposure-adjusted.
