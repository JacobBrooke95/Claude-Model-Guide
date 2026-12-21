# Learning log

What the forecaster has got wrong, what the evidence was, and what follows. Every daily run reads this first (`DAILY_RUNBOOK.md` §2). Add an entry only when it will change what a future run does. Entries are dated and never rewritten; if a lesson turns out wrong, add a new entry that says so.

A lesson is not a model change. A lesson that implies one becomes a backlog entry in `EXPERIMENTS.md` and goes through the protocol there.

## Standing rules (distilled from the entries below)

1. **The model runs low and slow.** It under-predicted through the 2025–26 holdout and on the one release graded forward. When model and market disagree and the market is higher, the record so far favours the market. Say this next to any number that is below the market's.
2. **A late signal is not a dead signal.** Sightings that go unfulfilled for weeks have, so far, been followed by the release anyway. Do not read ageing sightings as evidence against a release.
3. **Artifacts are good on existence, poor on timing, and unreliable on the name.** Version strings in catalogs, commit trailers and page headings can be working names.
4. **Dated calls miss late.** Never move toward a called date.
5. **Count release cycles, not rows.** Two blocks is two observations however many snapshots they contain.
6. **Open the primary source and record when.** A disputed sighting with no fetch time cannot be settled later.
7. **A release-day run takes the next day as its origin.** `daily.py` does this; do not override it.
8. **An unmapped target is invisible to the model.** A new `UNRELEASED …` row must be added to `LIVE` in `tools/build_signals.py`.

## 2026-12-21 — Post-mortem: Claude Opus 5.6 and Claude Sonnet 5.6 (shipped 2026-12-21, together)

**What the forecast said.** 41 frozen snapshots per model since 2026-10-30 (12 shown; all in `output/grades.json`). "judgement" is overlay `opus-pause-2026-12`; "market" is the nearest Polymarket rung on that day (the Dec 21 rung from late November on).

| Origin | Opus P(by 12-21) | judgement | median (err) | in 80% | market | Sonnet P(by 12-21) | median (err) | in 80% | market |
|---|---|---|---|---|---|---|---|---|---|
| 2026-10-30 | 61% | — | 2026-12-09 (-12) | yes | 88% (12-31) | 31% | 2027-01-19 (+29) | yes | 40% (12-31) |
| 2026-11-08 | 57% | — | 2026-12-14 (-7) | yes | 88% (12-31) | 27% | 2027-01-22 (+32) | yes | 34% (12-31) |
| 2026-11-16 | 58% | — | 2026-12-14 (-7) | yes | 79% (12-31) | 26% | 2027-01-21 (+31) | yes | 39% (12-31) |
| 2026-11-23 | 51% | — | 2026-12-20 (-1) | yes | 84% (12-31) | 23% | 2027-01-25 (+35) | yes | 30% (12-31) |
| 2026-11-30 | 51% | — | 2026-12-20 (-1) | yes | 88% (12-31) | 19% | 2027-01-26 (+36) | yes | 64% (12-21) |
| 2026-12-01 | 46% | — | 2026-12-26 (+5) | yes | 72% (12-31) | 18% | 2027-01-26 (+36) | yes | 56% (12-21) |
| 2026-12-07 | 43% | 31% | 2026-12-28 (+7) | yes | 69% (12-31) | 34% | 2027-01-12 (+22) | yes | 50% (12-21) |
| 2026-12-11 | 37% | 26% | 2026-12-31 (+10) | yes | 24% (12-21) | 19% | 2027-01-24 (+34) | yes | 39% (12-21) |
| 2026-12-12 | 25% | 17% | 2027-01-10 (+20) | yes | 28% (12-21) | 17% | 2027-01-26 (+36) | yes | 26% (12-21) |
| 2026-12-14 | 23% | 16% | 2027-01-11 (+21) | yes | 35% (12-21) | 17% | 2027-01-25 (+35) | yes | 22% (12-21) |
| 2026-12-17 | 10% | 7% | 2027-01-15 (+25) | no | 12% (12-21) | 6% | 2027-02-01 (+42) | no | 14% (12-21) |
| 2026-12-20 | 4% | 2% | 2027-01-14 (+24) | no | 27% (12-21) | 2% | 2027-02-02 (+43) | no | 30% (12-21) |

