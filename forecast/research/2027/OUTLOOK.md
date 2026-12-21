# What 2027 might look like for Anthropic's model releases

Written 2026-12-21 by the orchestrating session, from four research folders in this directory and the experiments run the same day (`../../EXPERIMENTS.md`, E14–E20). Every number below is tagged as one of three kinds. Keep them apart when quoting:

- **MODEL**: the live forecaster (v3f from 2026-12-21; the 2027 simulation was run on v3e), with no human input.
- **EVIDENCE**: a sourced fact from the research folders, spot-checked where marked.
- **JUDGEMENT**: my synthesis. It is not fitted, not backtested and not scored yet. It is written down now so that it can be scored later.

## 0. Scored the same day: Opus 5.6 and Sonnet 5.6 shipped on 2026-12-21

This document was written on the morning of 2026-12-21. That afternoon Anthropic released Opus 5.6 and Sonnet 5.6 together (https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6). Everything below §0 is left exactly as written so the judgement can be scored.

- **Resolved against the judgement.** "Any Anthropic release, Dec 21 2026 – Jan 5 2027": JUDGEMENT 5%, MODEL ~50%, market (Opus by Dec 31) ~65%. "Opus 5.6+ by 2027-01-31": JUDGEMENT 55%, MODEL 76%, market ~91%. Both resolved YES. Brier for the two: judgement 0.90 + 0.20; model 0.25 + 0.06. The judgement was the worst of the three forecasters on both.
- **What I got wrong.** I read the 12-18 "Expanding our safeguards" post as the start of a long hold. It was the last step before launch: the release post says "we held back the general release of Opus 5.6 to strengthen some of these protections" and launches Opus 5.6 "with a new classifier that blocks research on pretraining large language models". In §4 I had listed "a first-party post saying the classifiers or safeguards are ready" as the signal that would move scenario A to ~85%, with a lead of 1–3 weeks. The 12-18 post was that signal, with a 3-day lead, and I did not recognise it as one. The model's existence term (v3f) did fire on it.
- **What held.** The gate framing was right in kind: release was held for safeguards (EVIDENCE, release post and system card). "Model 6" in the risk update was an early Opus 5.6 (system-card footnote 1); Models 5 and 7 remain unreleased, and "Opus 5.6 is less capable than Model 7." The pretraining run is still "delayed … by at least six weeks", with no new date. Sonnet 5.6 ships without the pretraining classifier.
- **Consequence for the rest of this document.** Scenario A happened early, so scenarios B and C as written are moot for Opus/Sonnet. The open 2027 questions are now Fable/Mythos (model median Feb 2), Haiku, the next Opus (model median Mar 10), and the new-base timeline, which this release does not change. The count and release-day judgements (13 models, 10 days) predate the release and are kept for scoring; I would now move them toward the model. I am not re-issuing new judgement numbers the same day as a miss.

## 1. The short version

