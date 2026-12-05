# Adversarial review of aeci-v1 (round 1), 2026-12-05

**Not an independent review.** The brief asked for one independent reviewer spawned through
the Agent tool. That tool was not available to the worker that built this model (checked; only
messaging and remote-session tools were present, and a remote session cannot see this
unpushed worktree). The review below was run by the same worker as a scripted audit: every
claim was recomputed from the committed fold rows and output by
`review-scripts/review_v1_checks.py`, which does not reuse the pipeline's summary code. An
independent review should still be run before the site publishes the model (see the README).

Scope: code (`aecimodel/`), `output/aeci_forecast.json`, `output/backtest_folds.csv`,
`output/backtest_next_release.csv` at commit 8a4a275. Checked for leakage, cherry-picked
folds, overfit selection, unjustified intervals, scale mixing, claims beyond evidence.

## Blocker

**B1. The pre-registered calibration factor made the pre-registered primary metric worse and
produced absurd tails.** The 12-month coverage-target factor was k = 3.98 (the 80% coverage
of `ens` was 0.43 on 14 folds). Recomputed in-sample CRPS of the 12-month folds by k:
1.00: 7.55; 1.50: 7.26; 2.00: 7.21; 3.00: 7.39; 3.98: 7.71. The coverage target picked the
worst k in the grid by the model's own primary metric. Cause: the misses are one-sided (all
+9 to +20 from origins Apr-Dec 2025, the 2025-26 acceleration) and the ensemble is right-skewed,
so symmetric widening by 4x mostly stretches the upper tail: end-2027 internal 95% upper bound
315.7 and 80% band 195-278 on a scale that is an extrapolation above ~200. The split-half check
failed outright (k fitted on the first half 0.94-0.95; second-half 80% coverage with it 0.00).

## Major

**M1. Released values could exceed the internal frontier.** V = I(D-L) - O + e let the noise e
push a release above I; the gap fan's 95% lower bound was negative at every month (-0.8 to
-2.3), which is impossible by definition (released models are internal models).

**M2. The Opus/Fable offset pool included Opus 4.1 "(no thinking)"**, the only post row that is
explicitly not at best internal settings. Its offset (4.1) is a configuration artefact, not a
deliberately sub-frontier release.

**M3. The pause freeze skipped Sonnet.** The next Sonnet's median (186.9) came out above the
next Opus (186.1) with P(above the released frontier) 0.91. A Sonnet above 179.4 would itself
be a "new frontier model" in the 11-30 essay's sense, so the freeze applied to Opus and Fable
should apply to it too.

**M4. The logistic candidate does not test saturation.** Its ceiling may go to 600; live it is
convex (end-2027 median 231.7, above every trend model). "Saturating form loses" was therefore
not shown.

**M5. Released frontier: the structural model's cadence variant loses to the released-only
ensemble** at 6 and 12 months (12-month paired CRPS +1.6, interval excludes zero). The
pre-registered rule requires this in the headline; it was there, but the JSON offered no
released-only fan for comparison.

## Minor

- The pooled paired bootstrap uses a fixed 6-month block over the union of origins (per-horizon
  intervals use max(3, h) as pre-registered). Document.
- Next-release backtest: Sonnet offsets for 2025 targets include the ECI-mapped Sonnet 4, whose
  ECI regression is fitted on later models too (hindsight in the mapping, not in the target).
- Next-release structural vs two-line: at lead 1 the paired mean |error| difference is -0.16
  [-1.25, 0.90] (indistinguishable); at lead 3 -1.71 [-3.10, -0.31] (structural better).
- `regime` is 8.6% better than `ens` on the primary metric with an interval reaching zero:
  correctly not selected, but worth stating.

## Verified (no problem found)

- Fold rows recompute to the reported table (ens internal: RMSE 4.26/5.81/11.63, bias
  0.93/3.24/9.98, 80% coverage 0.78/0.75/0.43; 23/20/14 folds, 12/11/9 distinct targets).
- No target after the cut-off (latest 2026-12-01). Every model scored on the same folds.
- Origins use only models dated strictly before them (internal dates for I, public for R);
  stacking weights use only folds whose target date precedes the origin.
- No values from different fits are pooled; card values enter only through the tested maps.
- Selection followed the pre-registered rule (`ens` kept; no candidate qualified).
