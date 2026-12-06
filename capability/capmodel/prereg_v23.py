"""cap-v2.3 pre-registration (written and committed before any cap-v2.3 comparison was run).

report.py prints this text verbatim into METHODS.md, section 16.1. Do not edit it after the
comparison: changes to the rule after seeing results would make the selection a fit. If the
rule must change, add a dated amendment below the original and say why.
"""

PREREGISTERED_ON = "2026-12-06"

PREREGISTRATION = """\
Written on 2026-12-06, before any cap-v2.3 comparison was run, and committed on its own.

**1. The bridge (AECI on the post's fit -> public ECI).**

- Form, chosen before looking at residuals: a straight line, public ECI = a + b x AECI_post, by ordinary least squares, ECI regressed on AECI (ECI is the quantity predicted, so it is the response).
- Sample: released Claude models that have both a value in Anthropic's 2026-12-04 post and an Epoch public ECI, with a public release date in the 24 months before the origin; at least 5 models, or the bridge is undefined at that origin. Today that window holds exactly the 13 models aeci-v3.1's public-ECI mapping uses (3.7 Sonnet to Fable 5.2), so the two directions rest on the same models.
- Why a straight line: the bridge must extrapolate about 7 AECI points above its highest observation (186.3 against Fable 5.2's 179.4), and the least flexible form extrapolates least wildly; aeci-v3.1 compared linear, linear-plus-time and quadratic by leave-one-out on the same window (in the other direction) and linear won; the internal models are contemporaneous with the top of the fit, so a time term adds nothing for them. Known shape, stated in advance: the two scales agree near Opus 4.6 and part at the top (Opus 5.5: 177.4 AECI_post vs 168.5 public; Fable 5.2: 179.4 vs 173.4), so the slope will be well below 1.
- Error: predictive Student-t with n-2 degrees of freedom, coefficient uncertainty included, and the residual scale set to the larger of the in-sample residual sd and the leave-one-out RMSE.
- Reported whatever they show: n, in-sample RMSE, leave-one-out RMSE, the largest residual and its model. A hinge at 160 (the site's own convention for the Nov 6 -> post map) and an all-history straight line are reported as sensitivity only; they are not candidates.

**2. How the internal-model evidence enters.**

- cap-v2.3 consumes aeci-v3.1's published next-release distributions (output/aeci_forecast.json, next_release.<family>.mixture: case (a) the November internal model ships at 186.3, case (b) another checkpoint) and pushes them through the bridge. It does not re-model release timing or lags: aeci-v3.1 already does that, was reviewed twice, and re-implementing it here would mix two fits of the same thing.
- Release dates stay the release forecaster's, as in cap-v2.2 and aeci-v3.1.
- The three internal models are never added to the public frontier series: Epoch has not scored them, and the public frontier is about released models.
- The long-range trend, the scenario weights and the under-prediction correction are not changed by the internal evidence (cap-v2.2's 'with Model 4' what-if found its trend channel the weakest piece of evidence; it is not carried forward).

**3. Candidates for the next Opus, Sonnet and Fable/Mythos public ECI.**

- A: cap-v2.2's trend method (predecessor + record-line gain, positive step), unchanged.
- B: aeci-v3.1's next-release mixture through the bridge.
- P: the equal-weight linear pool of A and B (each draw comes from A or B with probability 0.5).
- Haiku: A only, because aeci-v3.1 publishes no Haiku number.

**4. Selection rule.**

- Folds: every aeci-v3.1 next-release backtest fold (leads 1 and 3 months, release date given; capability/aeci/output/backtest_next_release.csv) whose target has an Epoch public ECI, for which cap-v2.2's method can be run at the same lead and the bridge can be fitted at the origin. aeci-v3.1 stores only each fold's median and 80% width, so B's fold distribution is a normal with that median and sd = width80 / 2.563, pushed through a bridge refitted on models released before the origin. All three candidates are scored on the same folds; no fold is dropped after the fact.
- Score: mean CRPS on public ECI, pooled over both leads.
- Default: P. A or B replaces P only if its paired CRPS difference against P (bootstrap over target models, so a model's 1- and 3-month folds are resampled together; 4000 draws) has a 90% interval entirely below zero. If both qualify, the one with the lower mean CRPS.
- Reported whatever the outcome: CRPS, RMSE, bias and 50/80/95% coverage for A, B, P and the two-line rule (previous model + trailing-12-month Anthropic record slope x elapsed time) on these folds, and cap-v2.2 vs two-line vs cap-v2.3 on every cap-v2.2 release fold at 0, 3, 6 and 12 months.

**5. What will be said about what cannot be tested.**

- The internal models were published on 2026-12-04, after every fold origin, so in real time they have no backtest at all. Treating their values as known at their internal dates, they touch only folds whose origin is on or after 2026-08-07.
- Their effect on the published numbers is therefore a disclosed judgement, shown as a with/without sensitivity table (A alone = without the internal evidence).
"""