- **The thing that holds the next releases is a gate, not training.** Anthropic has trained models it has not released. Its 12-10 risk update names Models 5, 6 and 7 as "subsequent internal models that have not been publicly released." The general-release pause lasts "until we can improve our misuse classifiers." Post-training of existing bases was not paused. (EVIDENCE; quotes checked against the PDF.)
- **The strongest internal model is not coming out.** Of Model 7, the same update says "we have not publicly deployed this model and do not plan to." Released models are being held near Opus 5.5 on AI R&D ability. (EVIDENCE; checked.)
- **The delayed January pretraining run is a 2027 H2 story.** The two research agents put the first model on that new base after about May 2027 (first-party read) and at a median of mid-August, with 8% before July (compute agent's timeline). (JUDGEMENT built on EVIDENCE.)
- **The commercial pull is strong.** Model versions under six months old made "over 80% of our revenue" in Q3 2026 (424B4 prospectus; checked). Anthropic is now publicly listed, and about $71B of compute payments fall due within 12 months. Capital and scheduled compute are not the constraint. (EVIDENCE.)
- **The model expects 2027 to look like 2026.** It gives about 17 models on 13 release days. It cannot express a company-wide gate, so I expect fewer releases, bunched together, with a quieter first half. (MODEL vs JUDGEMENT; see §3.)

## 2. What the model says (MODEL)

From `data_crunch/outlook.md`. This is the v3e configuration at origin 2026-12-21, with the Opus pause overlay. Releases after each family's next one are simulated from the model's own cadence draws (method in that file).

| | Opus | Sonnet | Haiku | Fable | Mythos |
|---|---|---|---|---|---|
| Next release, median | Jan 14 (Jan 20 with overlay) | Feb 2 | Jul 9 | Feb 9 | Feb 8 |
| Expected releases in 2027 | 4.1 | 3.3 | 1.5 | 4.1 | 4.5 |
| P(at least 2 in 2027) | 98% | 96% | 38% | 96% | 97% |

- **Total:** about 17 models on about 13 release days, 80% range 12–22 models.
- **Generation 6:** P(6.x debuts in 2027) = 71%.
- **Change from v3f on 12-21:** it raises the near term where a family has a solid sighting. At the 12-20 origin, Opus by Jan 31 moves from 70% to 76% and Sonnet from 48% to 61%. It does not change the shape of the year.

**Known blind spots**, from the diagnostics and this report:
1. Families are independent clocks, so the model gives about 99% for "a release in every quarter." Anthropic has had empty quarters.
2. A hazard multiplier such as the pause overlay can delay a release but can't stop the clock. The pause costs under 0.1 model a year.
3. The model has no idea of a backlog of finished models waiting behind a gate.
4. In the backtest, its forecast a week before a release put the release below its own lower quartile in 22 of 22 cases, a median of about 54 days late. v3f addresses part of this.

## 3. The gate scenarios (JUDGEMENT)

The research gives the order of gates for a frontier release:
1. the misuse-classifier standard;
2. for future frontier models, a pre-deployment risk assessment approved by the Responsible Scaling Officer;
3. launch.

The 14-day wait in the 12-10 update applies to using a new model for internal research, not to release.

The precedent for timing: before Fable 5, first-party "safeguards nearly ready" posts appeared 18 and 12 days ahead of launch. In 2026, a named "coming weeks" meant 6–15 days. **No first-party artifact has ever appeared before launch day**: release notes, SDK ids and system cards all land on day 0. So the public tells are posts about gate status, plus relays and markets.

I use three scenarios. The weights are mine.

| Scenario | What happens | Weight |
|---|---|---|
| **A. Gate clears in January** | A post saying safeguards are ready arrives in early-to-mid January, and the next Opus (a post-train of an existing base) ships 1–3 weeks later. Fable/Mythos follow within weeks. 2027 looks like 2026 from February on. | 45% |
| **B. Gate clears in late Q1** | The classifier work takes until March. Sonnet/Haiku may ship meanwhile if they don't count as "frontier" (UNKNOWN; the sources don't say). A cluster follows in April. | 40% |
| **C. Longer hold** | Nothing frontier before Q2: the classifier standard slips, or Anthropic ties releases to the new-base timeline or to the policy framework due 2027-01-15. | 15% |

### Numbers I would commit to now (JUDGEMENT)

To be scored against outcomes. For comparison, the model gives 76% (v3f) and the market about 91% on Opus by Jan 31.

| Question | My number | Model | Market |
|---|---|---|---|
| Opus 5.6+ by 2027-01-31 | **55%** | 76% (v3f, 12-20 origin) | ~91% |
| Any frontier release (Opus/Fable/Mythos) by 2027-03-31 | **85%** | 99% (v3e, 12-20 origin) | n/a |
| Number of models released in 2027 | **13** (80%: 9–18) | 17 (12–22) | n/a |
| Number of release days in 2027 | **10** (80%: 7–14) | 13 (10–16) | n/a |
| A model on the January-2027 base public by 2027-06-30 | **12%** | not modelled | n/a |
| Generation 6.x name used in 2027 | **60%** | 71% | n/a |
| At least one calendar quarter of 2027 with no release | **25%** | ~1% | n/a |
| Any Anthropic release, Dec 21 2026 – Jan 5 2027 | **5%** | 50% (v3e, 12-20 origin, any family) | Opus by Dec 31 alone ~65% |

**Why my numbers sit below the model's, briefly:**
- The hold is real and voluntary. Anthropic says no competitor scenario in its RSP requires it.
- The strongest model is withheld.
- A gate shifts releases together, which removes release days more than releases.
- The industry is still speeding up: the median gap between a competitor's major releases fell from 210 days in 2023 to 84 in 2026, with no ceiling in sight. Anthropic's 2026 median of 21 days was the fastest of any lab.
- The revenue pull above.