**Score.** Opus block (after 2026-09-22): model 0.087, market 0.060. Sonnet block (after 2026-09-28): model 0.350, market 0.200. Running: model 0.066 over 5 blocks; vs market 0.197 / 0.089 on 3 blocks, market better on all 3; vs base rate 0.066 / 0.101 (5 blocks). Overlay: 1 block, 0.212 vs model 0.142 on the same rows (market 0.074 on its 2 priced questions). Five blocks: every comparison is an anecdote.

**Other calls.** Name: hit for both (mean P 91% Opus 5.6, 81% Sonnet 5.6; name calls now 2 of 4). Price: "same" was the top call (64% Opus, 67% Sonnet) and both held their price: hit. Co-launch: missed; the model gave a shared launch 25% for each family. SWE-bench Pro: projected 95.3 [88.7, 98.2] Opus and 91.6 [79.0, 97.0] Sonnet; unresolvable, the card prints none ("We have retired SWE-bench and DeepSWE due to benchmark contamination and memorization issues").

**Which signals led, and by how long.** Grade A: the 12-04 Claude Code fallback branch for a Sonnet newer than 5.5, 17 days (inference: it named no version); the 12-18 "Expanding our safeguards on AI research" post, 3 days (confirmed by the release post). Grade C: the 11-09 TokenGremlin post naming both Opus 5.6 and Sonnet 5.6, 42 days; the 11-23 Opus A/B wave, 28 days; 'Sonnet Next' routing 11-27, 24 days (inference); the 10-11 'Claude Next' routing under Opus 5.5, 71 days (inference). No public model id pre-staged anywhere before the SDK commits of 12-20 (one day).

**Which were noise or wrong.** The dated call "in the next few days" (12-05) missed late by 16 days (standing rule 4 held). The two AB_REMOVED claims (withdrawn by the 12-04 rule) were noise. The Cursor `claude-nougat-eap` row (withdrawn 12-11) is unresolved; nothing ties it to this release.

**Lessons.**
1. The model fell away from the release in the last ten days while the market did not: P(by 12-21) went 37% (12-11) to 4% (12-20) and the 80% window lost the date from 12-17; Polymarket's Dec 21 rung stayed 12–35% and its Dec 31 rung near 60–70%. Standing rules 1 and 2 held again. No new experiment: E4 (heavier lead-time tail) was tried and did nothing; the 12-12 drop coincides with the withdrawal of the Cursor row, cause not isolated.
2. Sonnet shipped with Opus, and the model had no way to link them: Sonnet sat 22–43 days late all cycle while every Sonnet signal came with an Opus one (the same accounts reporting both tests, one tipster post naming both). Backlog: `EXPERIMENTS.md` E25 (Opus–Sonnet coupling), `needs data`.
3. The pause was real but short. The release post says Anthropic "held back the general release of Opus 5.6" and the card that it "delayed the model's release until the safeguards met this bar"; the overlay's ×0.66 through Dec 31 still scored worse than the model on its one block. One block: no rule follows. A first-party post that a safeguard will start "with our next Opus model" came 3 days before release: one forward case for the gate-cleared kind (E21 rejected today on the backtest; the owner decides whether to log it as data).

**What the model could not have known.** How long the safeguards delay would last (never stated), and that Sonnet would ship the same day. What it should have known: that the Opus and Sonnet tests ran together from 11-09, and that the market kept the release inside December throughout.

## 2026-12-02 (afternoon) — Two "healthy" catalog sources were blind for three weeks; most unreadable sources were access problems, not network ones

