# data_crunch: a quantitative 2027 outlook, new diagnostics, proposed experiments

Agent: data crunch, 2026-12-21. Offline analysis of data already in the repo. Nothing was fetched, so there are no fetch times and no blocked sources. Nothing outside this folder was written. Running the engine in-process leaves ignored `__pycache__` files under `forecast/engine` and `forecast/tools`, as any run does.

| File | What it is |
|---|---|
| `outlook.md` | The 2027 outlook: model numbers, simulation, overlay, scenarios, caveats, reproduce commands |
| `diagnostics.md` | D1–D8 with my reading. Full tables in `diagnostics_tables.md`, numbers in `diagnostics_results.json` |
| `proposed_experiments.md` | Seven pre-registered experiments, ranked, plus a protocol gap for Jacob |
| `outlook_2027.py`, `diagnostics.py` | The code; read-only on the repo |
| `outlook_results*.json`, `outlook_tables*.md` | Outputs for two Monte Carlo seeds (12345, 777) |

Reproduce from `forecast/`: `python3 research/2027/data_crunch/outlook_2027.py --paths 20000` (~75 s) and `python3 research/2027/data_crunch/diagnostics.py` (~2 min).

## The ten findings that matter most for forecasting 2027 releases

1. **FACT (model output; INFERENCE in the reading).** At origin 2026-12-21 the unchanged model (v3e) gives the next release a median of 2027-01-14 for Opus (21.5% by Dec 31; 14.7% with the pause overlay), 2027-02-02 for Sonnet, 2027-02-08/09 for Fable and Mythos, and 2027-07-09 for Haiku (6% chance of no Haiku in 2027). Polymarket had Opus by Dec 31 at 68.5% (`data/raw/markets_2026-12-20.csv`), a gap of 47 points, the largest on record (D2b).
2. **Model plus simulation (my assumptions, stated in outlook.md).** 2027 counts are about 17 models on about 13 distinct release days (80% range 12–22 models and 10–16 days). By family: Opus 4.1, Sonnet 3.3, Fable 4.1, Mythos 4.5, Haiku 1.5. P(≥2 in 2027) is 96–98% for Opus, Sonnet, Fable and Mythos and 38% for Haiku. This is 2026's pace again (16 models on 13 days). The Opus overlay changes the year by less than 0.1 model.
3. **FACT (model parameter layer).** P(generation 6 debuts inside 2027) = 71% (54% by June 30). INFERENCE: the clock knows nothing of the January 2027 pretraining start. The sibling folder `../compute_and_business/README.md` (not verified by me) puts the first January-pretrained model at a P50 of mid-August 2027. Weight H2 more than the clock does.
4. **FACT (backtest, D2c).** Seven days before each of 22 past releases, the model put the release below its own lower quartile every time; its median was about 54 days late. From the day after the previous release it is calibrated (mean PIT 0.49). The late bias grows as a release approaches. That is the "below the market before releases" failure, and it appears in every backtest period, not only in the forward log.
5. **FACT (D8).** The false-alarm floor (λ = 0.01 per family-day) binds for every signal class at every origin checked. It holds any sighting older than about a week to a likelihood ratio of 1.4–3.6, and to ×1.2–1.9 after tempering. The cap of 5 binds only for sightings 1–3 days old. → E14, E15, E16.
6. **FACT (D7).** Same-family gaps kept shrinking after the model's 2025-06-01 change point: −0.31 log-units a year on 15 gaps (80% interval −0.61 to −0.16). Opus carries most of it; Sonnet is flat. The model holds the level flat. Scenario S3, where the trend continues, adds about 2 models to 2027. → E17.
7. **FACT (D5b).** All four Haiku releases since Claude 3 came 9–16 days after a Sonnet release. Four of nine Sonnet releases were followed by a Haiku within 21 days, against a 0.07 base rate. INFERENCE: the next Haiku is most likely 1–3 weeks after Sonnet 5.6, not on its own cadence median. → E20.
8. **FACT (D4).** A new generation rolls through the lineup over 3–6 months (gen 5: Mythos at debut, Fable +63 d, Sonnet +84, Opus +108, Haiku +183). +0.1 steps come faster (median 74 d since 2025) than +0.5 or new-generation steps (90–133 d). Fable and Mythos have shipped together 3 times out of 3; Haiku has never shared a day with another family.
9. **FACT (D3).** The first grade A/B signal leads a release by a median of 14 days (IQR 7–34; 91% within 75 d). Grade predicts existence, not timing (median leads A 12, B 9.5, C 8 d). The open Sonnet 5.6 grade-A client string (17 d old) and the Opus 5.6 A/B routing reports (28 d) are in the upper tail of resolved leads but not outside it. Fable 5.2's leads were 20–27 days.
10. **INFERENCE (outlook caveat 1, D5).** "P(≥1 release in each 2027 quarter) ≈ 99%" is an artifact of independent family clocks. Anthropic had empty quarters in 2023 Q2 and 2024 Q3 (FACT), and the announced pause is a common shock the model cannot represent. A multiplier overlay cannot remove a release, only delay it. A long pause would need a stopped-clock form.

## Data-quality caveats

- The forward record is one release day (Fable/Mythos 5.2) and five blocks. The horizon calibration in D1 is a pattern, not a measurement.
- The backtest uses v3c (`output/final_*.pkl`), not v3e. The v3d and v3e changes were neutral to slightly better (README), so the direction of D2c and D2d should hold.
- Event-view rows made N days before a release condition on the outcome (README, Known weaknesses). D2c's sign is robust: 22 of 22 below 0.25 is far from the roughly 5–6 a calibrated model would give. The exact size is not.
- Signal leads are hindsight-collected for 2023–25. Detection is overstated and false alarms understated. E14's value (8 false rows in 2026) is a lower bound for the soft class, because missed dated calls are not counted (E10).
- The release table marks Mythos Preview (2026-04-07, "version 4.9") as generation 5, while `engine/params.py` dates gen 5 from Fable 5 (2026-06-09). The generation clock is insensitive to the choice (75.1% against 75.5% by end-2027), but the two files disagree.
- The simulation does not refit after simulated releases, and it treats the families as independent apart from the shared-clock variant (outlook.md).

## Could not reach

Nothing was attempted online. No source was blocked.

## Proposals

- **New data rows:** none. Every number came from existing files.
- **New signal type, or rather a model link:** "Sonnet release → Haiku window" as a hazard term (E20), not a sighting class.
- **Experiments:** E16 (existence term with shrinkage, k = 3, which reopens E2 on its own stated condition), E14 (false-alarm floor 0.006), E20 (Haiku follows Sonnet), E15 (infra class untempered), and three cadence-side ideas (E19, E17, E18) that rule 1 structurally cannot evaluate, because the tuning period has no Fable/Mythos and no post-change-point gap. Raise that gap with Jacob (rule 9). Details and commands are in `proposed_experiments.md`.
- **Testable hypotheses with a mechanism:** (a) if Opus 5.6 ships by 2027-01-15, D2b becomes a second forward case of the model sitting far below the market before a release; if not, it is the first forward case against the market. Write a post-mortem either way. (b) The next Haiku ships 7–21 days after the next Sonnet (E20's mechanism; checkable in 2027). (c) The first gen-6 release lands in H2 2027 rather than H1 (pretraining start in January).
