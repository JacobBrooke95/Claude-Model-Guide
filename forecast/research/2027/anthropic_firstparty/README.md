# Anthropic's own published record and 2027 releases

Research desk folder. Written 2026-12-21. Every fact below comes from a first-party page that was opened on 2026-12-21 (fetch times are in the CSVs). Tags: **FACT** means sourced and quoted; **INFERENCE** means it is my reading; **UNKNOWN** means not established.

## What was collected

| File | Rows | What it is |
|---|---|---|
| `forward_statements.csv` | 54 | Dated forward-looking statements by Anthropic, Dario Amodei and Sam McCandlish, 2023-03 to 2026-12, with outcome, outcome date, lag and resolution (delivered / late / early / contradicted / open). |
| `deprecations.csv` | 17 | Every API deprecation since 2024-09, plus fast-mode deprecations and consumer model-selector removals. Includes notice days, model age, and the launches before and after each announcement. |
| `deprecation_floors.csv` | 18 | The deprecations page's "Not sooner than" retirement dates for active models. |
| `launch_anatomy.csv` | 312 | For each release since Claude 3: launch-post date label, earliest Wayback capture of the launch and docs pages, API release-notes entry, Python SDK model-enum entry, system-card reference, RSP determination, pre-announcement in an earlier post, predecessor deprecations, and first-party posts in the 21 days before launch. Each row has a lead in days (negative means before launch). |
| `proposed_anthropic_releases.csv` | 8 | One optional addition (Claude Instant 1.2) and note corrections. None of them changes a date. |
| `proposed_signals_research.csv` | 7 | Three historical FIRST_PARTY_DOC pre-announcement rows to add, and four source-URL corrections (relay URL to primary URL) for rows that already exist. |

**Sources read.** I read these in full:
- The 12-18 safeguards post.
- The 12-10 risk update, and both of its PDFs: the AI R&D Risk Update and the Alignment Risk Update.
- The August 2026 Risk Report, selected sections.
- The Fable 5.2 / Mythos 5.2 system card, RSP and AECI sections.
- Both "Pace the Frontier" essays.
- The RSP page and its updates log.
- The Frontier Safety Roadmap.
- The deprecations, release-notes (full history back to 2024-05), pricing and models pages.
- The Fable 5 suspension and redeploy posts.
- The Opus 4.8 through Fable 5.2 launch posts.

I fetched all 597 anthropic.com URLs in the sitemap (news, research and top-level pages). From them I extracted publish dates and ran a keyword scan for forward-looking language. I also fetched 7 essays from darioamodei.com, 11 claude.com changelog entries, and the Python and TypeScript SDK CHANGELOG.md files from raw.githubusercontent.com.

## Ten findings that matter most for forecasting 2027

1. **FACT: the current internal frontier model will not be released.** The 12-10 AI R&D Risk Update says "Model 7" crossed the RSP "Automated R&D in key domains" threshold. It is the first "highly capable" model, and Anthropic has "not publicly deployed this model and do[es] not plan to." The internal pipeline also includes Models 1, 2, 4, 5 and 6, none of them released. Model 1 and Model 2 were stated in August as having no release plans. Only "Model 3" became public, as a "later snapshot ... released as Claude Mythos 5.2". Source: anthropic.com/dec-2026-aird-risk-update (PDF), fetched 13:23 UTC.
   - **INFERENCE:** internal capability is now running well ahead of what ships. A next public Opus will not be the internal frontier model.

2. **FACT: new frontier pretraining starts in January 2027 at the earliest, and only part of R&D is delayed.**
   - Delayed: "next major pretraining run ... by at least six weeks, from November 2026 to January 2027 ... We may extend this delay further."
   - Not paused: "smaller-scale R&D, sub-frontier or experimental pretraining runs, or post-training of existing base models."
   - The alignment update adds that a classifier "since November 24, 2026, has also covered RL runs of other models with capabilities similar to or slightly below Model 7's."
   - **INFERENCE:** a model trained on the new base is unlikely to ship before roughly Q2–Q3 2027 (pretraining, then RL, then the new pre-deployment risk assessment). The next Opus is more likely a post-train of an existing base that is already in RL.

