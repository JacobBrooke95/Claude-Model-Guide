# Proposed experiments (not run; nothing in `engine/` changed)

Written 2026-12-21 by the data-crunch agent, for the orchestrator. Each entry follows the backlog and log format of `EXPERIMENTS.md`: a hypothesis, a mechanism stated before any run, **one** pre-declared value with a reason that is not a score, a Config flag that defaults to off, the layer, the command and the pass rule. Numbers E14–E20 are provisional; the orchestrator assigns the real ones. None of these was run, and `tools/experiment.py` was not called.

Ranked by expected value: the chance of passing the protocol times the size of the problem fixed. "Targets the known failure" means the model sitting far below the market before releases (Fable 5.2 never above 49% with seven A/B rows; two-block market Brier 0.046 against the model's 0.094).

| Rank | Entry | Layer | Targets known failure | Code | Can pass the current protocol? |
|---|---|---|---|---|---|
| 1 | E16 Existence term with shrinkage (reopens E2 on its own stated condition) | signal | yes | ~8 lines | yes |
| 2 | E14 False-alarm floor from the 2026 record (0.01 → 0.006) | signal | yes | ~4 lines | yes |
| 3 | E20 Haiku follows Sonnet (a sharper E9) | cadence/calendar | Haiku hole | ~30 lines | yes (the tuning period contains Haiku 3.5) |
| 4 | E15 No tempering for the infra class | signal | yes | ~8 lines | yes |
| 5 | E19 EWMA pool for Fable and Mythos | pool | yes (Fable/Mythos) | ~4 lines | **no**: rule 1 cannot see it; needs a ruling from Jacob |
| 6 | E17 Second slope after the change point | cadence | regime bias | ~30 lines | **no**: rule 1 cannot see it; needs a ruling |
| 7 | E18 One cadence clock for Fable and Mythos | cadence | indirectly | ~20 lines | **no**: rule 1 cannot see it; needs a ruling |

**A protocol gap to raise with Jacob (rule 9; not proposed as a change here).** Rule 1 selects cadence and pool changes on the tuning period (2024-06 → 2025-06). That period has no Fable or Mythos release and no gap that starts after the 2025-06-01 change point. Any cadence-side change aimed at the families or the regime where the model fails most (Fable/Mythos holdout 30-day Brier 0.21; D2c, D7) is therefore identical to the base model on tuning and fails rule 1 with "no improvement", whatever it does elsewhere. E17–E19 are written so they can be run as soon as Jacob decides how such changes are to be judged. One option, for him to decide: treat them like rule 4 (holdout selection with margin 0.004, more blocks better than worse, provisional adoption that reverts after two forward blocks).

**Interactions.** E16, E14 and E15 all give signals more weight. Run them one at a time in rank order. If one is adopted, re-read the next one's mechanism before running it, as E2 → E4 did; do not stack them without a new pre-registration.

---

### E16. Existence term with case-count shrinkage — `needs code` (reopens E2)

- **Relation to the log.** E2 (`sig_exist`) was rejected on 2026-11-13. It passed selection (holdout all-family 30-day −0.0079, 6 blocks better, 4 worse) and every holdout and forward check, but failed tuning 90-day no-harm (+0.0207). The term fired at a 2024-07-15 origin on the never-shipped "Claude 3.5 Opus" first-party line, with q = 0.64 computed from **one** resolved case. E2's log says how to reopen it: "a q that is shrunk toward zero until a stated number of cases has resolved, the number fixed for a reason other than this result." This entry is exactly that, and nothing else about E2 changes.
- **Hypothesis.** E2's existence component helps where many mapped sightings have resolved (2026). Shrinking q by n/(n + k) keeps that gain and removes the harm where q rests on one or two cases.
- **Mechanism (before running).** q is an estimated hit rate. With n resolved cases, the Laplace estimate (hits + 0.5)/(n + 1) is overconfident at n = 1, because it cannot tell "this rule works" from "one lucky case". Shrinking toward zero (no existence effect) by n/(n + k) gives the term weight only in proportion to the evidence behind it. Diagnostics D3b support the premise: 91% of the 22 releases had their first A/B signal within 75 days.
- **Pre-declared value.** k = 3. Reason: it is the shrinkage weight the signal layer already uses for each class's lead-time mean and variance (`SignalModel.__init__`, `k = 3.0`). It is not chosen from any score. At n = 1, q is cut to a quarter (0.64 → 0.16 in the 2024-07-15 case, where `SignalModel.existence` returns hits 1, n 1). With the 21–23 cases resolved by late 2026 (n = 21 at the 2026-11-08 Fable origin, 23 at 2026-12-21), q keeps about 0.88 of its value (0.75 → 0.66 for Fable on 11-08).
- **Config flag.** `sig_exist_k: float = 0.0` (0 = E2 exactly as rejected). The variant runs with `sig_exist=True` and `sig_exist_k=3`. Code: in `SignalModel.existence`, multiply q by `n / (n + k)` when k > 0; pass `k` from Config through `forecast()`. About 8 lines.
- **Layer.** `--layer signal`.
- **Test.** `python3 tools/experiment.py --name E16-exist-shrunk --set sig_exist=True --set sig_exist_k=3 --layer signal`
- **Pass rule.** Protocol rule 4 (holdout all-family 30-day Brier better by ≥ 0.004, more blocks better than worse), with rules 2 and 5 as printed (including tuning 90-day no worse than +0.005). Adoption is provisional and reverts if the forward score is worse after two more resolved blocks.
- **Stated before looking.** The selection gain may shrink below 0.004, because 2025 origins also have small n. If so the entry fails, and no other k is tried.

### E14. False-alarm floor from the 2026 record — `needs code`

- **Relation to the log.** Not tried. E0 (cap 5 → 3) and E4 (lead-time sd floor) were different knobs. E0's log says "do not retry a lower cap without new false-alarm data"; this entry changes the false-alarm **floor**, not the cap. Diagnostics D8 shows the cap rarely binds and the floor always does.
- **Hypothesis.** The floor λ ≥ 0.01 per family-day, set a priori, is several times the false-alarm rate in the 2026 record. Because it dominates q × lead density for any sighting older than about a week, it holds every aged sighting to a likelihood ratio of about 1.4–3.6. That is why seven A/B rows never moved Fable 5.2 past 49%.
- **Mechanism (before running).** In `L = q·d(τ − s) + λ`, λ is the background rate of misleading sightings. An inflated λ treats each real sighting as mostly noise, so the ratio against the far future cannot grow. The floor was justified as "a misleading sighting of each class roughly every hundred days per family". The 2026 record, which has been logged prospectively since 2026-11-10 and was researched more carefully before that than 2023–25, shows fewer.
- **Pre-declared value.** 0.006. Reason: the **all-class** false-alarm count for 2026 in `data/signals.csv`. There are 8 `FALSE:` rows first seen 2026-01-01 → 2026-12-21 (s086, s087, s088, s091, s092, s093, s094, s095, including three with family "unknown"). Over 355 days × 4 family groups = 1,420 family-days, (8 + 0.5)/1420 = 0.0060. Using the all-class rate as a per-class floor stays conservative (it is about 4 times the per-class average). This count was read before the entry was written. No score was computed.
- **Config flag.** `sig_lambda_floor: float = 0.01` (the current value). Pass it to `SignalModel(lambda_floor=...)` in `forecast()`. About 4 lines.
- **Layer.** `--layer signal`.
- **Test.** `python3 tools/experiment.py --name E14-lambda-floor --set sig_lambda_floor=0.006 --layer signal`
- **Pass rule.** Rule 4, with rules 2 and 5 as printed; provisional adoption.
- **Risks to state.** The false rows exclude missed dated calls (E10), so the true rate is higher than 0.006 for the soft class. A lower floor also amplifies the 2026 false A-grade client rows (`sonnet-4-8`, Numbat), so the holdout could get worse. That is what the test is for. If it fails, no other floor is tried without a prospective false-alarm count from `sweep_log.csv`.

### E20. Haiku follows Sonnet — `needs code` (sharper form of E9)

- **Relation to the log.** E9 (`needs code`) waits for a second lineup-wide refresh before writing a variant. This entry uses a narrower mechanism with four cases already on file (diagnostics D5b), so it is new data and a new mechanism, not E9 retried.
- **Hypothesis.** A Haiku release becomes much more likely in the 21 days after a Sonnet release.
- **Evidence (FACT, `anthropic_releases.csv`).** All four Haiku releases since Claude 3 came 9, 13, 16 and 9 days after a Sonnet release. Four of nine Sonnet releases were followed by a Haiku within 21 days, against 0.07 for an arbitrary 21-day window. Two of the four (Haiku 3, 3.5) were announced on the Sonnet's launch day and made available later.
- **Mechanism (before running).** Haiku is distilled from, or trained alongside, the same generation as the Sonnet. It ships when that work finishes, which is shortly after its Sonnet, not on its own renewal clock. Haiku's three long gaps (236–357 d) are the time between those Sonnet events, so the cadence model spreads its mass thinly where the data say it should be concentrated.
- **Pre-declared form, with no free value beyond the window.** At each origin, using releases before it only: p_follow = (k + 0.5)/(n + 1), where n is the number of Sonnet releases at least 21 days before the origin and k the number followed by a Haiku within 21 days. p_base is the share of days since 2024-03-04 with a Haiku release in the next 21 days. M = min(p_follow / p_base, 5), with 5 being the signal layer's existing cap. Haiku's day-hazard is multiplied by M on days 1–21 after each Sonnet release dated before the origin, applied in `forecast()` after the weekday/holiday step and before signals, the same way E13 was applied (`apply_hazard`, aggregates by survival ratio). The window is 21 days because the longest observed follow-up was 16 days plus one working week. It was not fitted.
- **Config flag.** `haiku_follow: bool = False`. About 30 lines.
- **Layer.** Cadence and calendar: protocol rules 1, 2 and 5. The tuning period contains Sonnet 3.5 (new) → Haiku 3.5 (13 days), so rule 1 can see it.
- **Test.** `python3 tools/experiment.py --name E20-haiku-follows-sonnet --set haiku_follow=True`
- **Pass rule.** Rule 1: tuning Opus/Sonnet/Haiku 30-day Brier better by ≥ 0.002. Rules 2 and 5 as printed.
- **Stated before looking.** The effect is confined to origins within 21 days of a Sonnet release, about 10% of origins. A 30-day gain of 0.002 averaged over three families may be out of reach even if the idea is right. In that case it fails as written, and the pattern goes to the weekly narrative, not into another window. Live today it changes nothing (last Sonnet 2026-09-28). It matters as soon as Sonnet 5.6 ships, and the 2027 outlook (outlook.md, caveat 3) shows how much it would move Haiku's dates.

### E15. No tempering for the infra class — `needs code`

- **Relation to the log.** `split_fp` (rejected 2026-11-01) gave first-party pages their own class with its own lead times and detection rate. This entry leaves the classes as they are and changes only how strongly the infra class's evidence is counted. E0 changed the cap.
- **Hypothesis.** The tempering ρ = 0.5 corrects for classes relaying the same source. That reason applies to the report, soft and client classes, which share TestingCatalog and X relays (D3: TestingCatalog supplies client, red-team and tipster rows). It does not apply to infra rows read straight from Anthropic's or a cloud provider's own surface (2 of 20 infra rows came via TestingCatalog). Halving infra's log-ratio throws away independent evidence.
- **Mechanism (before running).** Product-of-experts tempering is a correction for dependence. Applied to an independent class, it biases the posterior toward the cadence prior, which is the observed direction of error (D2c).
- **Pre-declared value.** ρ_infra = 0 (no tempering); all other classes keep 0.5. Reason: the value that follows from the stated independence, not a tuned one.
- **Config flag.** `rho_infra: float = -1.0` (negative = use `rho`, as now). In `SignalModel.likelihood`, use exponent `(1 - rho_c)` per class. About 8 lines.
- **Layer.** `--layer signal`.
- **Test.** `python3 tools/experiment.py --name E15-infra-untempered --set rho_infra=0 --layer signal`
- **Pass rule.** Rule 4, with rules 2 and 5 as printed; provisional adoption.
- **Risks to state.** The never-shipped "Claude 3.5 Opus" first-party line (2024-06-20, grade A, infra) gets full weight at tuning origins. That is the same row that sank E2, so a tuning no-harm failure is plausible. With the floor still binding (D8), the gain per sighting is at most √(raw ratio) more, about ×1.2–1.9.

### E19. EWMA pool for Fable and Mythos — `needs code` and a ruling

- **Relation to the log.** E5 (pool weight 0.3 → 0.5 for Opus/Sonnet/Haiku) was rejected; this entry keeps 0.3 and extends the same pool to two families that are not pooled at all. That is a different change, not another weight.
- **Hypothesis.** Fable and Mythos forecasts rest on 2–3 gaps each, shrunk toward slower families' level (cadence "median gap now" 96–100 d against observed 63–84 d). The EWMA, which `scripts/predict-releases.js` already computes for both (FACT: it returns Fable and Mythos rows), adapts to that faster.
- **Mechanism (before running).** The same forecast-combination argument that justified the v3 pool; the miss it targets is D2a (Fable median 22–36 days late in every snapshot).
- **Pre-declared value.** w_ewma = 0.3 for Fable and Mythos, the live weight. Nothing new is chosen.
- **Config flag.** `ewma_fm: bool = False`; add Fable and Mythos to the pooling loop and to the aggregates' member lists. About 4 lines.
- **Test.** `python3 tools/experiment.py --name E19-ewma-fable-mythos --set ewma_fm=True`
- **Pass rule.** Under the current rules it **cannot pass**: tuning is identical, so rule 1 reports no improvement. Run it only after Jacob rules on the gap described at the top. The table would still be informative on rule 2's Fable/Mythos holdout rows (8 blocks at 30 days).

### E17. A second slope after the change point — `needs code` and a ruling

- **Relation to the log.** The 27 stage-1 configs (including `linear` and `changepoint`) must not be re-tuned. This entry is not a choice among them. It adds data the tuning period never had (15 gaps after 2025-06-01) and a mechanism for it. The README lists "hard-coded structure" (the change point) as a known weakness.
- **Hypothesis.** Same-family gaps kept shrinking after 2025-06-01 (D7: −0.31 log-units a year, 80% interval −0.61 to −0.16). The flat level makes the model slow in exactly the regime it is now forecasting (holdout calibration intercept +0.74).
- **Mechanism (before running).** Release cadence is still adjusting as the lineup widens and training runs overlap. A level frozen at the change point lags that adjustment. Recency weighting (half-life 0.75 years) only partly compensates.
- **Pre-declared form.** Trend `changepoint2`: log-gap = μ_f + β₁·z₁ + β₂·z₂, with z₁ as now (years before 2025-06-01) and z₂ = (interval start − origin) in years for intervals starting after the break (0 before). β₂ gets the `linear` option's existing prior, N(0, 0.4). No value is chosen; β₂ is estimated at each origin.
- **Config flag.** `trend="changepoint2"` (a new option; the default stays `changepoint`). About 30 lines in `engine/cadence.py` (`_trend_z`, `CadenceData`, `log_post`, `CadencePosterior.pmf`).
- **Test.** `python3 tools/experiment.py --name E17-changepoint2 --set trend=changepoint2`
- **Pass rule.** It cannot pass rule 1 (no post-break gap before 2025-06-30), so it needs the ruling. Report rules 2 and 5 regardless.
- **Risk.** Fifteen gaps, and Opus carries most of the slope. A forecast that extrapolates acceleration can overshoot when a pause intervenes, as now. Outlook scenario S3 shows the size: about +2 models in 2027.

### E18. One cadence clock for Fable and Mythos — `needs code` and a ruling

- **Hypothesis.** Fable and Mythos enter the hierarchical fit as two families whose gaps are the same two numbers (84, 69) plus Mythos Preview's 63. That counts one release process twice, makes the family-level spread τ and the shared σ look more certain, and pulls μ₀ toward the Fable/Mythos level for every other family.
- **Mechanism (before running).** Duplicated observations in a partially pooled model inflate the evidence for the shared parameters. The engine's own aggregates already treat the two as one clock.
- **Pre-declared form.** In `CadenceData`, replace the two families with one `fable_mythos` family whose history is the union of their release days (2026-04-07, 06-09, 09-01, 11-09; gaps 63, 84, 69). Both Fable's and Mythos's pmfs are read from it. No free value.
- **Config flag.** `fm_one_clock: bool = False`. About 20 lines.
- **Test.** `python3 tools/experiment.py --name E18-fm-one-clock --set fm_one_clock=True`
- **Pass rule.** It cannot pass rule 1 (no Fable or Mythos before 2026-04), so it needs the ruling. It does touch Opus/Sonnet/Haiku in the holdout through μ₀, so rule 2's rows are the main readout.

---

### Considered and not proposed

- **Raising the cap (5 → 10).** D8 shows the cap binds only for sightings 1–3 days old. Alone it would change almost nothing. Revisit only if E14 is adopted, because then the cap will bind more often.
- **A month-of-year or recency-weighted weekday profile.** D6 finds no month effect (p = 0.59) and only a soft weekday shift (Tuesday 6/13 in 2026). Effect on 7- and 30-day Brier would be under chain noise (0.002).
- **Any new pool weight, half-life or stage-1 config.** These are rejected classes (E5; probability of backtest overfitting 0.83).
- **A market blend.** Forward-only (rule 7), and it is E1, which is `tracking`.
- **A first-party hold class.** E12 is `closed` by Jacob's choice (overlays instead).
