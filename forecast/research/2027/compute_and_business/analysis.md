# Structural drivers of Anthropic's 2027 release cadence: analysis

Written 2026-12-21. Data: `compute_events.csv`, `funding_and_revenue.csv`, `training_timeline.csv` in this folder, the Epoch AI data-center snapshot copied here (`epoch_data_center_timelines_20261221.csv`, `epoch_data_centers_20261221.csv`, fetched 2026-12-21 13:27 UTC), and the repo's `forecast/data/anthropic_releases.csv` and `competitor_releases.csv`. Every number below comes from `python3 -I analysis.py`, which writes `analysis_results.json` and the three PNGs.

Tags: **FACT** means sourced (row in a CSV). **INFERENCE** means my own reasoning. **UNKNOWN** means not established.

---

## 1. Knowledge cutoff to release lag, and what the January 2027 pretraining start implies

### Data
22 Claude releases have a first-party, month-precision reliable-knowledge cutoff. The sources are the Transparency Hub, the system cards and the Claude 3 and 3.5 model-card PDFs. Claude Opus 4.1 has no stated cutoff in what I could open (UNKNOWN). Mythos Preview has only a bound ("before March 21, 2026"), so it is excluded from the fit. Lag is measured from the **last day of the cutoff month** to the release date. That choice makes lags as short as possible.

![lag](fig_cutoff_lag.png)

| Statistic (days) | Value |
|---|---|
| All 22 releases: median (P10 to P90) | 123 (64 to 240) |
| First release on each of 10 distinct cutoff months: median (min to max) | 104 (51 to 229) |
| Releases since 2026-01-01: median (min to max) | 108 (54 to 262) |
| Linear trend, all releases | −16 days per year |
| Linear trend, first-on-cutoff releases | −17 days per year |

First release on each new cutoff (FACT):

| Cutoff | Release | Lag |
|---|---|---|
| Aug 2023 | Claude 3 (Mar 4 2024) | 186 d |
| Apr 2024 | 3.5 Sonnet (Jun 20 2024) | 51 d |
| Jul 2024 | 3.5 Haiku (Nov 4 2024) | 96 d |
| Oct 2024 | 3.7 Sonnet (Feb 24 2025) | 116 d |
| Jan 2025 | Claude 4 (May 22 2025) | 111 d |
| Feb 2025 | Haiku 4.5 (Oct 15 2025) | 229 d |
| May 2025 | Opus 4.5 (Nov 24 2025) | 177 d |
| Jan 2026 | Opus 4.7 (Apr 16 2026) | 75 d |
| May 2026 | Opus 5 (Jul 24 2026) | 54 d |
| Jun 2026 | Fable/Mythos 5.1 (Sep 1 2026) | 63 d |

### Reading the trend
- **INFERENCE:** The pattern is a staircase. A cutoff month is reused by a run of releases: May 2025 by Opus 4.5, Opus 4.6 and Sonnet 4.6; Jan 2026 by six releases; Jun 2026 by seven. So the cutoff marks a **data snapshot**, and the models that share it are post-trained or refreshed variants. The lag to the *first* release on a new snapshot has fallen from about 3 to 6 months (2024 to 2025) to about 2 months in the three 2026 cases.
- **INFERENCE, important caveat:** A cutoff→release lag of 2 months cannot be a from-scratch frontier pretraining run plus RL plus safety testing. The prospectus says frontier runs "may span weeks or months" (FACT). METR says Model 3 finished training in Aug to Sep 2026 and shipped as Mythos 5.2 on Nov 9 (FACT, METR). Recent short lags therefore most likely reflect continued pretraining or mid-training on new data on top of an existing base. **The cutoff lag is a lower bound for a model whose pretraining starts in January. It is not an estimate of when that model ships.**
- **FACT:** The cutoff date and the pretraining start of a given base are not publicly linked. Dario dated Claude 3.5 Sonnet's training to "9-12 months ago" in Jan 2025, roughly Jan to Apr 2024. Its stated cutoff is April 2024 and it shipped June 2024. So a cutoff can sit at or after the start of training, through later data mixing. This makes the cutoff a noisy proxy.

