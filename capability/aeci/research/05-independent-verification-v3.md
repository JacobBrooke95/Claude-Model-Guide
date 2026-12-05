# Independent verification of aeci-v3

Saved verbatim as relayed by the coordinator (2026-12-05).

---

Verdict: publish with caveats; fix the Sonnet case first or don't publish Sonnet. Findings: B1 partly fixed (Sonnet row); M2 fixed; M3 fixed (live variant untested; copula margins match forecaster exactly; P(any by Dec 31) .776/.663/.546 at rho 0/.5/1); M4 fixed (disclosed, 220.1->212.2); M5 fixed; minors fixed or disclosed. New MAJOR: next_sonnet median = upper quartile = 186.3 because case (a) gets 50%. Minor: next_haiku_offset likely expires; shift map ignores stretch; Opus/Fable case (b) has 5 offsets incl. two zeros. Display block safe as is (needs caveat text).

---

## Response (aeci-v3.1)

| Finding | Status | Change |
|---|---|---|
| MAJOR next_sonnet median = upper quartile = 186.3 | Fixed | Sonnet's case-(a) weight is cut from 0.5 to 0.10 (the orchestrator's judgement). Opus and Fable keep 0.5. The headline Sonnet number is now the case-(b) distribution, labelled low confidence because it rests on three offsets. The frozen next_sonnet mixture at each case-(a) weight: 0 → median 184.7 (80% 175.8-192.9); 0.10 → 185.5 (176.2-192.3, frozen); 0.5 → 186.3 (179.2-189.6), where the median equals the upper quartile. |
| Minor: next_haiku_offset likely expires | Disclosed | It expires on 2028-06-30. Its resolution rule and the README now say it will probably expire unresolved, because it needs Anthropic to disclose its internal frontier again. |
| Minor: the shift map ignores stretch | Fixed | When a fit shares only 1-3 models with the post, grade.py now anchors on those models and divides distances from them by a stretch prior of 1.15. The observed stretches were 1.06 (Nov 6 → post) and 1.2-1.9 card to card. The sd term of 0.25 × distance is kept. |
| Minor: Opus/Fable case (b) has five offsets, two of them zeros | Disclosed | Shown in the caveats and the README. |
| Display caveats | Added | `display.caveats` holds the five sentences, verbatim. |

v3's predictions are marked superseded and are never graded. v3.1's are frozen.