3. **FACT: what holds the next Opus is a gate on its release, not its training.**
   - Pace Part 2 (November 2026): "paused the general release of new frontier models (pushing back some model launches) until we can improve our misuse classifiers — we found they were not yet at the standard that we believe more capable models require."
   - The 12-18 post (McCandlish): "Starting with our next Opus model, we will block research on pretraining ... data, tokenizers, model architectures, optimizers, and scaling ... Blocked work will fall back to an earlier Claude model."
   - **INFERENCE:** the 12-18 post defines the safeguard package the next Opus will ship with, so the next Opus exists and is planned. The end of the hold is most likely announced by a safeguards post saying the classifiers meet the standard. No date was given. See finding 7 for how long such posts have led launches.

4. **FACT: there is a new gate before external deployment.**
   - 12-10: "For future frontier models, these [RSO-approved risk assessments] will expand to include assessments before pretraining and external deployment."
   - 14-day rule: "For the first 14 days after training each model that advances the frontier of capabilities, we will not apply that model to research aimed at improving the capabilities of future AI models." This is an experiment, it "may be revised", and it was "not in effect for the models described in our Risk Updates."
   - **INFERENCE:** the 14-day wait governs internal capabilities-research use, not external release. It slows the internal loop, which slows 2027 cadence at the margin, but it adds no fixed delay to a launch. The pre-external-deployment risk assessment is a new step in every 2027 frontier launch.

5. **FACT: released models are capped on AI R&D.** "Both measures are designed to keep these models from advancing substantially beyond the capabilities of Claude Opus 5.5 in this area." Training changes have applied since Fable 5.2 (2026-11-09).
   - **INFERENCE:** 2027 releases will improve on general capability while AI R&D is held near the Opus 5.5 level. Benchmark-led naming such as a big "6" jump may be held back by this. Treat any name-change claim as weak.

6. **FACT: when Anthropic pre-announces its own releases, it has a strong but slightly late record.**
   - "Coming weeks" for a named model delivered in 6–15 days in 2026: Fable 5 in 12 days, Sonnet 5.5 in 6, Haiku 5.5 in 15 and 9.
   - Earlier "coming weeks" promises took 55 days (2025-08 to Sonnet 4.5) and 58 days (2023).
   - "Later this month" for Haiku 3.5 missed by 4 days.
   - "Later this year" for Haiku 3.5 and Opus 3.5: Haiku shipped; Opus 3.5 never shipped.
   - Non-model "coming weeks" promises (bio access) ran 84–100 days.
   - Across `forward_statements.csv`: 28 delivered, 3 late, 1 early, 1 contradicted (the Sonnet 5 price rise was cancelled), 1 partly contradicted (Opus 3.5), 19 open.
   - **INFERENCE:** a launch post that names the next models is the single best first-party timing signal. Nothing of that kind exists for 2027 yet.

7. **FACT: no first-party artifact leads a launch; everything lands on launch day.** Lead times by artifact type:

   | Artifact | Lead time |
   |---|---|
   | API release-notes entry | 0 days (n=26) |
   | Python SDK model enum | 0 days (n=19) |
   | System card referenced in the launch post | 0 days (n=26) |
   | Earliest Wayback capture of the launch page | 0 days in 24 of 25 cases (the exception is Haiku 3.5, pre-announced 13 days earlier) |
   | Earliest Wayback capture of the docs "what's new" and prompting pages | 0 days (later captures are crawl lag) |

   Only two kinds of first-party item lead a launch:
   - **(a) explicit pre-announcements:** 6 to 84 days before launch, median 18 (n=9);
   - **(b) "safeguards are nearly ready" posts for gated models:** the Glasswing update came 18 days before Fable 5, and the Opus 4.8 post 12 days before.

   Thematic safety and research posts cluster in the 21 days before most launches, but they are not specific.

8. **FACT: deprecations come after launches.**
   - A deprecation followed the previous launch by a median of 10.5 days. A random day in the same span sits a median of 25 days after the previous launch.
   - The next launch came a median of 34 days after a deprecation. From a random day it comes a median of 24 days later, so a deprecation is no better than chance at predicting a launch.
   - All "Not sooner than" retirement floors equal launch + 365 days exactly, so they carry no forward information.
   - The Opus 4.5 deprecation (2026-11-23, retirement 2027-01-22) came one day before its anniversary.
   - Haiku 4.5's floor (2026-10-15) passed with no API deprecation.
   - **INFERENCE:** do not use deprecations as a leading signal. Expect Opus 4.6 and Sonnet 4.6 deprecation notices around 2027-02-05 and 2027-02-17 whatever is launched.

