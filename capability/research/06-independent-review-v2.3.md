# Independent review of cap-v2.3

Saved verbatim as relayed by the coordinator (2026-12-06). The response follows the review.

Verdict: merge after fixes, no blocker. The review confirms that the frozen records are intact, the pre-registration is credible, the bridge is reproduced with sensitivity checks that hold (the Nov model maps to 175.3–178.5 public ECI across windows and forms; the 24-month window beats all-history in a real-time test, RMSE 2.32 vs 2.75), the CRPS is recomputed (A 1.254, B 1.269, P 1.117), grading is correct on a simulated Opus 5.6, `--check` is read-only, and the page is clean.

---

MAJOR 1. The Model 4 control was removed, which is a regression. Replacing Model 4's data is justified, since its information is now in aeci-v3.1's internal frontier. But the owner explicitly asked for an add/remove control, and the internal evidence is now always on. The with/without comparison survives only as a 6-row table with 3 dates. Leftovers remain: `model4: null` in the page script, and `history.internal_model` / `trend.aeci_nov6_*` in the JSON. Fix: restore the control as "Internal models: in / out", switching P against A alone, with full "without" series (quarterly frontier bands, families, next-model cards); remove the dead code and data.

MAJOR 2. The selection result is presented as if it validated the internal-model channel. But fold-B on the 14 folds had no case (a), the 50% "Nov model ships at 186.3" that carries the live forecast, and it used the post's after-the-fact scale and today's Epoch fit. So the test checks aeci-v3.1's trend through the bridge, not the internal evidence. Yet README item 3 lists the CRPS result under "How the internal models enter", the next-model cards label B "with internal models" with "How tested: … inside the backtested range", and the page says "tested bridge". Fix: state next to each that fold-B had no case (a) and is optimistic; reword "How tested" for the P families; change "tested bridge" to "leave-one-out-checked in range, extrapolated above 179.4".

MINOR 1. The reconciliation is partly circular: P is half B and uses the same bridge, so "Consistent: yes" is close to guaranteed. Say so in the panel, the README and the CHANGELOG.

MINOR 2. The intervals look too wide: on the 14 folds, 80% coverage is 14/14 for A, B and P, P's 50% coverage is 0.86, and frontier 80% coverage is 1.00 at every horizon. Disclose it.

MINOR 3. supersessions.json says `run.py --check` catches edits to frozen files. A frozen file was edited and `--check` still said OK; only the test and grade.py catch it. Add the sha256 check to check().

MINOR 4. Running capability/tests and capability/aeci/tests together gives 4 failures (both import a module named `grade`; there were 2 failures before this change). Each passes alone. Use distinct module names.

MINOR 5 (optional). Of next-Opus 173.9→175.6, +0.8 is the re-run of the old method today (A alone 174.7). Split the two in the headline table.

MINOR 6 (optional). The AECI view keeps a "2024–2030" title and range button, but its axis ends in 2027.

END REVIEW