### Implication for a model pretrained from January 2027
Facts used:
- Pretraining of "our next frontier model" was delayed "from November 2026 to January 2027", by "at least six weeks", and "We may extend this delay" (AIRD risk update, Dec 2026).
- Not paused: "smaller-scale R&D, experimental pretraining runs, and post-training of existing base models" (risk-report-updates, 2026-12-10).
- New gates: risk assessments "before pretraining and external deployment" for future frontier models; a 14-day waiting period before using new frontier models for capabilities research; general release of new frontier models paused until the misuse classifiers improve.

Two estimates of the earliest public release of the *January-pretrained* model (call it the post-Model-7 base):

| Method | P10 | Median | P90 |
|---|---|---|---|
| A. Naive: Dec 2026/Jan 2027 data cutoff plus the historical first-on-cutoff lag distribution | 2027-02-22 | 2027-04-13 | 2027-07-09 |
| B. Structural Monte Carlo (assumptions below) | 2027-07-04 | **2027-08-15** | 2027-10-05 |

Assumptions for B (all INFERENCE):
- Start 2027-01-15, uniform plus up to 14 days.
- 40% chance of a further slip of 30 or 60 days. The company says it may extend the delay.
- Pretraining triangular(45, 75, 120) days ("weeks or months"; the 2024 Sonnet example ran about 3 months).
- RL and post-training triangular(30, 60, 100) days (Model 3: training end to release about 45 to 100 days).
- Release gating triangular(14, 35, 90) days. This covers the new pre-external-deployment risk assessment, embedded evaluators and the classifier standard.

B gives P(release by 2027-06-30) = 8%, by 2027-09-30 = 88%, by 2027-12-31 ≈ 100%. The 100% is conditional on the run starting in Q1 2027 and succeeding; the model does not include run failure or an indefinite pause.

**INFERENCE, the most important point for the forecaster:** The January base is **not** the gating item for most 2027 H1 releases. FACT (AIRD update): Models 4, 5, 6 and 7 are trained, internal and unreleased. Model 7 is "substantially more capable" than the models in the August report, and its RL run and internal deployment have already happened. Post-training of existing bases continues. So 2027 H1 releases would come from bases that already exist. Their timing is set by:
1. lifting the release pause (the classifier standard);
2. the newly required risk assessment before external deployment;
3. the "next Opus" safeguard rollout (blocks on AI research work, 2026-12-18).

None of these has a public date. The pretraining delay mainly pushes the **generation after Model 7** to about Q3 2027 at the earliest.

---

## 2. Does new compute coming online precede bursts of releases?

### Method
- Epoch AI's satellite-based data-center timelines (grade B) are attributed to labs using only Epoch's `#confident` or `#likely` user tags.
- Colossus 1 is assigned to xAI until 2026-05 and to Anthropic from 2026-06.
- Epoch projections dated after today are dropped.
- The monthly H100-equivalent stock is compared with distinct release days per month. Anthropic uses `anthropic_releases.csv`; OpenAI and xAI use `competitor_releases.csv`, all tiers.
- Test 1: Spearman correlation between capacity added in the trailing 3 months, lagged 0 to 6 months, and releases in the month. The null distribution comes from circular shifts. Run raw and after detrending both series.
- Test 2: event study. Releases per month in the 3 months after a step of 25% or more month-on-month, compared with all other months.

![compute](fig_compute_vs_releases.png)

| Lab (months of data) | Raw lag-2/3 ρ (p) | Detrended, by lag | Step event: rel/mo after step vs otherwise |
|---|---|---|---|
| Anthropic (18, from 2025-06) | 0.45 (0.04) / 0.44 (0.04) | lag 2: 0.40 (0.06); lag 5: −0.45; others ≈0 | 1.2 vs 0.63 (4 steps) |
| Anthropic + speculative AWS sites + Colossus 2 | 0.51 (0.02) / 0.51 (0.01) | — | 1.2 vs 0.67 (3 steps) |
| OpenAI (35, from 2024-01) | 0.35 (0.01) / 0.30 (0.03) | lag 3 to 5: +0.22 to +0.25; lag 0 to 2: ≈0 or negative | 1.08 vs 0.83 (5 steps) |
| xAI (28, from 2024-08) | ≈0 at every lag | ≈0 or negative | 0.41 vs 0.45 (6 steps) |

