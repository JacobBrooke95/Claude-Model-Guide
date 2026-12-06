# Capability forecast: changes

## cap-v2.3, 2026-12-06 (approved by the owner the same day)

One capability forecast, two views: public ECI (cap-v2.3, default) and AECI (aeci-v3.1, Dec 4 post fit).

**Structure**

- cap-v2.2's AECI own-card layer and its Nov 6 mapping are superseded by aeci-v3.1. cap-v2.3 forecasts no AECI; it reads `aeci/output/aeci_forecast.json` as an input. aeci-v3.1 stays its own module with its own grading.
- New: a pre-registered bridge from AECI on the post's fit to public ECI (`capmodel/bridge.py`), and an internal-evidence layer (`capmodel/v23.py`) that pushes aeci-v3.1's next-release distributions through it. The pre-registration was committed on its own before any comparison (`capmodel/prereg_v23.py`, commit "pre-register the bridge form and the selection rule").
- Removed: the 'with Model 4' what-if (`capmodel/variant.py`). Its level and next-release channels are replaced by the bridged aeci-v3.1 distributions; its trend channel is not carried forward.
- The public-ECI trend engine (level process, scenarios, weights, correction, benchmarks) is unchanged and re-run on 2026-12-06.

**Records**

- cap-v2.2's output is archived unedited at `history/capability_forecast_v2.2_superseded.json`; its frozen predictions file is unedited.
- `history/supersessions.json` (append-only) marks cap-v2.2's four own-card AECI predictions as superseded by aeci-v3.1. They are still graded under their original rule, recorded as `graded_as` cap-v2.2 with `superseded_by` aeci-v3.1. cap-v2.2's public-ECI and HLE predictions are not superseded and stay graded as cap-v2.2.
- New frozen predictions: `history/predictions_2026-12-06_cap-v2.3.json` (next-release public ECI per family, HLE, and Anthropic's released frontier at 2026-12-31 and 2027-12-31).
- `grade.py`: `graded_as`, `superseded_by` and `target_date` columns; frontier predictions; checks the frozen file's hash before grading a supersession. `scorecard.csv` had no rows, so its header changed without loss.

**Numbers (public ECI, median and 80%)**

| | cap-v2.2 | cap-v2.3 |
|---|---|---|
| Next Opus | 173.9 (169.9-181.1) | 175.6 (171.1-181.0) |
| Next Sonnet | 173.1 (168.5-182.3) | 174.1 (168.5-181.8) |
| Next Haiku | 175.2 (165.3-198.7) | 175.6 (165.6-200.3) |
| Next Fable/Mythos | 178.4 (174.1-186.4) | 177.6 (173.7-184.7) |
| Anthropic frontier, end-2026 | 174.7 (171.7-178.4) | 175.6 (171.9-180.1) |
| Anthropic frontier, end-2027 | 194.7 (184.1-215.2) | 195.2 (184.5-215.6) |
| Anthropic frontier, end-2030 | 245.9 (212.1-370.6) | 246.8 (212.1-373.4) |

The "cap-v2.2's own-card AECI medians look 5-8 points low" notes are gone from the outputs and pages: the own-card layer that caused them is superseded, and on public ECI the November internal model bridges to about 176.4, inside cap-v2.2's and cap-v2.3's next-Opus intervals.

**Untested**

The internal models were published on 2026-12-04, after every backtest origin; their effect on the numbers above (next Opus +0.9, Sonnet +1.2, Fable/Mythos -0.9, frontier end-2026 +0.7 against the trend-only forecast) is a disclosed judgement (METHODS 16.6).