- **What happened.** An audit of every source (`SOURCES.md`) found that `bedrock` and `azure_foundry` had logged "nothing" every day since 11-10 while reading **zero** model names: one page is script-rendered, the other is the wrong page. A "nothing" row from a blind source is not a null. Other recurring failures had causes no one had written down: investors.anthropic.com does not exist on public DNS; DeepSeek's "404" was one URL among several that work; the subprocessor list loads fine in plain headless Chromium; LiteLLM's history is readable with anonymous git even though `gh api` is not.
- **What remains blocked is access, not network**: X and Reddit (bot policy, paid or OAuth APIs), The Information (paywall), x.ai/news (Cloudflare block), LiveBench (session permission rule), and the desk checks (Jacob's machine). Each is listed with who can fix it.
- **Rules.** (1) Read the `Source health:` block at the end of `sweep.py run` first and put it at the top of the report: it flags 3+ days of errors and any name-list source that reads no names. (2) Before logging a source as unreadable again, check `SOURCES.md`; if the reason there is out of date, fix the entry. (3) A new name-list source must show a non-empty baseline on its first run, or it is not added.
- **Watch for false names in markup.** On its first run `copilot_models` "found" `claude-fable-5-6`: a GitHub Docs footnote anchor (`fnref-claude-fable-5-6`, the sixth reference to the Fable 5 footnote), not a model. `tokens()` now strips those anchors. Open the page before treating any new id as a sighting.

## 2026-12-02 — A simulated release must go through `data/models.json`, or the EWMA half of the pool still thinks the family is overdue

- **What happened.** A throwaway simulation of "Opus 5.6 ships 2026-12-01" added the row to `data/anthropic_releases.csv` only. The next-Opus forecast came out at 27% by Dec 31, though cadence alone said 4%. It looked like a model flaw (EXPERIMENTS E13).
- **Cause.** The 30% EWMA pool is computed by `scripts/predict-releases.js`, which reads the release block of `claude-models.html`, not the CSV. Both are generated from `data/models.json`. With the CSV edited alone, the EWMA still saw Opus 5.5 as the latest Opus, 12 days overdue, and put 80% of its mass in the next 30 days. Registered properly, the same simulation gives 5% by Dec 31, 33% by Jan 31, median Feb 14. The wave component, first suspected, has weight 0 in the live config. In the repo the two sources cannot drift apart: `build-site-data.py --check` fails.
- **Rule.** For any what-if run, change `data/models.json` and run `scripts/build-site-data.py` in the throwaway copy. Before reading a stage of the forecast as the cause, print every stage (cadence, + signals, + EWMA, the EWMA alone and its `overdue` flag).

## 2026-12-01 (afternoon) — The model has no counter-evidence class; first-party delay statements are handled by overlay until an experiment replaces it

The 12-01 run could not count Amodei's "paused the general release of new frontier models (pushing back some model launches)": every class in the signal layer counts toward a release, so the model stayed at Opus 54% by Dec 31 while the markets fell 15 points. Jacob chose a labelled judgement overlay over a model change or no action: `data/overlays.json` `opus-pause-2026-12`, Opus hazard × 0.66 through 12-31, back to 1 by 2027-01-30 (Opus by Dec 31: model 54%, judgement 40%).

- **A first-party statement against near-term timing goes to Jacob as an overlay proposal, not into the model.** Write the case (quote, URL, fetch time, what the numbers would be) under "Open questions for Jacob". Do not create or edit an overlay yourself.
- **Report both numbers while an overlay is active**, labelled, and check its lift conditions every day (`tools/overlay.py --check`).
- **The overlay is a stopgap.** `EXPERIMENTS.md` E12 (a first-party hold signal class) would replace it with a model feature; it is not `ready`, and the reference class is tiny.

## 2026-12-01 — The CEO's own site is a first-party channel the sweep does not watch

On 11-30 the run wrote "cause not found" for a 14-point drop on the mid-December Opus rungs. That day Dario Amodei had posted "We Must Pace the Frontier, Part 2" on darioamodei.com (on HN by 13:35 UTC). It says Anthropic "recently paused the general release of new frontier models (pushing back some model launches)" and delayed next-model pretraining to January. On 12-01 the year-end Opus rungs fell another 15 points. Neither `sweep.py` nor the hand list covers that site, and The Information's headline relayed the essay only after the 11-30 run.

- **Check https://www.darioamodei.com/ by hand each day** (the `/post/` and `/essay/` links) and log it as `exec_statement`.
- **A first-party statement against near-term timing has no place in the family signal layer.** Every class there counts toward a release. Do not log such a statement as an `UNRELEASED` row. Put it in the sweep log and the note, and leave the question of a counter class to Jacob.

## 2026-11-25 (afternoon) — A tipster post is the top of a thread; open the thread and the accounts it names

The morning run logged leo's post and wrote "replies not opened; other accounts not readable". Five hours later Jacob asked about "new rumors" (TestingCatalog's 16:31 UTC article). Everything the article cites except its own text already existed when the morning run ran: four posts 15 to 22 hours old (chetaslua's screenshot and counts, Legit, Marcel, Berman's denial), a TokenGremlin post of 11-09 claiming the same test, and an Axios scoop of 11-24. What follows:

