# Applied rows, 2026-12-21

Owner ruling (4) of 2026-12-21 (`EXPERIMENTS.md`, "Owner rulings"): proposed data rows in `research/2027/` are applied after each source is re-checked. This log covers the four proposal files. Every cited source was re-fetched on 2026-12-21 between 18:15 and 18:30 UTC (curl through the session proxy; HTML stripped to text and searched for the quoted date and claim). Nothing was committed.

Status: **VERIFIED** = the source, re-opened today, shows the date and the claim; **FAILED** = the source contradicts it; **UNREACHABLE** = could not be opened. No row FAILED and none was UNREACHABLE (the DeepSeek change log returned HTTP 522 once and 200 on retry).

## Summary

| File | Rows | Verified | Failed | Unreachable | Applied | Where |
|---|---|---|---|---|---|---|
| `competitors/proposed_competitor_releases.csv` | 43 (13 corrections, 30 additions) | 43 | 0 | 0 | 43 | `data/competitor_releases.csv`: 13 rows corrected in place (date, lab or source_url changed; old value kept in the note), 30 rows inserted in date order |
| `anthropic_firstparty/proposed_anthropic_releases.csv` | 8 | 8 | 0 | 0 | 0 | none: each needs `data/models.json` (the site's source of truth; `data/anthropic_releases.csv` is generated from it). Left for the owner |
| `anthropic_firstparty/proposed_signals_research.csv` | 7 | 7 | 0 | 0 | 2 | `data/raw/signals_research.csv` (appended; `data/signals.csv` rebuilt by `tools/build_signals.py`, new ids s119, s120). 1 duplicate and 4 corrections of existing rows not applied |
| `compute_and_business/proposed_signals_research.csv` | 1 | 1 | 0 | 0 | 0 | `research/2027/new_signal_kinds_staging.csv` (hold/gate evidence; target undecided). Left for the owner |

`data/competitor_releases.csv` is not documented as frozen (the runbooks say "append a row"; it is a logged input that the live model does not read, competitor term off), so corrections were made in place. The signal files are append-only: no existing row of `signals_research.csv` was edited.

Content flagged as data, not instructions: none of the pages fetched today contained text addressed to an AI agent. (The competitors worker reported that docs.z.ai's markdown version begins with a front-matter block addressed to agents; the HTML page fetched today did not show it, and it was not acted on.)


## competitors/proposed_competitor_releases.csv

| # | Row | Kind | Status | Source URL | Went to |
|---|---|---|---|---|---|
| 1 | 2024-09-05 DeepSeek DeepSeek-V2.5 | addition | VERIFIED | https://api-docs.deepseek.com/updates | `data/competitor_releases.csv`, new row |
| 2 | 2024-09-24 Google DeepMind Gemini 1.5 Pro-002 / Flash-002 | addition | VERIFIED | https://ai.google.dev/gemini-api/docs/changelog | `data/competitor_releases.csv`, new row |
| 3 | 2024-11-21 Google DeepMind Gemini-Exp-1121 | addition | VERIFIED | https://ai.google.dev/gemini-api/docs/changelog | `data/competitor_releases.csv`, new row |
| 4 | 2025-01-20 Moonshot AI Kimi K1.5 | addition | VERIFIED | https://www.kimi.com/blog | `data/competitor_releases.csv`, new row |
| 5 | 2025-06-05 Google DeepMind Gemini 2.5 Pro Preview 06-05 | addition | VERIFIED | https://ai.google.dev/gemini-api/docs/changelog | `data/competitor_releases.csv`, new row |
| 6 | 2025-06-10 OpenAI o3-pro | correction | VERIFIED | https://help.openai.com/en/articles/9624314-model-release-notes | `data/competitor_releases.csv`, existing row corrected in place |
| 7 | 2025-06-17 Google DeepMind Gemini 2.5 Pro (stable/GA) | addition | VERIFIED | https://ai.google.dev/gemini-api/docs/changelog | `data/competitor_releases.csv`, new row |
| 8 | 2025-09-05 Moonshot AI Kimi-K2-Instruct-0905 | addition | VERIFIED | https://www.kimi.com/blog | `data/competitor_releases.csv`, new row |
| 9 | 2025-09-22 DeepSeek DeepSeek-V3.1-Terminus | addition | VERIFIED | https://api-docs.deepseek.com/updates | `data/competitor_releases.csv`, new row |
| 10 | 2025-09-24 Alibaba Qwen3-Max (GA) | addition | VERIFIED | https://www.alibabacloud.com/help/en/model-studio/newly-released-models | `data/competitor_releases.csv`, new row |
| 11 | 2025-09-30 Z.ai GLM-4.6 | addition | VERIFIED | https://docs.z.ai/release-notes/new-released | `data/competitor_releases.csv`, new row |
| 12 | 2025-12-22 Z.ai GLM-4.7 | addition | VERIFIED | https://docs.z.ai/release-notes/new-released | `data/competitor_releases.csv`, new row |
| 13 | 2026-02-12 Z.ai GLM-5 | addition | VERIFIED | https://docs.z.ai/release-notes/new-released | `data/competitor_releases.csv`, new row |
| 14 | 2026-03-03 OpenAI GPT-5.3 Instant | addition | VERIFIED | https://openai.com/index/gpt-5-3-instant | `data/competitor_releases.csv`, new row |
| 15 | 2026-03-10 xAI Grok 4.20 (API GA) | addition | VERIFIED | https://docs.x.ai/developers/release-notes | `data/competitor_releases.csv`, new row |
| 16 | 2026-03-17 OpenAI GPT-5.4 mini / nano | correction | VERIFIED | https://openai.com/index/introducing-gpt-5-4-mini-and-nano | `data/competitor_releases.csv`, existing row corrected in place |
| 17 | 2026-04-02 Google DeepMind Gemma 4 | addition | VERIFIED | https://deepmind.google/blog/gemma-4-byte-for-byte-the-most-capable-open-models/ | `data/competitor_releases.csv`, new row |
| 18 | 2026-04-07 Z.ai GLM-5.1 | addition | VERIFIED | https://docs.z.ai/release-notes/new-released | `data/competitor_releases.csv`, new row |
| 19 | 2026-04-16 OpenAI GPT-Rosalind (life sciences) | addition | VERIFIED | https://openai.com/index/introducing-gpt-rosalind | `data/competitor_releases.csv`, new row |
| 20 | 2026-04-20 Alibaba Qwen 3.6 Max (preview) | addition | VERIFIED; page lists the preview on 04-14 (International) and 04-20; 04-20 kept (Epoch agrees) | https://www.alibabacloud.com/help/en/model-studio/newly-released-models | `data/competitor_releases.csv`, new row |
| 21 | 2026-05-07 OpenAI GPT-5.5-Cyber (trusted access) | addition | VERIFIED | https://openai.com/index/gpt-5-5-with-trusted-access-for-cyber | `data/competitor_releases.csv`, new row |
| 22 | 2026-05-19 xAI Grok Build 0.1 | correction | VERIFIED | https://docs.x.ai/developers/release-notes | `data/competitor_releases.csv`, existing row corrected in place |
| 23 | 2026-06-16 Z.ai GLM-5.2 | addition | VERIFIED | https://docs.z.ai/release-notes/new-released | `data/competitor_releases.csv`, new row |
| 24 | 2026-06-26 OpenAI GPT-5.6 Sol (preview) | addition | VERIFIED | https://openai.com/index/previewing-gpt-5-6-sol | `data/competitor_releases.csv`, new row |
| 25 | 2026-07-09 OpenAI GPT-5.6 (Sol/Terra/Luna) | correction | VERIFIED | https://openai.com/index/gpt-5-6 | `data/competitor_releases.csv`, existing row corrected in place |
| 26 | 2026-08-02 Alibaba Qwen 3.8 Max | correction | VERIFIED | https://www.alibabacloud.com/help/en/model-studio/newly-released-models | `data/competitor_releases.csv`, existing row corrected in place |
| 27 | 2026-08-12 Alibaba Qwen3.8-2.4T-A95B (open weights) | addition | VERIFIED | https://www.alibabacloud.com/help/en/model-studio/newly-released-models | `data/competitor_releases.csv`, new row |
| 28 | 2026-08-18 Z.ai GLM-5.3 | addition | VERIFIED | https://docs.z.ai/release-notes/new-released | `data/competitor_releases.csv`, new row |
| 29 | 2026-08-26 Z.ai GLM-5.3-Flash | addition | VERIFIED | https://docs.z.ai/release-notes/new-released | `data/competitor_releases.csv`, new row |
| 30 | 2026-09-03 OpenAI GPT-6 Astra | correction | VERIFIED | https://openai.com/index/gpt-6-astra | `data/competitor_releases.csv`, existing row corrected in place |
| 31 | 2026-09-10 DeepSeek DeepSeek V4.1 Flash | correction | VERIFIED | https://api-docs.deepseek.com/updates | `data/competitor_releases.csv`, existing row corrected in place |
| 32 | 2026-09-29 OpenAI GPT-6.1 Sol | correction | VERIFIED | https://openai.com/index/introducing-gpt-6-1-sol | `data/competitor_releases.csv`, existing row corrected in place |
| 33 | 2026-10-07 OpenAI GPT-6 Instant | correction | VERIFIED | https://openai.com/index/gpt-6-for-everyone | `data/competitor_releases.csv`, existing row corrected in place |
| 34 | 2026-10-13 Google DeepMind Gemini 4 Argon (general availability) | addition | VERIFIED | https://deepmind.google/blog/introducing-gemini-4-argon/ | `data/competitor_releases.csv`, new row |
| 35 | 2026-10-26 OpenAI GPT-6.1 Terra | correction | VERIFIED | https://openai.com/index/introducing-gpt-6-1-terra | `data/competitor_releases.csv`, existing row corrected in place |
| 36 | 2026-11-11 Alibaba Qwen4-Max (preview) | addition | VERIFIED | https://www.alibabacloud.com/help/en/model-studio/newly-released-models | `data/competitor_releases.csv`, new row |
| 37 | 2026-11-23 Z.ai GLM-5.4 | correction | VERIFIED; Epoch dates it 2026-11-23; Z.ai's own release-notes list stops at GLM-5.3-Flash, so the date is APPROXIMATE, grade C | https://epoch.ai/data/eci_benchmarks.csv | `data/competitor_releases.csv`, existing row corrected in place |
| 38 | 2026-12-01 Amazon Amazon Ergo | addition | VERIFIED | https://www.aboutamazon.com/news/aws/amazon-ergo | `data/competitor_releases.csv`, new row |
| 39 | 2026-12-15 Google DeepMind Gemini Decision 2 | addition | VERIFIED; post datePublished 2026-12-15T21:00Z | https://deepmind.google/blog/gemini-decision-2-a-frontier-decision-model/ | `data/competitor_releases.csv`, new row |
| 40 | 2026-12-16 Google DeepMind Gemini Titanium (cyber, restricted) | addition | VERIFIED | https://deepmind.google/blog/advancing-frontier-cyber-defense-with-gemini-titanium/ | `data/competitor_releases.csv`, new row |
| 41 | 2026-12-17 Mistral AI Mistral 5 Nano / Mistral 5 Flash (preview) | correction | VERIFIED | https://mistral.ai/news/mistral-5/ | `data/competitor_releases.csv`, existing row corrected in place |
| 42 | 2026-12-18 Google DeepMind Gemini Helium | correction | VERIFIED | https://deepmind.google/blog/introducing-gemini-helium/ | `data/competitor_releases.csv`, existing row corrected in place |
| 43 | 2026-12-18 Meta Muse Glimmer 1.5 | addition | VERIFIED; index lists it under December 18, 2026 (post datePublished 2026-12-18) | https://research.meta.ai/blog | `data/competitor_releases.csv`, new row |

## anthropic_firstparty/proposed_anthropic_releases.csv

| # | Row | Proposed change | Status | Source URL | Went to |
|---|---|---|---|---|---|
| 1 | instant12 | add Claude Instant 1.2 (2023-08-09, legacy, optional) | VERIFIED: page 'Published Aug 9, 2023' | https://www.anthropic.com/news/releasing-claude-instant-1-2 | not applied: needs `data/models.json` (left for the owner) |
| 2 | fable5 | note: suspended 06-12, lifted 06-30, GA restored 07-01 | VERIFIED: news/fable-mythos-access 'Published Jun 12, 2026'; news/redeploying-fable-5 'As of today, June 30 ... available starting tomorrow, Wednesday, July 1' | https://www.anthropic.com/news/claude-fable-5-mythos-5 | not applied: needs `data/models.json` (left for the owner) |
| 3 | mythos5 | note: suspended 06-12, restored for US orgs after approval 06-26 | VERIFIED: redeploying-fable-5 'following the US government's approval on June 26' | https://www.anthropic.com/news/claude-fable-5-mythos-5 | not applied: needs `data/models.json` (left for the owner) |
| 4 | fable51 | note only, keep 2026-09-01 | VERIFIED: launch page label 'Sep 15, 2026'; release notes 'September 1, 2026 We've launched Claude Fable 5.1'; /claude/fable lists Sep 1. Wayback capture not re-checked | https://www.anthropic.com/claude-fable-and-mythos-5-1 | not applied: needs `data/models.json` (left for the owner) |
| 5 | mythos51 | note only, keep 2026-09-01 | VERIFIED (same pages as fable51) | https://www.anthropic.com/claude-fable-and-mythos-5-1 | not applied: needs `data/models.json` (left for the owner) |
| 6 | mythosprev | note: status conflict | VERIFIED: deprecations page 'claude-mythos-preview Deprecated June 9, 2026 / To be announced'; Python SDK 2.19.0 and TypeScript SDK 1.19.0 changelogs (2026-12-09) 'remove retired Claude Mythos Preview model' | https://www.anthropic.com/glasswing | not applied: needs `data/models.json` (left for the owner) |
| 7 | haiku55 | note: $0.10 input applies to prompts up to 100K tokens | VERIFIED: pricing page 'Prompts <= 100K tokens $0.10 / MTok ... > 100K tokens $0.50 / MTok' | https://www.anthropic.com/claude-haiku-5-5 | not applied: needs `data/models.json` (left for the owner) |
| 8 | sonnet35 | note only, keep 2024-06-20 | VERIFIED: page datePublished 2024-06-21; release notes 'June 20, 2024 Claude Sonnet 3.5 ... is now available'. Wayback capture not re-checked | https://www.anthropic.com/news/claude-3-5-sonnet | not applied: needs `data/models.json` (left for the owner) |

## anthropic_firstparty/proposed_signals_research.csv

| # | Row | Kind | Status | Source URL | Went to |
|---|---|---|---|---|---|
| 1 | Claude Sonnet 4.5, first seen 2025-08-05 | addition | VERIFIED: 'We plan to release substantially larger improvements to our models in the coming weeks.' Published Aug 5, 2025 | https://www.anthropic.com/news/claude-opus-4-1 | `data/raw/signals_research.csv` (appended) -> `data/signals.csv` s119 (sonnet45) |
| 2 | Claude Sonnet 5, first seen 2026-05-28 | addition | VERIFIED: 'models that provide many of the same capabilities as Opus at a lower cost'. Published May 28, 2026 | https://www.anthropic.com/news/claude-opus-4-8 | `data/raw/signals_research.csv` (appended) -> `data/signals.csv` s120 (sonnet5) |
| 3 | Claude Fable 5.1 + Mythos 5.1, first seen 2026-06-09 | addition (weak) | VERIFIED: 'With more capable models arriving in the coming months'. Published Jun 9, 2026 | https://www.anthropic.com/news/claude-fable-5-mythos-5 | not applied: the same statement is already live as s050, mapped to Claude Opus 5 (one event, one row). Remapping it to Fable 5.1 is an owner decision |
| 4 | Claude Fable 5 + Mythos 5, first seen 2026-05-22 | correction of s038 | VERIFIED: page at /news/glasswing-initial-update, 'Published May 22, 2026', quote present | https://www.anthropic.com/news/glasswing-initial-update | not applied: existing signal rows are not edited. Listed for the owner; also staged as a gate-cleared precedent |
| 5 | Claude Fable 5 + Mythos 5, first seen 2026-05-28 | correction of s040 | VERIFIED: Opus 4.8 post 'Mythos-class models to all our customers in the coming weeks' | https://www.anthropic.com/news/claude-opus-4-8 | not applied (append-only). Listed for the owner; staged as a gate-cleared precedent |
| 6 | Claude Sonnet 5.5, first seen 2026-09-22 | correction of s068 | VERIFIED: Opus 5.5 page 'Claude Sonnet 5.5 and Claude Haiku 5.5 will follow in the coming weeks', Published Sep 22, 2026 | https://www.anthropic.com/claude-opus-5-5 | not applied (append-only). Listed for the owner; staged as a preannounce case |
| 7 | Claude Haiku 5.5, first seen 2026-09-22 | correction of s073 | VERIFIED (same quote) | https://www.anthropic.com/claude-opus-5-5 | not applied (append-only). Listed for the owner; staged as a preannounce case |

## compute_and_business/proposed_signals_research.csv

| # | Row | Kind | Status | Source URL | Went to |
|---|---|---|---|---|---|
| 1 | UNRELEASED Opus 5.6, first seen 2026-12-10 | addition | VERIFIED: PDF 'December 2026 AI R&D Risk Update': 'Models 5, 6, and 7 are subsequent internal models that have not been publicly released as of this update'; linked from news/risk-report-updates (Published Dec 10, 2026) | https://www.anthropic.com/dec-2026-aird-risk-update | not applied to the live signal file: names no tier or timing; it is evidence of a hold (trained models held back), and the proposer left the Opus mapping to the owner. Staged in `new_signal_kinds_staging.csv` |

## Effect on the forecast and the backtest

Computed in memory with the live v3f configuration (`live.py` FULL: four chains, same-day sightings; backtest with `tools/experiment.py`'s `live_config`, one chain, strict before-the-origin rule, no EWMA in the backtest, as in the experiment tool). No snapshot, log row or output file was written. Only the two new signal rows can move anything: the competitor file is not read by the live model (competitor term off).

Live forecast at origin 2026-12-20, P(next release by date):

| Family | By 2026-12-31, before | after | By 2027-01-31, before | after |
|---|---|---|---|---|
| Opus | 0.2345 | 0.2296 | 0.7619 | 0.7615 |
| Sonnet | 0.1198 | 0.1201 | 0.6128 | 0.6142 |
| Haiku | 0.0105 | 0.0105 | 0.0804 | 0.0804 |
| Fable | 0.0529 | 0.0529 | 0.4026 | 0.4026 |
| Mythos | 0.0378 | 0.0378 | 0.3946 | 0.3946 |

The "before" numbers equal the v3f figures in `README.md`. The existence term's case count moves from 21 hits of 23 to 22 of 24 (q 0.674 -> 0.680, Opus and Sonnet); the two longer first-party leads (55 and 33 days) shift a little Opus mass from December into January.

Backtest of the live configuration (Brier), before -> after:

| Period | Group | 7 d | 30 d | 90 d |
|---|---|---|---|---|
| tuning | Opus/Sonnet/Haiku | 0.0336 -> 0.0336 | 0.1250 -> 0.1250 | 0.2673 -> 0.2673 |
| holdout | Opus/Sonnet/Haiku | 0.0530 -> 0.0529 | 0.1780 -> 0.1742 | 0.1812 -> 0.1781 |
| holdout | Fable/Mythos | 0.0560 -> 0.0553 | 0.1852 -> 0.1842 | 0.2187 -> 0.2183 |
| holdout | all five | 0.0536 -> 0.0534 | 0.1793 -> 0.1760 | 0.1862 -> 0.1835 |
| forward snapshots | primary questions | | 0.01561 -> 0.01563 | |

Read with care: the two rows were collected after the fact, and the holdout gain is mostly the Sonnet 5 row (first seen 2026-05-28) informing the June 2026 Sonnet origins, i.e. hindsight in the signal data (README, "Known weaknesses"). It is a data change, not a model change, and is not evidence for any experiment.

## Left for the owner

1. **Eight release-table rows** (`proposed_anthropic_releases.csv`): all verified, none applied, because each needs `data/models.json` and `claude-models.html` rebuilt. One is an optional addition (Claude Instant 1.2, 2023-08-09, legacy; it would add a point to the legacy cadence history); seven are note updates with no date change (Fable 5 / Mythos 5 suspension and restoration, Fable 5.1 / Mythos 5.1 page label Sep 15 vs launch Sep 1, Mythos Preview deprecated-vs-retired conflict, Haiku 5.5 tiered input price, Sonnet 3.5 label Jun 21 vs launch Jun 20).
2. **Four signal-row URL corrections** (s038, s040, s068, s073): the relay or wrong-path URLs should point at the primaries (/news/glasswing-initial-update, /news/claude-opus-4-8, /claude-opus-5-5 twice). Signal rows are append-only, so they were not edited. Changing only `source_url` does not change any number the model computes.
3. **The Fable 5 "coming months" statement**: already live as s050, mapped to Claude Opus 5; the proposal maps it to Fable 5.1 + Mythos 5.1. Not added twice.
4. **The 12-10 AI R&D Risk Update row**: verified; whether it belongs against `UNRELEASED Opus 5.6` (or Fable/Mythos next, or a new hold kind) is a curation decision. Staged.

## New signal kinds staged

`new_signal_kinds_staging.csv`, 14 verified rows, none in a live signal file: 1 FIRST_PARTY_HOLD candidate (12-10 risk update), 1 historical hold (Fable/Mythos 5 suspension, 06-12), 1 gate-cleared (06-30 redeploy), 2 gate-cleared precedents ("safeguards nearly ready", 05-22 and 05-28; already live as FIRST_PARTY_DOC), 1 preannounce case (Opus 5.5 "will follow in the coming weeks"; already live), and 8 COMPETITOR_PREVIEW events (preview -> GA lags of 5-19 days where GA is known). Capacity-online and earnings-calendar rows were not among the four proposal files.
