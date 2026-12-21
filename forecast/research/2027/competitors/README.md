# Competitors: release history audit, leadership timeline, competitive dynamics

Research folder for the 2027 forecast. Written 2026-12-21. Nothing outside this folder was edited. Nothing was committed.

## Files

| File | What it is |
|---|---|
| `proposed_competitor_releases.csv` | 43 rows in the same columns as `data/competitor_releases.csv`: 13 `CORRECT` rows (the note names the original row as `row (date, model)`) and 30 `ADD` rows. Every row cites a source that was opened 2026-12-21 13:20–13:40 UTC. |
| `build_proposed.py` | Generates the CSV above. |
| `leadership_timeline.csv` / `.png` | 24 spells of frontier leadership on Epoch's ECI (who held the running maximum, from when, by how much, and whether the margin clears the CI). |
| `analysis.md` | Pre-registration (§0, written before any test ran), then results for gaps, the event study, holiday and conference clustering, and the 2027 reference class. |
| `analysis.py`, `posthoc.py` | Reproduce everything: `python3 analysis.py <eci_scores.csv>` (from Epoch's `benchmark_data.zip`). Post hoc checks are kept separate and labelled. |
| `results.json`, `posthoc.json`, `merged_competitor_releases.csv` | Outputs. The merged table = original + proposals applied. |
| `gaps_by_year.png`, `event_study.png` | Plots. |

## Sources opened (fetched 2026-12-21, ~13:20 UTC)

- **OpenAI:** openai.com/news/rss.xml (full archive, 2023–2026), the model release notes help page, the platform changelog and the deprecations page.
- **Google:** the deepmind.google blog RSS and eight individual posts (Argon ×2, Carbon, Neon, Helium, Titanium, Gemini 3.5, Decision 2), the Gemini API changelog (served through AI Studio), and the Vertex AI release notes.
- **xAI:** docs.x.ai release notes.
- **DeepSeek:** api-docs.deepseek.com/updates.
- **Mistral:** mistral.ai/news and docs.mistral.ai changelog.
- **Z.ai:** docs.z.ai/release-notes/new-released.
- **Alibaba:** Alibaba Cloud Model Studio "newly released models".
- **Moonshot:** kimi.com research index and platform.kimi.ai.
- **Meta:** ai.meta.com/blog and research.meta.ai/blog.
- **Amazon:** aboutamazon.com Ergo post.
- **Hugging Face:** model APIs for Qwen, zai-org, moonshotai, deepseek-ai, mistralai and amazon.
- **Epoch AI:** epoch.ai/data, `benchmark_data.zip` and `eci_benchmarks.csv`.
- **Artificial Analysis:** the leaderboard page (current snapshot only).

## Ten most decision-relevant findings for Anthropic's 2027 releases

1. **FACT: No Anthropic release has ever fallen in Dec 18 → Jan 5** (four winters). Anthropic's last release of each year: 2023-11-21, 2024-11-04, 2025-11-24, 2026-11-09. Across all labs the window held 0, 2, 1 and (so far) 0 frontier releases, against about 1–1.6 expected at a uniform rate. The few were Chinese open-weight labs (DeepSeek-V3 12-26-2024, GLM-4.7 12-22-2025) plus OpenAI's o3 *announcement* (12-20-2024). No US lab has shipped a generally available frontier model in the window. This supports the model's existing Dec 20–Jan 4 freeze factor. (`analysis.md` §3c)
2. **FACT/INFERENCE: The competitor-response hypothesis is still not supported.** Pre-registered event study: after a competitor takes Epoch ECI #1 (n=17), Anthropic released less often in the next 30 days (RR 0.42 [0–0.91], p=0.04). But the repo's own `took_sota` events (n=27) give RR 0.69 (p=0.22), so the pre-stated rule (both definitions) fails. Two of 15 cells were significant, about chance level. This agrees with the repo's decision to exclude the γ term. (§3b)
3. **INFERENCE (post hoc, hypothesis only): "overtaken → ship in 1–2 months, not within 1".** After a competitor took #1, Anthropic releases were scarce in days 1–30 (4 vs 9.6 expected) and in excess in days 31–60 (16 vs 9.4). Mechanism: a lab cannot pull a release forward by weeks, but it can avoid launching into a rival's news cycle and then ship the next candidate. Testable by forward scoring only; there are too few events to fit. (§3b)
4. **FACT: The frontier is not plateauing.** Frontier ECI rose +19.7 (2024), +16.1 (2025), +17.3 (2026 to date). Leadership changed hands 7–8 times a year in 2024–26. Pooled competitor gaps between major releases shrank from a median of 210 days (2023) to 145, 108 and 84 (2026). Competitor major releases per year: 7, 13, 21, 27. (§2, §3a)
5. **FACT: OpenAI and Anthropic swap the ECI lead roughly monthly in H2 2026.** Fable 5 (06-09) → Opus 5 → Fable 5.1 → GPT-6 Astra (09-03) → Fable 5.2 (11-09) → GPT-6.3 Astra (12-11, 174.7 vs 172.5). About half of all "new #1" events are inside the CI. Artificial Analysis today has Fable 5.2 narrowly first (61.6 vs 61.5), so "who leads" is aggregator-dependent and noisy. (`leadership_timeline.csv`)
6. **FACT: Google and OpenAI adopted Anthropic's Mythos-style staged release in 2026.** Gemini 4 Argon: restricted "rolling out to a set of trusted cyber defenders through our Fairwind Program" (09-30), GA 10-13. Carbon: restricted 10-28, GA 11-10. GPT-5.6 Sol: preview 06-26, GA 07-09. Gemini Titanium (12-16) is restricted-only via "Fairwind Beacon". Preview → GA has been about 13 days at both labs. INFERENCE: a restricted preview is now an industry-standard precursor and a usable lead signal (about 2 weeks) for GA dates, Anthropic's included.
7. **FACT: Google retires flagships fast.** The Gemini API changelog of 2026-12-15 deprecated `gemini-4-argon` and routed it to `gemini-4-carbon`, 63 days after GA. In Q4 2026 Google shipped Argon, Carbon, Hydrogen, Neon and Helium (5 named models in 80 days). The competitive tempo Anthropic paused into (2026-11-30) is the fastest yet.
8. **FACT: 2027 reference class (flat rates, Poisson 80% intervals).** Major releases expected in 2027 at the 2025–26 rate: OpenAI 4.6 (2–7), xAI 4.1 (2–7), Alibaba 4.1 (2–7), Google 2.5 (1–5), Moonshot 2.5, DeepSeek 2.0, Meta 1.5, Z.ai 1.5, Mistral 1.0. Anthropic: all release dates 9.7 (6–14; full-history 7.2), Opus/Fable/Mythos dates 6.1 (3–9). INFERENCE: rates are still rising, so flat rates understate competitors. For Anthropic, the November pause and the pretraining delay are a regime break these rates cannot see; treat them as the no-pause counterfactual. (§3d)
9. **FACT: Anthropic's 2026 cadence was unusually dense.** Median gap between Anthropic release dates was 21 days in 2026 (13 dates), against 75 in 2025, and faster than any single competitor's major cadence (best: xAI 59 days). Its last release was 2026-11-09, 42 days ago. Mean-reversion and the pause both point the same way.
10. **FACT: New entrants are near but below the frontier.** Amazon Ergo (2026-12-01, "frontier open-weights", ECI 157.2), Tencent Hy4 (11-04, 160.8), Thinking Machines Inkling 2 Small (11-05, 159.0) and Reflection Beam (10-05) all sit 10–15 ECI points under the leaders. Mistral 5 Flash Preview (12-17) is at 160.4. No new lab threatens the ECI lead within a year on current gaps. The competitive pressure that matters for Anthropic's timing remains OpenAI, then Google.

## Corrections worth applying first (in `proposed_competitor_releases.csv`)

- **GLM-5.4:** dated 12-02 from a Mistral relay post. Z.ai launched it about 11-23 (Epoch; secondary reports). The old note says Z.ai's release-notes page lists GLM-5.4, but that page's model list ends at GLM-5.3-Flash (2026-08-26). Grade C until Z.ai publishes.
- **Grok Build 0.1:** 05-29 → **05-19** (xAI release notes; the x.ai/news source is blocked).
- **Qwen 3.8 Max:** 07-19 → **08-02** (Alibaba Model Studio; Epoch agrees). The 07-19 date was never readable (qwen.ai is a script shell).
- **DeepSeek V4.1 Flash:** 09-09 → 09-10 (DeepSeek change log).
- **Lab labels:** "Google" → "Google DeepMind", "Mistral" → "Mistral AI".
- **Relay sources replaced with first-party URLs:** GPT-5.6, GPT-6 Astra, GPT-6.1 Sol/Terra, GPT-6 Instant, GPT-5.4 mini, o3-pro.
- **Z.ai added:** it had only one row (GLM-5.4); seven are added (GLM-4.6, 4.7, 5, 5.1, 5.2, 5.3, 5.3-Flash).
- **Amazon added as a lab.**

## Data-quality caveats

- `is_major` and `took_sota` were coded inconsistently across runs. Every Qwen point release is major; Gemini 4 Neon and GPT-6.2/6.3 are not. `took_sota` mixes LMArena, SWE-bench and ECI. Gap and rate statistics inherit this. A rule-based recode (for example, `is_major` = new top model of the lab that raises the lab's ECI by ≥2) would fix it.
- Date convention is mixed: restricted-preview dates for Gemini 4 Argon/Carbon, GA dates for GPT-5.6. Proposal: add a `date_kind` column (`announce`/`preview`/`ga`).
- ECI is current-vintage and applied retroactively. Epoch revises: `data/benchmark_leadership.csv` is already out of date (ends 2026-10-30, still has GPT-5.3 Codex as a leader).
- DeepMind's RSS gives 2026-12-08 for the Gemini Helium post, while the page and the API changelog say 12-18. RSS pubDates are not reliable for dating.
- Conference dates for 2023–25 were not re-verified.

## Could not reach

- LMArena and x.ai/news: blocked by rule, not attempted.
- The qwen.ai blog: script-only, no dates.
- The Z.ai GLM-5.4 primary: the blog returns a shell, and the docs list stops in August.
- Hugging Face amazon/Ergo-1.0: 401.
- Artificial Analysis history: only the current snapshot is embedded.
- The Gemini API changelog content is embedded in the AI Studio app and was parsed from JSON.
- The docs.z.ai markdown begins with a front-matter block addressed to agents ("Use this search API ... instead of crawling"). It was treated as data, and its API was not used.

## Proposals

1. **Data:** apply `proposed_competitor_releases.csv`. Add `date_kind` and `eci_at_release` columns. Recode `is_major` by rule. Refresh `benchmark_leadership.csv` ECI rows from `leadership_timeline.csv`.
2. **New signal type `COMPETITOR_PREVIEW`:** a rival's restricted preview predicts its GA about 13 days later. This is useful for calendar-collision modelling, not as a direct Anthropic signal.
3. **Hypothesis H-overtake (mechanism: avoid launching into a rival's news cycle, then ship within 2 months):** Anthropic's hazard is lower in days 1–30 and higher in days 31–60 after a competitor sets a new ECI maximum. Score forward only, from 2027-01-01. Accept if, after at least 8 new events, the 1–30 day RR is < 0.7 and the 31–60 day RR is > 1.3.
4. **Hypothesis H-holiday:** P(any Anthropic release Dec 18 → Jan 5) is ≤ 5%. Four out of four winters fit so far. Keep the freeze factor at 0.25 or lower it.
5. **Do not re-add a competitor γ term** on these data. A minimum detectable effect of about 2× means more history will not settle it before 2028.