- **`https://x.com/<user>/status/<id>` loads logged-out with the same plain `curl -A "Mozilla/5.0"`**, and shows the post, the author's replies and a few others, with `pbs.twimg.com/media/...` image URLs that can be downloaded and looked at. When a relay names an account or a status id, open it; when a post says "proof in replies", open the reply and the image.
- **Second-tier accounts to fetch when a routing wave is on**: chetaslua, legit_api, marcthecreatorr, TokenGremlin, and TestingCatalog's own account (it posts before the article).
- **Search Hacker News too**: `hn.algolia.com/api/v1/search_by_date?query="Opus 5.6"` found the 11-09 pointer in one call. Reddit's search JSON returns 403.
- **Look at the screenshot before grading it.** The Claude Code screenshot offered as proof shows the label "Opus 5.5 Extra" and a model that says its training ends around June 2026, which is also Opus 5.5's documented cutoff. A knowledge probe separates versions only if the released model fails it, and that part was a count nobody else can check.
- **More testers on the same test do not move the model, and should not get rows.** The signal layer keeps one sighting per class per family; a second grade C row in an occupied class changes only which date the clock runs from. Regrading the 11-23 row to B was tried in a scratch copy: no change. The lever that would move Opus is a different class: a client string, a catalog row or a first-party page.
- **Evidence found after the day's run**: add the rows, log the checks, append an addendum to the day's note, and get tomorrow's numbers with `python3 daily.py --dry-run <tomorrow>`; to split signals from elapsed time, run a second scratch copy with `--no-markets` and the first run's market file. The frozen snapshot is not touched.

## 2026-11-25 — The post that moved the market was readable; the run before did not look

On 11-24 Kalshi's Opus contract went 79c to 89c and the daily run wrote "nothing public explains it", with `x_tipsters` logged as "X not readable from this session". The cause was a post by @synthwavedd at 00:09 UTC that day ("Claude Opus 5.6 is likely now being tested for a subset of Claude users"), about twelve hours before that run. On 11-25 a web search surfaced three relays, and a plain `curl -A "Mozilla/5.0" https://x.com/<account>` returned the logged-out profile page with the account's five or so newest posts as text and their status ids in the HTML (the id gives the post time: `(id >> 22) + 1288834974657` ms). What follows:

