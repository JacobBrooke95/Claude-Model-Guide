"""cap-v2.5 pre-registration (written and committed before any cap-v2.5 output or fold comparison was run).

report.py prints this text verbatim into METHODS.md, section 17.1. Do not edit it after the comparison. If a rule
must change, add a dated amendment below the original and say why.
"""

PREREGISTERED_ON = "2026-12-24"

PREREGISTRATION = """\
Written on 2026-12-24, before any cap-v2.5 forecast or fold comparison was run, and committed on its own.

**What was already known.** cap-v2.4's published output: P(next below predecessor) 11.8% for Opus (trend half A 7.3%, bridged half B 16.0%), slowdown share 62% in calendar 2027, and the end-2026 frontier prediction starting at 171.1 against a frozen record of 174.70. Rough arithmetic on those published numbers suggests change 1 brings Opus under the test's 10%, so passing that test is not evidence for the change. The two graded outcomes (Opus -0.9, Sonnet -5.2) are not used anywhere below.

**1. The bridged half learns the predecessor's public ECI.**

- The gap: A builds the next model as predecessor + a positive latent step + measurement noise, because no within-family step in the record is negative. B (aeci-v3.2's next-release distribution through the bridge) is never told the predecessor's public ECI, so the two halves of the pool rest on different assumptions about the same event.
- The change: condition B on the event A already assumes, that the next model's true ability is above its predecessor's, given what Epoch has observed. By Bayes, with y the next model's published ECI: p(y | order, predecessor) is proportional to p_B(y) x P(ability_next > ability_prev | y, predecessor).
- The uncertainty: ability_prev is a draw from Epoch's posterior for the predecessor. ability_next is y plus normal noise with the sd that A already uses for a new score (`LevelProcess.meas_sd`, the mean posterior sd of the last five record-setters at the origin). The two errors are treated as independent. Epoch's errors are positively correlated across models, so this makes the condition weaker, not stronger.
- How: draw y from B, draw the two abilities, keep y if the order holds, resample the kept draws to full size. Scores below the predecessor stay possible. There is no cut-off, no free parameter and no target.
- Where: every family that has a B half (Opus, Sonnet, Fable/Mythos), live and in every backtest fold. The predecessor is the family's last release with a public ECI before the origin; with none, B is unchanged. Haiku has no B half. A, the bridge, the pool weight (0.5) and aeci-v3.2 are unchanged.
- Considered and not chosen: carrying over the predecessor's own bridge residual (public ECI minus bridged AECI). It needs the predecessor's AECI on the post's scale, which Sonnet 5.6 does not have and Opus 5.6 has only for an early version, so it cannot be applied the same way to every family. The correlation of successive within-family residuals is reported as a diagnostic, not used.

**How change 1 is judged.**

- Folds: exactly cap-v2.3's shared next-release folds (section 16.1, rule 4), same origins, leads and seeds. Old (B, P) and new (B', P') are scored on the same draws: B' is resampled from B and P' uses P's own A/B choices, so differences are not simulation noise.
- Reported whatever they show: CRPS, 50/80/95% coverage and bias for A, B, B', P, P'; and paired CRPS differences P' - P and B' - B with 90% intervals (bootstrap over target models, 4000 draws).
- 'Clearly hurts' means the 90% interval of P' - P lies entirely above zero. Then the recommendation is against the change. 'Helps' means it lies entirely below zero. Anything else is 'no detectable difference', and the change rests on consistency between the halves, not on the backtest.
- cap-v2.3's selection rule is re-applied to A, B' and P' and followed.
- The regression test keeps its 10% limit for every family. If a family is still above it, that is reported and left failing.

**2. The slowdown check.**

- The scenario's definition says the multiplier falls 'within a year' of the issue date, so its phase-in completes 12 months after issue. The pace is therefore measured over the first full year after that: months 12 to 24 from the issue date. Reversion's phase-in is six months, so its own window is months 6 to 18 (reported; no test limit).
- The measure is otherwise the old one: share of slowdown paths whose record-line gain over that year is below the path's own pre-break pace. The limit stays 70%. Only these two windows are computed; if the slowdown share is not above 70%, the test stays failing.

**4. The issued frontier predictions.**

- The rule grades max(R, V): R is the record frozen at issue, V the largest first-published ECI among Claude releases dated after issue and on or before the target date (nothing if there are none). The issued prediction becomes the distribution of that quantity: the same draws of release dates, next models and later record-setters as the frontier path, with R fixed at its frozen value instead of drawn from Epoch's posterior.
- Order of operations: the horizon's calibration factor is applied as for the path, then every quantile is floored at R. A quantile of max(R, V) cannot be below R, so this follows from the rule. The chance that nothing beats R is published with the prediction as a point mass.
- The frontier path on the page keeps the current-scale uncertainty of the standing record and is labelled as such. No existing frozen prediction, rule or number changes.
- Checks: no quantile below R; every quantile at the target date equals the quantile recomputed from the draws; the point mass equals the share of paths in which nothing beats R.
- The next-model predictions are checked for the same mismatch: their rule has no frozen component, and the outcome is written down whatever it is.

**Attribution.** Changes are reported in this order: new inputs and date with v2.4's method, then change 1, then change 4. Seeds, priors, scenario weights and the correction are unchanged.
"""
