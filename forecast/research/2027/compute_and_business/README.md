# Compute and business drivers of the 2027 release cadence

Research folder written 2026-12-21. Analysis and numbers are in [`analysis.md`](analysis.md). Reproduce them with `python3 -I analysis.py`, which writes `analysis_results.json` and `fig_*.png`.

## What is here

| File | Rows | Content |
|---|---|---|
| `compute_events.csv` | 26 | Anthropic compute deals and capacity, plus xAI/OpenAI reference cases. Each row has the stated capacity and online date, the observed status, and whether it came online as stated. |
| `funding_and_revenue.csv` | 53 | Funding rounds (Series E to H), strategic investments, run-rate milestones, IPO (DRS to S-1 to pricing to close), GAAP revenue, compute expense and operating income by quarter, headcount, the >80% new-model revenue share. |
| `training_timeline.csv` | 41 | Stated knowledge and training-data cutoffs for 22 Claude releases; pretraining delay; Model 2/3/4 training-finish dates (METR); Model 5-7 status; peer training-duration statements. |
| `epoch_data_center_*_20261221.csv` | — | Epoch AI data-center snapshot (grade B) used in the compute test. Downloaded unchanged. |
| `analysis.py`, `analysis_results.json`, `fig_cutoff_lag.png`, `fig_compute_vs_releases.png`, `fig_run_rate.png` | — | Analysis code and outputs. |

Every row has `source_url`, `source_grade` and `fetched_utc`, and a short exact quote where one applies. All fetches are dated 2026-12-21 between 13:20 and 13:28 UTC.

## Ten most decision-relevant findings

1. **FACT:** Several trained models are waiting, so the January pretraining delay does not gate early-2027 releases.
   - Models 4, 5, 6 and 7 are trained, internal and "have not been publicly released" (AIRD risk update, Dec 2026).
   - Model 7 has finished RL and is internally deployed.
   - "post-training of existing base models" was not paused (news/risk-report-updates, 2026-12-10).
   - Model 3's later snapshot shipped as Mythos 5.2.

   The binding constraints for 2027 H1 are the release pause pending misuse classifiers (Pace the Frontier, Part 2) and the new pre-external-deployment risk assessment. Neither has a public date.