- **Fetch the x.com profile page of each named tipster every day** (synthwavedd, lyraxana, btibor91, kimmonismus) before logging `x_tipsters` as skipped. xcancel and nitter are shut down; the X trend pages return 402; one syndication endpoint was refused by the session's permission layer and should not be retried.
- **When a venue moves 10 points on doubled volume, search the model name alone, in quotes, in extended mode.** The 11-24 searches bundled several terms and returned only launch coverage.
- **Polymarket comments hang on the series, not the event.** `gamma-api.polymarket.com/comments?parent_entity_type=Series&parent_entity_id=<id>` (the id is in the event's `series` list; the Opus series is 12057, Sonnet 12056). The event-level call returns nothing. Kalshi's API now names its fields `last_price_dollars`, `yes_bid_dollars`, `volume_fp`, `volume_24h_fp`.
- **A control slug is needed for cloud doc probes too**: the Bedrock `model-card-anthropic-claude-<x>.html` path answers 302 for any slug.
- This is one more case of the market reading a tipster before this forecaster did; it is not evidence that the tipster is right. The row is grade C and no date was called.

## 2026-11-17 — Voice signal record corrected after review; a vague dated statement is not a release clock

A review of `data/voice_signals.csv` found four rows that said more than their sources. All were checked against the pages on 2026-11-17 and corrected in place, each with a `corrected 2026-11-17:` trail in its note. This entry supersedes the 2026-11-10 entry's phrase "a voice-recording opt-in that reversed a no-training line".

- **V1** cited a TechCrunch article (2025-05-27) that does not carry the Krieger quote. The quote is in TechCrunch's 2025-03-18 brief on the FT interview: "We will do voice internally […] it is a useful modality to have. We have prototypes." The FT original is still unopened (403), so the row stays RELAYED, grade B.
- **V3** said the Oct 4 recording opt-in reversed the no-training line. The help article says recordings are used "to evaluate and improve voice mode and dictation" and are kept 30 days; the privacy center (last updated 2026-03-16) still says "We do not use your voice for training our models." Only the in-app prompt, seen through relays, speaks of improving "Anthropic AI models".
- **V6** put Engadget's paraphrase in quotation marks and left out the statement now logged as **V9**: "We're continuing to invest in voice and we'll have more to share later this year" (Anthropic to Engadget, 2026-07-23).
- **V8** dropped the scope: the trust-center note, as Simon Willison quotes it, names ElevenLabs for text to speech "in Claude for Work mobile apps".
- **V4** lost a detail that is not in the article; **V10** (Claude Meetings, 2026-11-12, a transcription feature with no named speech model) was added as context. The reference class gained `packaging` columns (analysis, not verified today).

What a future run should do differently:

- **Check that the quote is at the URL in the row**, not merely that the URL is about the same event. V1's source confirmed the interview and not the words.
- **Write what the page says a thing is for, not what it implies.** "Reverses" was an inference from two pages that are both still live.
- **A dated statement starts the release clock only if it is about the thing a rung asks for.** `dated_weeks` and `dated_months` were calibrated on statements naming a model (five "coming weeks", 6–18 days; one "later this year" statement of 2024-06-20 covering two models: Claude 3.5 Haiku announced after 124 days, Claude 3.5 Opus never). V9 names no model. A voice product already exists, so new voices, languages, a redesigned Voice screen or a newer text model in voice mode would all be "more to share", and none resolves a rung. V9 is therefore logged as `dated_months`, grade B (a quote in a news article, as V6), `specific` no; `voice.py` runs the clock on grade A rows only, so the number does not move. At grade A it would: rung A by 2026-12-31 from 8% to 28%, by end-2027 from 55% to 78%. Do not regrade it without Jacob (`EXPERIMENTS.md` V7).
- **Later the same day Jacob decided on half weight** for V9 (`EXPERIMENTS.md` V7, voice-v1.1): the published curve is half the forecast without its clock, half with it, until 2026-12-31. The sentence above about the number not moving describes the first logging only. When the statement lapses, record it here as a data point on "later this year": then 1 delivered, 2 not, of 3.
- **When a signal file is corrected after the day's run, today's snapshot stays as issued.** `voice.py` restores a frozen origin; the corrected rows enter the next origin. Say so in the day's note.
- **The sweep's voice terms missed a transcription feature.** Claude Meetings (Nov 12) listens to calls and went unseen for five days. Since 2026-11-17 the sweep keeps the full text of the voice help pages and the Meetings page and diffs them, and watches the modality sentence, SDKs, Bedrock cards and job ids (runbook §12, Voice watch).
- **Could not be opened on 2026-11-17:** the FT interview (403), Wayback (connection reset; so what changed in the three voice help articles on 2026-11-09 is unknown), Anthropic's subprocessor list (script-rendered), App Store and Google Play version notes (generic text only).

## 2026-11-14 — A new ladder can arrive with untraded rungs

Polymarket opened "Next Fable Model (5.3+) released by …" on or just before 2026-11-14 with $22 of volume on the December rung and none on January or February (raw prices 59.5% and 57.5%, out of order). The ladder regex read it without an edit, but the monotone clean-up weighted rungs by volume and divided by zero, so the frozen 11-14 snapshot and two `forecast_log.csv` rows carry NaN as the market value for Fable by Jan 31 and Feb 28 (the model's own numbers and the December rung are sound). `engine/market.py` now floors the weights. For future runs: (1) do not repair the 11-14 snapshot or those log rows, they are frozen; pandas reads `nan` as missing and the scorecard skips it; (2) when `daily.py` prints a new ladder, look at its volumes before quoting it. A price on a rung with no trades is an opening quote, not a market view, and a rung under about $1,000 should be called thin wherever it is quoted.

## 2026-11-12 — A quiet day can move a family 4 points through the refit alone

With no new signal, release or model change, Opus fell 4 points at both checkpoints between the 11-10 and 11-12 origins. The cadence posterior is refitted at every origin and it moved: Opus median gap 90 → 97 days, shared sigma 0.37 → 0.44, Haiku median gap 266 → 227 days. Refitting at 11-10 in the 11-12 session reproduced the frozen 11-10 values exactly, so the fit is deterministic per origin and the change comes from the origin date, not the machine. Consequences: (1) when a family moves 3–5 points on a day with no new input, compare `cadence_params` in the two snapshots before looking for another cause, and say "cadence refit" in the note; (2) do not read a move of that size as information. Whether more chains would steady it is a question for an experiment, not a fix to make in passing.

Also: the scheduled runs of 11-11 and 11-12 could not push, so 11-11 has no snapshot or sweep rows. A missing day is a gap in E8's null record, not something to back-fill.

## 2026-11-10 — A voice-model forecast was added; what it rests on

Jacob asked for an estimate of when Anthropic ships a speech model of its own. The family engine cannot give one (no gaps to fit), so `voice.py` is a separate small model; `DAILY_RUNBOOK.md` §12 says how to run it. What a future run should know:

- **Nothing shipped so far counts.** Voice mode (2025-05-27), dictation, the July 2026 upgrade and Claude Code dictation were never announced as running on an Anthropic speech model; a spokesperson called voice mode turn-based in July 2026. The question is about the next thing, and it needs Anthropic to say the model is its own.
- **The evidence on 2026-11-10** was a research-team job posting (listed January to July 2026, gone by November), a voice-recording opt-in that reversed a no-training line (Oct 4), and a hidden "Voice / Preview" item in the web app (Oct 10, screenshot only). No first-party page, API doc, catalog row, partner test or market mentioned an audio model.
- **Every signal weight is an assumption** (`EXPERIMENTS.md` V1–V6). The honest output is the range, about one third to two thirds by the end of 2027, not the point value.
- **The standing rules apply here too**: a late signal is not a dead signal; dated tipster calls miss late; open the primary. And the family lesson about the market applies in advance: if a market on this opens, it gets most of the weight until this model has a record.
- **Could not be opened on 2026-11-10:** openai.com launch pages (403), the FT's Krieger interview (paywall), Wayback captures of the job posting (connection reset; only the availability index answered), the Metaculus API (login), Anthropic's subprocessor list (script-rendered). Rows that depend on them are marked RELAYED or APPROXIMATE.

## 2026-11-10 — Post-mortem: Claude Fable 5.2 and Mythos 5.2 (shipped 2026-11-09)

**What the forecast said.** Four snapshots were frozen before the release (Oct 30, Nov 1, Nov 2, Nov 8; versions v3c, v3d, v3e, v3e).

| Snapshot | Fable P(by Nov 9): model / market | Fable P(by Nov 30): model / market | Fable median | Nov 9 inside 80% window |
|---|---|---|---|---|
| Oct 30 | 16% / 50% | 38% / 88.5% | Dec 15 (+36 d) | yes |
| Nov 1 | 26% / 41% | 49% / 82.5% | Dec 1 (+22 d) | yes |
| Nov 2 | 20% / 41% (Nov 1 prices) | 45% / 82.5% | Dec 7 (+28 d) | yes |
| Nov 8 | 6% / 11.5% | 45% / 89% | Dec 4 (+25 d) | no (window opened Nov 10) |

The day before launch the model gave 6% for the next day; Polymarket gave 11.5%. The model never gave Fable more than 49% by Nov 30; the market was at 82–89% throughout. The market's "by Nov 9" price is the isotonic-cleaned ladder value stored in each snapshot. Mythos was the same story (8% by Nov 9 on Nov 8, median Nov 24).

**Score.** On the ten dated questions where both had a number: model Brier 0.185, market 0.010 (row counts, as the weekly note reported them). Clustered by release cycle (`SCORECARD.md`): 0.077 against 0.005 over two blocks; on the Fable/Mythos block alone 0.155 against 0.008. The Opus block is a wash. The model does beat the base rate (0.026 against 0.037 over four blocks), which is a much lower bar.

**Other calls.** Name: missed. "Claude Fable 5.5" had 85% and "5.2" 13% in every snapshot; 5.2 shipped. Co-launch with Mythos: 83%, happened. Price: 50% unchanged, 25% cut; it was cut ($10/$50 → $8/$40). SWE-bench Pro: projected 88.4 (80% range 79.3–93.9), reported 93.0, inside the range near the top.

**Which signals led, and by how long** (grade A/B rows mapped to the release): Azure catalog row `claude-fable-5-5` 27 days; `claude-onigiri-eap` 25; TestingCatalog "next week" 23; commit trailer 21; The Information (unnamed model) 20; first-party Mythos page heading 8; `claude-donut-eap` 2. Every EAP string left the Devin CLI on Nov 8, the day before launch.

**Which were noise or wrong.** Three dated calls, all late: "end of September or early October" (5–6 weeks), "next week" on Oct 17 (3 weeks), "Nov 3 or 4" (5–6 days). The name "5.5" on three artifacts. Polymarket's 79–88% on "Fable by Oct 24" two weeks earlier.

**Lessons.**

1. *The model treated ageing sightings as evidence against a release.* Each week without a launch moved the October sightings further out on a lead-time curve whose median is 5–12 days, so their weight fell and the forecast drifted down (49% → 45% by Nov 30 in the last week) while the launch got closer. The leads for this release were 20–27 days. The lead-time tail is too thin, or the model lacks the idea that a model with catalog rows and partner strings exists and will ship. The adversarial review said this on Oct 30 (finding 10): 16 of 17 releases with a named catalog, EAP or partner signal shipped within about 75 days, yet the model implied a 20–24% chance that Fable would not ship in 62. → `EXPERIMENTS.md` E2, E4.
2. *The market was closer, by a lot, in the direction the backtest predicted.* The holdout calibration intercept was +0.74 (model too low) and the README called the live Fable number "probably low" before the release. A known bias that is not corrected is a choice. → E1 (blend), E5 (pool weight).
3. *The named-version rule failed its only forward test.* 85% is a fixed weight, not a fitted one, and it was applied on the strength of a catalog row, a commit trailer and a page heading. None of those is a first-party API identifier. → E3. Until then `named_versions.json` takes a name only under the stricter rule in `DAILY_RUNBOOK.md` §3 (hygiene rule 7).
4. *EAP strings vanishing preceded the launch by a day,* as on the day Fable 5.1 shipped. But five ids were also pruned on Oct 23 with nothing for 17 days. Two hits and one miss is not a rule; it is a reason to log removals. → E6.
5. *Dated tipster calls were late three more times.* → standing rule 4, E7.
6. *The day-before forecast was structurally unable to be high.* With a Monday launch and a forecast made Sunday, 6% for "by tomorrow" is what a smooth hazard gives. Short-range sharpness needs same-day evidence (first-party page changes, EAP removals), which is what the daily sweep is for.
7. *Release-day mechanics.* The engine counts releases dated before its origin, so the post-release run had to be dated Nov 10. Done by hand then; `daily.py` now does it.
8. *One disputed grade-A row.* The Nov 1 Mythos page sighting was logged without a saved copy; a desk re-fetch on Nov 2 found no "5.5", and another site put the reversion before the logged fetch time. It was kept as logged. Every grade-A row now records its fetch time, and `tools/sweep.py` keeps the name set it saw each day.

**What the model could not have known.** The exact day. Nothing public pointed at Nov 9 over Nov 10–12; the market had 11.5% on it.

## 2026-11-08 — Fetch failures hide first-party evidence

The weekly run could not fetch the models overview, the support release notes or the Mythos page from the cloud session (permission timeouts), in the week a first-party page was the freshest evidence. A weekly look is also too coarse for artifacts that live for hours: the Azure row lasted about 28 hours and `claude-onigiri-eap` sat in the Artificial Analysis frontend for three. Consequence: the daily sweep, with every check logged including failures (`data/raw/sweep_log.csv`). On 2026-11-10 all tier-1 URLs fetched cleanly with `curl` through the session proxy.

## 2026-11-02 — The weekday profile needs calendar sense (v3e)

Before v3e the model rated Tuesday Nov 3, a US election day, as Fable's single likeliest day, because Tuesday is Anthropic's most common launch day. Polymarket's daily ladder had already priced Nov 3 well below Nov 4. Fixed as an a-priori low-hazard day. The general point: when the market's shape differs from the model's on a specific day, look for a calendar fact the model does not have (holidays, the IPO date, a competitor's event) before assuming the market is noise.

## 2026-11-01 — One class clock masked a fresh sighting (v3d)

Each signal class's clock ran from its earliest sighting, so the Oct 13 Azure row masked the Nov 1 first-party page, and live runs could not see a sighting first seen on the run date. Fixed in v3d (most recent grade A/B sighting; same-day sightings in live runs). Tested and not adopted: a separate first-party signal class, which scored slightly worse in both periods.

## 2026-10-30 — Adversarial review of the backtest (`data/raw/adversarial_review.md`)

Twelve findings; the ones that should shape daily work:

- **The only clean out-of-sample result is v1 on the lockbox, and it lost to the old EWMA model at 30 and 90 days.** Everything since was designed after seeing the lockbox. The final model ties the EWMA over the full period and loses to it in the holdout at 90 days (p = 0.006). Do not describe the model as validated.
- **Calibration has opposite signs in the two periods**: too high in 2024–25 (intercept −0.46), too low in 2025–26 (+0.74, slope 1.26). An overall slope near 1 hid this. Always look at calibration by period.
- **Signal data is hindsight.** Sightings for 2023–25 were collected after the fact, so detection rates are too high and false-alarm counts too low (one false row before 2026). That is why the absence term hurt and is off, and why the false-alarm rate has a floor. The fix is prospective logging, which the sweep log now does.
- **A single curation decision moved the headline by 7 points** (dropping one EAP row during the review). Signal mapping decisions are forecasts in disguise; record who decided what and why, in the row's note.
- **Effective sample size is 13–16 events.** Pooled significance tests overstated it. Hence blocks.
- **Config selection was mostly noise**: probability of backtest overfitting 0.83 across the 27 stage-1 configs. The gains that hold are structural (cadence over base rate, signals over none, pooling over either part). Prefer structural changes with a mechanism to parameter tuning.
- **Haiku is a known hole.** The model gives Haiku 4–5% by Dec 31 from three long gaps and has no mechanism for a lineup-wide refresh; the market says about 20%. → E9.
- **`live.py` appended duplicate log rows when run twice.** Fixed then (it refuses a second block for the same date and version); `daily.py` and `weekly.py` now also refuse to recompute a frozen origin.

## What the signal record says (from `data/raw/signals_notes.md`; current counts in `data/source_ledger.csv`)

- Specific client and partner strings are late: 0–5 days. Codenamed EAP strings run 1–29 days, and about half of codenames never map to a release.
- First-party "coming weeks" has meant 6–18 days (five cases). "Later this year" meant 124 days once and never once.
- Red-team planet codenames lead by 4–32 days: good evidence that something is coming, weak on which tier.
- Cloud catalog rows are bimodal: 0–1 day, or 16–149 days. Useless for timing alone.
- Public model IDs have never pre-staged in the SDK, the docs, Claude Code or OpenRouter (0 of 4). A null there says almost nothing.
- No Anthropic model has been documented as an anonymous arena entry.
- Launch weekdays in 2026: Tuesday dominates (6 of 12); Opus 5 was the only Friday.
- Six releases in 2023–25 have no logged signal at all. That reflects how little monitoring existed, not how Anthropic behaved.

## Post-mortem template (use on a release day)

```
## YYYY-MM-DD — Post-mortem: <model> (shipped YYYY-MM-DD)
**What the forecast said.** Table: each frozen snapshot of the cycle: P(by release day), P(by next checkpoint), median and its error, inside 80% window, market beside each.
**Score.** From SCORECARD.md: this block's Brier, model vs market vs base rate; the running totals and the number of blocks.
**Other calls.** Name, co-launch, price, SWE-bench Pro: forecast vs outcome.
**Which signals led, and by how long.** Grade A/B rows mapped to the release, with lead in days. Say which mappings are inferences.
**Which were noise or wrong.**
**Lessons.** Numbered. Each one that implies a change names its EXPERIMENTS.md entry.
**What the model could not have known.**
```


## 2026-12-04: test-end claims flip

The AB_REMOVED convention (12-03) counted every claimed end of an A/B test. One account reported the Opus/Sonnet test ended on 11-27 and on 12-02, and both times the test was reported back within a day. Counted as rows they added about +2 (Opus) and +5 (Sonnet) points by Dec 31 while the markets fell ~15. Rule now: count a test end only after it holds 3+ days or a second independent account confirms it. Lesson: before adding a signal type, ask what it does when the underlying state flips back and forth.