9. **FACT: Anthropic has put dated commitments in its own calendar for early 2027.**

   | Due | Commitment | Source |
   |---|---|---|
   | 2027-01-15 | "Policy framework for targeting the pace of AI development (due January 15, 2027)" | Roadmap |
   | 2027-01-01 | Fully automated attack investigations (safeguards) | Roadmap |
   | "Coming months" | Next full Risk Report; earlier full reports were February 2026 and August 2026 | 12-10 update |
   | 2027-07-01 | "Leveling up across the board" (security) | Roadmap |
   | 2027 | Compute "will begin coming online": 5 GW Google/Broadcom TPU | news/higher-limits-spacex, 2026-05-06 |

   **INFERENCE:**
   - A February 2027 full Risk Report is likely; external review is triggered if it is significantly redacted.
   - The pace-policy deliverable (01-15) and the January pretraining go/no-go fall in the same window. Mid-January to February 2027 is when the hold is most likely to be either reaffirmed or relaxed in public.

10. **FACT: Anthropic has said, and repeated, how its competitor-relative commitments apply.**
    - The RSP v3.4 commitments quoted in the 12-10 update say "We will delay AI development and deployment as needed" in two scenarios: Anthropic in the lead, or competitors with strong safety.
    - Anthropic says it meets neither ("our best guess is that at least one such company will soon develop models that are comparable to or of greater capability than Model 7").
    - Amodei: US labs are "rarely more than a few months apart." McCandlish: US labs are "rarely more than six to 12 months ahead of the best Chinese models."
    - **INFERENCE:** under its own policy, Anthropic is not obliged to delay for competitive reasons. The hold is voluntary and gated on classifiers and security. Competitor releases could shorten it through commercial pressure, but nothing first-party says so.

## The gating sequence for the next Opus and for 2027 (INFERENCE throughout)

The 12-18 post, the 12-10 update and the two Pace essays fit together like this.

1. **Misuse-classifier standard (release gate, open-ended).** "Paused the general release of new frontier models ... until we can improve our misuse classifiers." The next Opus additionally needs the new AI-R&D blocks with visible fallback ("Starting with our next Opus model"). So yes: the classifier work must finish first. The Fable 5 precedent:
   - "In the month prior to launch, we transferred staff ... to double the number of researchers and engineers working on this problem".
   - "We're making swift progress on developing these safeguards and expect to be able to bring Mythos-class models to all our customers in the coming weeks" came 12 days before release.

   On that precedent, the first readable sign of the end of the hold is a similar statement.
2. **RSO-approved risk assessment before external deployment** ("will expand to include assessments before pretraining and external deployment"). This is new for future frontier models, so it applies to every 2027 frontier launch. Its duration is unknown.
3. **Pre-deployment external testing** (METR, CAISI, UK AISI, now embedded evaluators). The system card is published on launch day. So far this step has never shown up publicly before a launch.
4. **14-day wait.** This governs internal use for capabilities research. It is not a release gate.
5. **Pretraining gate (January 2027, extendable).** This is for the *next* base model, not the next Opus. With an RSO-approved risk assessment before pretraining, and security work ("highly restricted computing clusters ... which we will keep strengthening before we train our next model"), a slip past January is explicitly possible.

**Which families count as "frontier".** Pace Part 2 says "new frontier models". The 14-day rule applies to "each model that advances the frontier of capabilities". The 12-10 update speaks of "substantially more powerful training run or deployment".
- Fable/Mythos and Opus are plainly in scope; the 12-18 post singles out Opus.
- Sonnet and Haiku are not frontier by capability. Their releases are not obviously held by this pause, but there is no first-party statement either way (UNKNOWN).
- Fable 5.2 shipped 2026-11-09, and the pause is described on 11-30 as "recently". So the pause began between 11-09 and 11-30 (bounded, not dated).

## Data-quality caveats