Anthropic quarterly compute expense from the SEC filing (FACT; the best proxy for compute actually in use): $0.94B → 1.39 → 2.05 → 2.95 → 3.39 → 5.56 → 9.86B, Q1 2025 to Q3 2026. Quarter-on-quarter growth correlates with releases in the *same* quarter at r = 0.65 and with the *next* quarter at r = −0.44, n = 6.

### Honest reading
- **INFERENCE:** The raw positive correlations at lag 2 to 3 months for Anthropic and OpenAI mostly reflect shared trends. Capacity and release counts both rose through 2025 and 2026.
- After detrending, the sign changes from lag to lag, and the circular-shift p-values have a resolution of only about 1/17 for Anthropic.
- 21 lag-by-lab tests were run. At α = 0.05, one or two false positives are expected by chance.
- xAI, the cleanest case (own clusters, discrete steps), shows nothing. Grok 3 shipped the same day Colossus 1 reached 200k GPUs, and that is the one anecdote. Steps in Colossus 2 capacity did not raise xAI's release rate.
- **Verdict: no reliable evidence that compute steps lead release bursts at a monthly scale.** The data are equally consistent with "capacity and releases are both driven by revenue growth".
- Effective sample size is small: about 4 to 6 capacity steps per lab. The Anthropic series is also blind to compute before mid-2025 and to Google-hosted TPUs.

### Where compute *does* plausibly matter (INFERENCE, with mechanism)
1. **Serving, not training.** On 2026-05-06 the SpaceX/Colossus 1 deal coincided with a same-day doubling of Claude Code rate limits (FACT). Capacity shows up first as usage limits and prices. Opus 5.5 was priced below Opus 5 and is described as requiring "less compute to serve" (FACT, Opus 5.5 page). A large model that is expensive to serve can be held back by serving capacity, independent of training.
2. **Large 2027 capacity arrivals are scheduled (FACT):**
   - Google/Broadcom: about 5 GW "starting in 2027".
   - AMD: first GW in H1 2027.
   - Amazon: Trn3, nearly 1 GW by end-2026.
   - SpaceXAI: full delivery expected December 2026.
   - Broadcom TPU leases: more capacity from 2027.
   - Microsoft: spend window began Nov 2026.

   **INFERENCE:** If frontier pretraining starts in January and other capability work is paced, 2027 compute is unlikely to bind release timing. The binding constraints are the self-imposed safety gates.
3. **Plans slip at the margin (FACT):**
   - Lambda's August 2026 tranche ($34.9B) became terminable after Lambda missed its facility-lease deadline.
   - Epoch puts the Barber Lake (TX) phase I at about 3 months later than Cipher's September 2026 target.
   - Project Rainier, Colossus 1 and Stargate Abilene came online roughly as stated.

   Of the Anthropic events whose dates have passed: 2 yes (Rainier, Broadcom lease portion), 1 likely (Colossus 1), 2 partial (first Fluidstack site yes, TX late; the Google ">1 GW in 2026" is unverified), 1 no (Lambda August). For OpenAI, the three "first GW in 2H 2026" deals (NVIDIA, AMD, Broadcom) have no public confirmation as of today (UNKNOWN).

---

## 3. Business trajectory and pressure to ship in 2027 (INFERENCE throughout, built on FACT inputs)

![run rate](fig_run_rate.png)