2. **FACT:** The delayed run is a new frontier base. "We would have already begun training a new frontier base model ... delay this training run by at least six weeks, from November 2026 to January 2027 ... We may extend this delay further" ([AIRD update](https://www.anthropic.com/dec-2026-aird-risk-update)).
3. **INFERENCE:** The model pretrained from January probably ships around Q3 2027 at the earliest. A structural Monte Carlo (pretraining, RL, gating, possible further slip) gives P10/P50/P90 of 2027-07-04 / 08-15 / 10-05, with P(by Jun 30) = 8%. The naive cutoff+lag method says Apr 2027, but it is a lower bound because short lags reflect data refreshes, not new bases (see #4).
4. **FACT, then INFERENCE:** The knowledge-cutoff→release lag is getting shorter. The first release on each new cutoff month took a median of 104 days across 10 cutoffs (range 51 to 229). The 2026 cases took 75, 54 and 63 days; the trend is about −17 days per year. Cutoff months repeat across many releases (Jan 2026 for six, Jun 2026 for seven), so a cutoff marks a data snapshot, not a pretraining run.
5. **FACT:** New models carry the revenue. "model versions released in the six months ended September 30, 2026 accounted for over 80% of our revenue for the three months ended September 30, 2026" ([424B4](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm)). INFERENCE: this is the strongest structural pull toward a short release cycle, and it now sits under public-market reporting (IPO on 2026-11-19).
6. **FACT:** Revenue is still growing quickly but is slowing. Run-rate was about $1B (Jan 2025), $9B (end 2025), $30B (Apr 2026), $47B (May) and $81B (Oct 31 2026). GAAP revenue QoQ was +144% in Q2 2026 and +47% in Q3. INFERENCE: slowing growth plus about $70.7B of compute obligations in the 12 months after Sep 30 adds pressure to ship usage-driving models in 2027 H1.
7. **FACT:** Capital is not a constraint. The IPO raised $91.6B for Anthropic plus a $26.0B private placement, on top of $131.9B of cash and short-term investments at Sep 30. Compute commitments total about $900.9B. Most 2027 capacity is scheduled: Google/Broadcom about 5 GW from 2027, AMD 1 GW in H1 2027, Amazon Trn3, SpaceXAI fully delivered by December 2026.
8. **INFERENCE from FACT inputs:** There is no reliable evidence that capacity coming online leads release bursts.
   - Raw lag-2 to 3 month correlations are positive for Anthropic (ρ≈0.45) and OpenAI (ρ≈0.3–0.35).
   - They are not robust to detrending, and xAI shows nothing.
   - About 4 to 6 capacity steps per lab, and 21 tests were run.

   Do not add a compute-online hazard term on this evidence.
9. **FACT:** Compute links fastest to serving, not training. The SpaceX Colossus 1 deal (more than 300 MW, more than 220k GPUs, "within the month") came with a same-day doubling of Claude Code limits on 2026-05-06. Opus 5.5 "requires less compute to serve than Opus 5". INFERENCE: serving cost, and so the price tier, is a plausible gate for a large frontier model's general release.
10. **FACT:** Anthropic is "holding onto more recent models for slightly longer before their public release" (METR, Nov 2026). Model 3 took about 1.5 to 3 months from finishing training to public release. The AIRD update moved the AECI measures to internal release dates. INFERENCE: the internal-to-public lag is now a policy variable that is growing, not a stable constant.

## Data-quality caveats

- **Cutoff months are coarse.** I measure lag from the end of the month, which gives the shortest lag. A "knowledge cutoff" is not a pretraining start date.
- **Epoch capacity is estimated.** It is a satellite-based estimate (grade B). Its lab attribution uses Epoch's own `#confident`/`#likely` tags. It does not see Google-hosted TPU capacity used by Anthropic or anything Anthropic used before mid-2025. Colossus 2's Anthropic share is unknown; it is included only in a sensitivity run.
- **SEC metrics are company-defined.** Run-Rate Revenue is defined in the prospectus as trailing-28-day consumption annualised plus monthly subscriptions times 12.
- **Values marked DERIVED in the CSV are my arithmetic:** the $71B on Sep 30, the 2025 headcount of about 1,960, and the implied market capitalisation of about $1.1T.
- **METR's training-finish dates are second-hand.** METR is a third party reporting codenames that Anthropic shared with it (grade B). The Model 3 = Mythos 5.2 mapping is first-party (AIRD update).
- **The competitor release file mixes tiers.** Labs' release counts are not comparable one-to-one.

## Could not reach or verify

- x.ai news pages (Cloudflare; blocked by policy).
- NVIDIA and Broadcom investor-relations pages for the OpenAI deals (HTTP 403). I used OpenAI's and AMD's own pages instead.
- The Wayback Machine (no connection). Because of this, older docs model tables and the Claude Opus 4.1 cutoff are unverified.
- Whether these 2026 targets were met: Amazon "nearly 1 GW by end of 2026", Google ">1 GW in 2026", and the OpenAI "first GW in 2H 2026" deals (NVIDIA, AMD, Broadcom). I found no public confirmation as of 2026-12-21.
- The Project Rainier first-announcement date. Only "less than one year" was stated.
- No fetched page contained instructions addressed to AI agents.

## Proposals

**New data rows:** `proposed_signals_research.csv` (one row, same columns as `data/raw/signals_research.csv`). Also consider:
- `FIRST_PARTY_DOC` rows for the 12-10 AIRD/alignment risk updates: four trained, unreleased models (Models 4–7), and a pretraining start of no earlier than January 2027.
- A `named_versions`-neutral note that a "next Opus" is referenced first-party (12-18 post). That is evidence of existence, not timing.

**New signal types:**
1. `GATE_STATUS`: first-party statements about the release pause, a risk assessment completed before external deployment, or external evaluator reviews. When the pause lifts it should move the hazard sharply. Mechanism: the pause is the binding constraint on releases from existing bases.
2. `CAPACITY_ONLINE` (serving): rate-limit or price changes that cite new capacity, as on 2026-05-06. Treat it as a soft lead for large-model GA, not for small tiers.
3. `EARNINGS_CALENDAR`: Anthropic's first 10-Q/10-K and earnings-call dates. Use them as calendar features, the way the IPO date was.

**Testable hypotheses:**
- **H1:** In 2027 H1, non-Opus releases (Sonnet/Haiku/Fable tiers) will outnumber Opus/Mythos frontier releases by at least 2:1. Mechanism: commercial pull (>80% revenue from new models) set against safety gates that bind the frontier tier hardest.
- **H2:** The first general release after the pause lifts will come within 30 days of a first-party statement that the misuse classifiers meet the new standard. Mechanism: models 4–7 already exist and are post-trained.
- **H3:** The first model on a January-2027-pretrained base will not be publicly released before 2027-07-01 (P ≈ 0.9). It will carry a knowledge cutoff of Dec 2026 to Feb 2027. This is checkable from the system card when it ships.
- **H4:** The cutoff-to-first-release lag stays at or under 90 days for 2027 data refreshes of existing bases, and runs 150 days or more for the new base. This tests the "staircase" reading. If both kinds show about 60 days, my structural model is too slow.
- **H5:** No compute-online signal adds forecast skill at a monthly horizon. Re-run `analysis.py` with Epoch's next snapshot; only a detrended ρ of at least 0.4 that replicates across labs should change this.