- **Page "Published" labels can move.** The Fable 5.1 page now says "Published Sep 15, 2026". Release notes, the /claude/fable hub and the earliest Wayback capture (2026-09-01 18:02 UTC) all say Sep 1. The 3.5 Sonnet page says Jun 21; the launch was Jun 20. Never date a launch from the label alone.
- **Replacement models on the deprecations page and in release notes have been rewritten.** For example, Claude 1 now shows "→ claude-haiku-4-5". The 2025-08-13 and 2026-04-14 notes name replacements that did not exist on those dates. Only the dates are reliable.
- **Mythos Preview's status conflicts.** The deprecations page says "Deprecated June 9, 2026 / To be announced". The SDK changelogs of 2026-12-09 say "remove retired Claude Mythos Preview model".
- **Wayback data is thin.** The web.archive.org CDX endpoint was refused by the proxy (connection reset). I used the archive.org availability API (earliest snapshot) as the documented alternative. It gives only the earliest capture, sometimes answered "none" for pages that were captured (one retry recovered most), and cannot see system-card slugs, which redirect to PDFs. First-capture dates are upper bounds on first existence.
- **The keyword scan is not a full read.** The scan of 597 pages can miss forward statements phrased unusually. Statements on darioamodei.com carry month-only dates (Pace Part 1 "September 2026", Part 2 "November 2026"); `statement_date` uses `YYYY-MM-??` there.
- **SDK enum coverage is partial.** The Fable 5.1 model id never appears in the Python SDK changelog, although SDK 1.3.0 shipped on 2026-09-01.
- **Outcome tagging is mine.** "Delivered" for vague horizons (for example "every few months") is generous.

## What I could not reach

- **web.archive.org CDX API:** connection reset by the proxy. Worked around with archive.org/wayback/available, as described above.
- **Not read in full** (time): system-card PDFs other than Fable 5.2, claude.com/blog and resources articles, and the anthropic.com/engineering index. The sitemap lists no /engineering/ URLs; engineering posts appear under /research/.
- **Not attempted:** X, Reddit, LMArena, and paywalled press (out of scope by rule).
- **Text addressed to AI agents:** none found. One research page, `research/claude-code-auto-mode`, quotes an "ignore previous instructions" string as an example of prompt injection. It is benign and was not acted on.

## Proposals

**New data rows** (in this folder; the orchestrator decides):
- `proposed_signals_research.csv`: three historical FIRST_PARTY_DOC pre-announcement rows and four primary-URL corrections.
- `proposed_anthropic_releases.csv`: note corrections (no date changes) and an optional Claude Instant 1.2 row.

**New signal types:**
1. `FIRST_PARTY_PREANNOUNCE`, split from FIRST_PARTY_DOC. Use it when a launch or safeguards post names a next model or says "in the coming weeks". It has the best measured lead: 6–18 days in 2026.
2. `FIRST_PARTY_GATE_CLEARED`. This is the counterpart to the existing hold overlay: a first-party statement that misuse classifiers now meet the standard, or that the pause is lifted. Precedent: Opus 4.8 post, 12 days before Fable 5.
3. `FIRST_PARTY_HOLD` as a model class, which would replace the `opus-pause-2026-12` overlay. EXPERIMENTS E12 is relevant. The reference class here: 2026-06-12 suspension to 2026-07-01 restoration (19 days, externally imposed); the 11-30 pause is still open.

**Testable hypotheses, each with a mechanism:**
- **H1.** A named "in the coming weeks" in a launch post leads to release in 5–20 days (2026 n=4, all inside). Mechanism: same-generation follow-ons are finished and staged when the flagship ships. Test this on the next flagship launch post.
- **H2.** The next Opus ships within 7–21 days of a first-party post saying classifier or safeguard readiness, and not before such a post. Mechanism: the release is gated on that work, and Anthropic has repeatedly published the gating status. This is falsified if an Opus ships with no prior safeguards-status post.
- **H3.** No model trained on the January-2027 base is publicly released before 2027-05-01. Mechanism: pretraining from January at the earliest (extendable), then RL, then the new pre-deployment risk assessment, then the classifier standard. Resolve on the first launch post that says "new pretrained model" or "next generation".
- **H4.** API deprecation notices for Opus 4.6 (floor 2027-02-05) and Sonnet 4.6 (floor 2027-02-17) arrive within ±14 days of their anniversaries regardless of new launches. Mechanism: 2026 deprecations hugged the 1-year floor. This is falsified if they come more than 30 days late. Haiku 4.5 is already a counter-example.
- **H5.** A full Risk Report is published by 2027-03-31, and it is at least partly redacted with external review, because it covers Model 7. Mechanism: the 6-month cadence (Feb and Aug 2026) and the RSP obligation the 12-10 update cites.

**Calibration note for the desk (INFERENCE).** First-party statements are now explicitly against near-term frontier timing (the pause, the pretraining delay, a new pre-deployment gate). They are also explicitly in favour of a next Opus existing, with its safeguard design public. The record says Anthropic announces gate status before gated launches, so absence of a readiness post is informative. In 2026 there was no case of a gated model shipping without one.