**Facts:**
- **Run-rate revenue:** about $1B (Jan 2025), over $5B (Aug 2025), about $9B (end 2025), $14B (Feb 12 2026), over $30B (Apr 6), over $47B (May), about $71B (Sep 30, derived), about $81B (Oct 31 2026).
- **Doubling time:** about 48 to 68 days in Q1 to Q2 2026, about 230 days from May to Sep, about 160 days implied by October's month.
- **GAAP revenue by quarter:** $4.7B → $11.6B → $17.0B in 2026 (QoQ +132%, +144%, +47%).
- **IPO:** Nasdaq "ANT", priced at $83 on 2026-11-18. Proceeds of $91.6B to Anthropic plus a $26.0B private placement. Implied market capitalisation of about $1.1T (my arithmetic on Class A+N shares).
- **Compute commitments:** about $900.9B in aggregate, of which $70.7B is due in the 12 months after 2026-09-30.
- **Operating result:** operating income of −$567M in Q3 2026, after +$974M in Q2.
- **New models drive revenue:** "model versions released in the six months ended September 30, 2026 accounted for over 80% of our revenue" for Q3 2026.
- **Seasonality:** the prospectus names "lower usage around holiday and vacation periods" and says revenue "may ... increase or decline" with "the timing and cadence of our model and product releases".

**Implications:**
1. **Pressure to ship is the strongest it has ever been, and it is now public-market pressure.**
   - About 80% of revenue comes from models less than six months old. Without fresh releases, the revenue base ages fast. A six-month gap would put most revenue on "old" models.
   - Quarterly reporting now starts. The first 10-K or 10-Q cycles (Q4 2026 results, likely Feb to Mar 2027, date UNKNOWN) will expose any slowdown in run-rate growth. Growth is already slowing: the Q3 QoQ was +47% against +144% in Q2.
   - Fixed compute obligations of about $70B over 12 months need usage to fill them. Releases are the demonstrated lever for usage.
2. **Counter-pressure is explicit and self-imposed.**
   - The general-release pause, the pretraining delay, the RSO approval for "each substantially more powerful training run or deployment", and the "next Opus" AI-research blocks all slow things down.
   - The prospectus itself says "Any decision to delay or restrict a release could adversely affect our competitive position". The company is pricing this tension in openly.
   - Dario: "A six-week delay is very substantial ... in a race where US frontier AI companies are rarely more than a few months apart".
3. **Competition.** In `competitor_releases.csv`, 2026 H2 has OpenAI 8, Google DeepMind 8, Meta 8, DeepSeek 5 and xAI 3 releases, against Anthropic 8 rows. This is the most crowded half-year in the file. Combined with (1), competitor launches are likely to raise the pressure to ship something in 2027 H1. The release vehicles are lower-risk models (Sonnet/Haiku/Fable tiers, or models from existing bases with the new safeguards), not the frontier tier. This is a hypothesis; the repo's competitor hazard term was tested and excluded historically (γ slightly negative).
4. **Net (INFERENCE):** Expect 2027 cadence to be **bimodal by tier**.
   - Non-frontier and derivative releases continue at roughly the 2026 pace once the pause lifts. The commercial incentive is overwhelming.
   - The next *frontier* step (Model 7 class, "next Opus") waits on safety gates with no public date.
   - The January-pretrained generation is unlikely before Q3 2027.
   - The money is in place, so the risk to cadence is gating, not capital or compute.

---

## Verification

- **Rows backed by a source I opened:** 120 of 120.
- **Grade A rows (Anthropic, cloud or chip-vendor first party, SEC EDGAR):** 113 of 120 (94%), across compute_events (23 of 26), funding_and_revenue (53 of 53) and training_timeline (37 of 41).
- **Grade B rows:** 7, from METR and Epoch.
- **Status fields:** Several `observed_status` cells in compute_events rely on Epoch's satellite estimates (B), even on A-graded rows.
- **Derived values:** These are labelled DERIVED: the $71B run-rate on Sep 30, the 2025 headcount and the market capitalisation.

**Not verified:**
- Opus 4.1's cutoff.
- The Project Rainier first-announcement date.
- The x.ai pages (blocked by policy).
- The OpenAI deal status in 2H 2026.
- The Abilene expansion cancellation (headline only).
- Whether Amazon's "nearly 1 GW by end-2026" and Google's ">1 GW in 2026" were met.