Those last two are why I'm not lower.

## 4. What would move these numbers fastest

- **A first-party post saying the classifiers or safeguards are ready, or that the pause is lifted.** By precedent, release follows in about 1–3 weeks. Scenario A goes to about 85%. Proposed signal type: `FIRST_PARTY_GATE_CLEARED`.
- **A named pre-announcement** ("in the coming weeks"): a median 18 days ahead.
- **The policy framework on the pace of AI development, due 2027-01-15, and the next full Risk Report** ("in the coming months"). Either may state release conditions.
- **Not useful:**
  - Deprecation notices: they follow launches, a median of 10.5 days after the previous one, and predict nothing.
  - Compute coming online: there is no detectable link to release bursts.
  - Competitor launches: no reliable effect; the γ term stays out.
- **Watch the market–model gap on Opus.** It reached +0.50 on 12-19, the largest on record. Whichever way it resolves, it gets a post-mortem.

## 5. What the research changed, and what it proposes

**Done on 2026-12-21:**
- **Experiments.** Four were pre-registered and run in a fixed order. E16, an existence term with case-count shrinkage, passed every rule and was adopted as **v3f, provisional**: it reverts if its forward score is worse than v3e's after two more resolved blocks. E14 (false-alarm floor) and E15 (untempered infra class) failed narrowly. E20 (Haiku follows Sonnet) failed clearly.
- **Research committed.** It holds data that didn't exist in the repo before:
  - 54 dated forward statements with their outcomes;
  - launch anatomy back to Claude 3;
  - deprecation timing;
  - knowledge-cutoff-to-release lags (median 104 days, falling about 17 days a year);
  - compute and funding timelines from SEC filings;
  - a verified competitor history with 43 proposed rows;
  - an ECI leadership timeline.

**Proposed, not applied.** These need the owner or a pre-registered experiment:
1. **New signal types:**
   - `FIRST_PARTY_GATE_CLEARED`, `FIRST_PARTY_PREANNOUNCE` and `FIRST_PARTY_HOLD` (as a model class instead of an overlay);
   - `COMPETITOR_PREVIEW`, `CAPACITY_ONLINE` and `EARNINGS_CALENDAR`.
2. **A "stopped clock" form for holds.** Zero hazard for a stated span, with a backlog release when it ends. This is the only way the model can represent the gate. It is a model change, so it needs an experiment, and with one past case it can't be fitted. It may have to remain a judgement overlay with a different shape.
3. **Shared clocks.** Fable and Mythos already launch together. Holds should apply company-wide.
4. **Applying the proposed rows** (`proposed_*.csv` in each folder). Each needs a spot-check of its source before it goes into the live data.
5. **Hypotheses to score forward**, written before the outcome (listed in each folder's README):
   - H2: the next Opus ships 7–21 days after a safeguards-ready post, and never without one;
   - H3: no model on the new base before 2027-05-01;
   - H-holiday;
   - H-overtake;
   - the deprecation-floor hypothesis.

## 6. Caveats

- **Weak data.**
  - Small samples everywhere: four winters, 17 overtakes, 4–6 capacity steps per lab.
  - Signal leads before 2026 were collected in hindsight.
  - The backtest pickles are v3c.
  - Epoch revises ECI scores.
  - Some first-party pages were re-dated after publication (Fable 5.1's page says Sep 15; it launched Sep 1).
- **Not reached:** x.com, x.ai/news, LMArena, Reddit (all blocked) and the Wayback CDX API (refused by the proxy).
- **v3f was chosen after its predecessor idea (E2) failed.** The protocol and the provisional status are the guard against that forking path, not a guarantee.
- **The judgement numbers in §3 are one person's synthesis.** They will be scored the same way as the model's, and should be trusted only once they have earned it.

Sources: `anthropic_firstparty/README.md`, `compute_and_business/README.md` and `analysis.md`, `competitors/README.md` and `analysis.md`, `data_crunch/outlook.md` and `diagnostics.md`, and `../../EXPERIMENTS.md` (log for 2026-12-21).
