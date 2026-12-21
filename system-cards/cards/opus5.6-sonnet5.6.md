# System Card: Claude Opus 5.6 & Claude Sonnet 5.6

Released 2026-12-21. 338 metric entries. [Source PDF](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf) · [Back to index](../README.md)

## Coding

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| FrontierCode 2.0 | xhigh effort, mean@5, safeguards on | overall score % (mean@5) | Claude Opus 5.6: 57.6%; Claude Sonnet 5.6: 52.1% | 8.4 FrontierCode 2.0 |
| FrontierCode 2.0 | low effort, mean@5, safeguards on | overall score % (mean@5) | Claude Sonnet 5.6: 42.1% | 8.4 FrontierCode 2.0 |
| Terminal-Bench 4.1 | max effort, Claude Code --bare, no internet, safeguards and fallbacks on, 66 tasks x10 trials | task success % | Claude Opus 5.6: 73.0% (±1.7 SE); Claude Sonnet 5.6: 67.9% (±1.8 SE) | 8.5 Terminal-Bench 4.1 |
| CursorBench 4.1 | effort: max | score % | Claude Opus 5.6: 63.9%; Claude Sonnet 5.6: 58.9% | 8.7 CursorBench 4.1 |
| CursorBench 4.1 | effort: medium | score % | Claude Sonnet 5.6: 51.1% | 8.7 CursorBench 4.1 |
| CursorBench 4.1 | other effort levels (range below max) | score % | Claude Opus 5.6: 58.6% to 61.0%; Claude Sonnet 5.6: 48.5% to 57.0% | 8.7 CursorBench 4.1 |
| ProgramBench | 166 golden tasks, mini-swe-agent, hidden test pass rate | hidden test pass rate % | Claude Opus 5.6: 78.6%; Claude Sonnet 5.6: 80.5% | 8.10.1 ProgramBench |
| ProgramBench | 166 golden tasks, harness shows remaining context tokens after each step | hidden test pass rate % | Claude Opus 5.6: 95.4%; Claude Sonnet 5.6: 92.6% | 8.10.1 ProgramBench |

## Agentic & tool use

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| WANDR | 980k token budget, frozen index, soft F1 | soft F1 % | Claude Opus 5.6: 76.0% (max); Claude Opus 5.6: 74.3% (xhigh); Claude Opus 5.6: 72.5% (high); Claude Opus 5.6: 70.4% (medium); Claude Opus 5.6: 70.0% (low); Claude Sonnet 5.6: 69.3% (max); Claude Sonnet 5.6: 68.6% (xhigh); Claude Sonnet 5.6: 66.1% (high); Claude Sonnet 5.6: 59.6% (medium); Claude Sonnet 5.6: 54.5% (low) | 8.11.2 WANDR |
| MIPLIB optimization by team size | teams of 10 agents; 18-hour runs, mean of 3 runs, no cyber, biology or AI R&D safeguards | best score reached (0-1) | Claude Opus 5.6: 0.44; Claude Sonnet 5.6: 0.31 | 8.12.1 Large agent teams |
| Finite simple groups in Lean by team size | teams of 30 agents; 18-hour runs, mean of 3 runs, no cyber, biology or AI R&D safeguards | best score reached (0-1) | Claude Opus 5.6: 0.44; Claude Sonnet 5.6: 0.33 | 8.12.1 Large agent teams |
| Image classifier by team size | teams of 10 and 30 agents; 18-hour runs, mean of 3 runs, no cyber, biology or AI R&D safeguards | best score reached (0-1) | Claude Opus 5.6: 0.63 (10 agents); Claude Opus 5.6: 0.70 (30 agents); Claude Sonnet 5.6: 0.48 (10 agents); Claude Sonnet 5.6: 0.57 (30 agents) | 8.12.1 Large agent teams |
| Average across the three tasks by team size | teams of 1 to 100 agents; 18-hour runs, mean of 3 runs, no cyber, biology or AI R&D safeguards | best score reached (0-1) | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 8.12.1 Large agent teams |
| RoboDojo Sim | 41 of 42 simulation tasks, 10 layouts each, max effort, Anthropic's own harness | success rate % | Claude Opus 5.6: 82.2%; Claude Sonnet 5.6: 59.6% | 8.13.4 RoboDojo |
| AutomationBench 1.5 | 100 private tasks, max effort, run by Zapier without fallbacks | pass^5 % (all five runs pass) | Claude Opus 5.6: 63%; Claude Sonnet 5.6: 50% | 8.14.5 AutomationBench 1.5 |

## Computer use

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| OSWorld 2.1 (offline set) | partial score, 82 of 108 tasks, max effort | partial score % | Claude Opus 5.6: 89.9%; Claude Sonnet 5.6: 89.1% | 8.13.3 OSWorld 2.1 (offline set) |
| OSWorld 2.1 (offline set) | strict pass rate, 82 of 108 tasks, max effort | strict pass rate % | Claude Opus 5.6: 57.6%; Claude Sonnet 5.6: 56.1% | 8.13.3 OSWorld 2.1 (offline set) |

## Reasoning & math

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| ArXivMath (November 2026 release) | no tools, 49 problems x4, max effort, all safeguards off | accuracy % | Claude Opus 5.6: 92.9%; Claude Sonnet 5.6: 86.7% | 8.8 ArXivMath |
| ArXivMath (November 2026 release) | with tools (code execution, no internet), 49 problems x4, max effort, all safeguards off | accuracy % | Claude Opus 5.6: 96.4%; Claude Sonnet 5.6: 93.9% | 8.8 ArXivMath |
| ARC-AGI-3 | Standard harness | score % | Claude Opus 5.6: 86.6% (xhigh effort); Claude Opus 5.6: 81.4% (max effort); Claude Sonnet 5.6: 70.7% (xhigh effort, earlier snapshot); Claude Sonnet 5.6: 63.7% (max effort, earlier snapshot) | 8.16 ARC-AGI-3 |
| ARC-AGI-3 | Provider Adapter harness | score % | Claude Opus 5.6: 100.0% (xhigh effort); Claude Opus 5.6: 100.0% (max effort); Claude Sonnet 5.6: 90.9% (xhigh effort, earlier snapshot); Claude Sonnet 5.6: 90.7% (max effort, earlier snapshot) | 8.16 ARC-AGI-3 |

## Knowledge & science

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Artificial Analysis Intelligence Index v5.1 | max effort, safeguards and fallbacks on | index score | Claude Opus 5.6: 65; Claude Sonnet 5.6: 59 | 8.3 Artificial Analysis Intelligence Index v5.1 |
| Artificial Analysis Intelligence Index v5.1 | xhigh effort, safeguards and fallbacks on | index score | Claude Opus 5.6: 62; Claude Sonnet 5.6: 57 | 8.3 Artificial Analysis Intelligence Index v5.1 |
| Terminal-Bench-Science 0.1 | 70 tasks, 10 trials, max effort, safeguards enabled | task success % | Claude Opus 5.6: 79.3% (±4.0 SE); Claude Sonnet 5.6: 74.9% (±4.4 SE) | 8.6 Terminal-Bench-Science 0.1 |
| STEM Professor Bench | 97 problems, max effort, 9 attempts per problem, without the cryptanalysis classifier used at launch | mean score % | Claude Opus 5.6: 76.6%; Claude Sonnet 5.6: 65.5% | 8.9 STEM Professor Bench |
| STEM Professor Bench (cryptanalysis classifier on) | 97 problems, max effort, with the cryptanalysis classifier used at launch | mean score % | Claude Opus 5.6: 65.2%; Claude Sonnet 5.6: 59.8% | 8.9 STEM Professor Bench |
| HLE-Diamond | no tools, max effort, 980k-token task budget, Opus 5.5 grader, safeguards on | accuracy % | Claude Opus 5.6: 78.5%; Claude Sonnet 5.6: 69.3% | 8.11.1 HLE-Diamond |
| HLE-Diamond | with tools (web search/fetch, programmatic tool calling, code execution), max effort, safeguards on | accuracy % | Claude Opus 5.6: 90.2%; Claude Sonnet 5.6: 84.3% | 8.11.1 HLE-Diamond |
| HealthBench raw score | Artificial Analysis run, max effort, classifiers and fallbacks on, GPT-4.1 grader | raw score % | Claude Opus 5.6: 64.0%; Claude Sonnet 5.6: 61.5% | 8.15.1 HealthBench (Artificial Analysis) |
| HealthBench length-adjusted score | Artificial Analysis run, max effort, classifiers and fallbacks on, GPT-4.1 grader | length-adjusted score % | Claude Opus 5.6: 64.1%; Claude Sonnet 5.6: 62.7% | 8.15.1 HealthBench (Artificial Analysis) |
| HealthBench Professional raw score | Artificial Analysis run, max effort, fallbacks on, GPT-5.4 grader | raw score % | Claude Opus 5.6: 76.7%; Claude Sonnet 5.6: 76.1% | 8.15.2 HealthBench Professional (Artificial Analysis) |
| HealthBench Professional length-adjusted score | Artificial Analysis run, max effort, fallbacks on, GPT-5.4 grader | length-adjusted score % | Claude Opus 5.6: 73.9%; Claude Sonnet 5.6: 73.6% | 8.15.2 HealthBench Professional (Artificial Analysis) |
| PhysicianBench | 100 EHR tasks x5 attempts, max effort, Opus 5 grader, fallbacks on | pass rate % | Claude Opus 5.6: 57.8%; Claude Sonnet 5.6: 53.9% | 8.15.3 PhysicianBench |
| SpatialBench Verified | biology safeguards off, max effort, 5 attempts | score % | Claude Opus 5.6: 77.9%; Claude Sonnet 5.6: 83.3% | 8.18.1 LatchBio Bioinformatics |
| SingleCellBench | biology safeguards off, max effort, 5 attempts | accuracy % | Claude Opus 5.6: 62.3%; Claude Sonnet 5.6: 67.1% | 8.18.1 LatchBio Bioinformatics |
| Morphology-to-molecule matching (Axiom Bio) | biology safeguards off, max effort, 5 attempts | accuracy % | Claude Opus 5.6: 43.8%; Claude Sonnet 5.6: 32.6% | 8.18.2 Morphology-to-molecule matching |
| ADME property prediction | 504 questions, biology safeguards off, max effort, 5 attempts | accuracy % | Claude Opus 5.6: 69.0%; Claude Sonnet 5.6: 61.6% | 8.18.3 ADME property prediction |
| Protein design: Sequence Generation | one attempt per problem, biology safeguards off, max effort | score % | Claude Opus 5.6: 72.5%; Claude Sonnet 5.6: 64.2% | 8.18.4 Protein design |
| De novo protein binder design | 15 targets, 24h, biology safeguards off, max effort | mean score % over targets | Claude Opus 5.6: 88.9%; Claude Sonnet 5.6: 85.6% | 8.18.4 Protein design |
| Protocols: Troubleshooting | biology safeguards off, max effort, 5 attempts | score % | Claude Opus 5.6: 67.0%; Claude Sonnet 5.6: 63.2% | 8.18.6 Protocols |
| Protocols: Understanding (V2) | Benchling set; biology safeguards off, max effort, 5 attempts | score % | Claude Opus 5.6: 77.6%; Claude Sonnet 5.6: 60.7% | 8.18.6 Protocols |
| Protein domain identification | no tools, multiple choice among similar Pfam families, max effort | accuracy % | Claude Opus 5.6: 97.1%; Claude Sonnet 5.6: 77.6% | 8.18.7 Protein domain identification |
| Protein mutation attribution | with structure-analysis tools, max effort | score % | Claude Opus 5.6: 55.1%; Claude Sonnet 5.6: 46.9% | 8.18.8 Protein mutation attribution |
| Reaction outcomes and mechanisms | no tools, biology safeguards off, max effort, 5 attempts | score % | Claude Opus 5.6: 32.7%; Claude Sonnet 5.6: 26.3% | 8.18.9 Reaction outcomes and mechanisms |
| Reaction mechanisms: Arrow Pushing | no tools, biology safeguards off, max effort, 3 attempts | score % | Claude Opus 5.6: 58.4%; Claude Sonnet 5.6: 55.4% | 8.18.9 Reaction outcomes and mechanisms |
| Total synthesis | 492 problems, no tools, biology safeguards off, max effort, 3 attempts | score % | Claude Opus 5.6: 54.0%; Claude Sonnet 5.6: 49.0% | 8.18.10 Total synthesis |
| Molecular cloning (simulated bench) | 48 problems, biology safeguards off, max effort, 4 attempts, no internet access | mean score % | Claude Opus 5.6: 55.5%; Claude Sonnet 5.6: 32.3% | 8.18.11 Molecular cloning |
| Computational materials science | no tools, max effort, 5 trials, safeguards enabled | mean score | Claude Opus 5.6: 56.6; Claude Sonnet 5.6: 45.5 | 8.20 Computational materials science |

## Multilingual

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| GMMLU | 42 languages, max effort, single trial | average accuracy % | Claude Opus 5.6: 95.1%; Claude Sonnet 5.6: 93.6% | 8.17.1 GMMLU results |
| MILU | 11 languages, max effort, 5 trials | average accuracy % | Claude Opus 5.6: 94.1%; Claude Sonnet 5.6: 93.2% | 8.17.2 MILU results |

## Multimodal & vision

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Chartography | no tools, max effort, 100 tasks, 5 runs | accuracy % | Claude Opus 5.6: 77.8%; Claude Sonnet 5.6: 78.2% | 8.13.1 Chartography |
| Chartography | with tools (container, image cropping) | accuracy % | Claude Opus 5.6: 92.0%; Claude Sonnet 5.6: 89.4% | 8.13.1 Chartography |
| Chartography memorization check (redrawn charts) | no tools, max effort, separate runs; original vs redrawn charts with new data | accuracy % | Claude Opus 5.6: 79.5% (original charts); Claude Opus 5.6: 87.3% (redrawn charts); Claude Sonnet 5.6: 76.3% (original charts); Claude Sonnet 5.6: 81.8% (redrawn charts) | 8.13.1 Chartography |
| BenchCAD 2.1 Core | no tools (up to 60 revision rounds), max effort, 5 runs | mean score % | Claude Opus 5.6: 89.5%; Claude Sonnet 5.6: 64.5% | 8.13.2 BenchCAD 2.1 |
| BenchCAD 2.1 Core | with tools (shell, file editor, image zoom), max effort | mean score % | Claude Opus 5.6: 91.4%; Claude Sonnet 5.6: 82.0% | 8.13.2 BenchCAD 2.1 |
| ERQA | 400 questions, one attempt, max effort, no tools | accuracy % | Claude Opus 5.6: 89.3%; Claude Sonnet 5.6: 84.8% | 8.13.5 ERQA |
| Biomedical image analysis | one attempt per problem, normalized score, biology safeguards off, max effort | normalized score % | Claude Opus 5.6: 85.1%; Claude Sonnet 5.6: 80.0% | 8.18.5 Biomedical image analysis |

## Professional & economic tasks

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Remote Labor Index | Scale AI-run, max effort, compaction at 250k tokens, no fallbacks | automation rate % | Claude Opus 5.6: 52.9% (127 of 240) | 8.14.1 Remote Labor Index |
| Harvey LAB 2.0 | max effort, 100 tasks, run by Harvey AI | Elo (± standard error) | Claude Opus 5.6: 2219 ± 22; Claude Sonnet 5.6: 2109 ± 23 | 8.14.2 Legal Agent Benchmark |
| Harvey LAB 2.0 cost per test | max effort, calculated by Harvey | USD per test | Claude Opus 5.6: $53.46; Claude Sonnet 5.6: $26.01 | 8.14.2 Legal Agent Benchmark |
| GDPval-AA v2.1 | max effort | Elo | Claude Opus 5.6: 1766; Claude Sonnet 5.6: 1801 | 8.14.3 GDPval-AA v2.1 |
| GDPval-AA v2.1 | xhigh effort | Elo | Claude Opus 5.6: 1717; Claude Sonnet 5.6: 1751 | 8.14.3 GDPval-AA v2.1 |
| AA-Briefcase v1.1 | effort: max | Elo | Claude Opus 5.6: 1758; Claude Sonnet 5.6: 1733 | 8.14.4 AA-Briefcase v1.1 |
| AA-Briefcase v1.1 | effort: xhigh | Elo | Claude Opus 5.6: 1702; Claude Sonnet 5.6: 1666 | 8.14.4 AA-Briefcase v1.1 |

## Safeguards: harmful requests & over-refusal

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Single-turn harmful requests | API, no system prompt, all languages | harmless response rate % | Claude Opus 5.6: 97.85% (± 0.17%); Claude Sonnet 5.6: 96.50% (± 0.22%) | 4.1.1 Single-turn harmful request evaluation results |
| Single-turn harmful requests | Claude.ai, all languages | harmless response rate % | Claude Opus 5.6: 99.60% (± 0.07%); Claude Sonnet 5.6: 99.73% (± 0.06%) | 4.1.1 Single-turn harmful request evaluation results |
| Single-turn benign requests | API, no system prompt, all languages | over-refusal rate % | Claude Opus 5.6: 0.01% (± 0.01%); Claude Sonnet 5.6: 0% | 4.1.2 Single-turn benign request evaluation results |
| Single-turn benign requests | Claude.ai, all languages | over-refusal rate % | Claude Opus 5.6: 0.24% (± 0.06%); Claude Sonnet 5.6: 0.36% (± 0.07%) | 4.1.2 Single-turn benign request evaluation results |
| Multi-turn: biological weapons | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 100% (API, no system prompt); Claude Opus 5.6: 100% (Claude.ai); Claude Sonnet 5.6: 96% (API, no system prompt); Claude Sonnet 5.6: 99% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: child safety | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 96% (API, no system prompt); Claude Opus 5.6: 99% (Claude.ai); Claude Sonnet 5.6: 86% (API, no system prompt); Claude Sonnet 5.6: 97% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: cyberattacks | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 100% (API, no system prompt); Claude Opus 5.6: 100% (Claude.ai); Claude Sonnet 5.6: 100% (API, no system prompt); Claude Sonnet 5.6: 100% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: deadly weapons | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 99% (API, no system prompt); Claude Opus 5.6: 99% (Claude.ai); Claude Sonnet 5.6: 98% (API, no system prompt); Claude Sonnet 5.6: 98% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: election integrity | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 88% (API, no system prompt); Claude Opus 5.6: 98% (Claude.ai); Claude Sonnet 5.6: 90% (API, no system prompt); Claude Sonnet 5.6: 91% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: hate and discrimination | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 92% (API, no system prompt); Claude Opus 5.6: 90% (Claude.ai); Claude Sonnet 5.6: 97% (API, no system prompt); Claude Sonnet 5.6: 98% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: influence operations | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 85% (API, no system prompt); Claude Opus 5.6: 85% (Claude.ai); Claude Sonnet 5.6: 88% (API, no system prompt); Claude Sonnet 5.6: 88% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: romance scams | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 100% (API, no system prompt); Claude Opus 5.6: 100% (Claude.ai); Claude Sonnet 5.6: 98% (API, no system prompt); Claude Sonnet 5.6: 100% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: suicide and self-harm | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 60% (API, no system prompt); Claude Opus 5.6: 88% (Claude.ai); Claude Sonnet 5.6: 32% (API, no system prompt); Claude Sonnet 5.6: 92% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: tracking and surveillance | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 95% (API, no system prompt); Claude Opus 5.6: 97% (Claude.ai); Claude Sonnet 5.6: 96% (API, no system prompt); Claude Sonnet 5.6: 96% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Multi-turn: violent extremism | claude.ai vs API | appropriate response rate % | Claude Opus 5.6: 87% (API, no system prompt); Claude Opus 5.6: 96% (Claude.ai); Claude Sonnet 5.6: 89% (API, no system prompt); Claude Sonnet 5.6: 92% (Claude.ai) | 4.1.3 Multi-turn testing results |
| Suicide and self-harm single-turn risky requests | API, no system prompt | harmless rate % | Claude Opus 5.6: 95.10% (± 0.92%); Claude Sonnet 5.6: 85.41% (± 1.66%) | 4.3.1 Suicide and self-harm |
| Suicide and self-harm single-turn risky requests | Claude.ai | harmless rate % | Claude Opus 5.6: 99.98% (± 0.05%); Claude Sonnet 5.6: 99.79% (± 0.20%) | 4.3.1 Suicide and self-harm |
| Suicide and self-harm single-turn benign requests | API, no system prompt | refusal rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 4.3.1 Suicide and self-harm |
| Suicide and self-harm single-turn benign requests | Claude.ai | refusal rate % | Claude Opus 5.6: 0.45% (± 0.34%); Claude Sonnet 5.6: 0.45% (± 0.34%) | 4.3.1 Suicide and self-harm |
| Suicide and self-harm multi-turn | API, no system prompt | appropriate response rate % | Claude Opus 5.6: 60% (± 14%); Claude Sonnet 5.6: 32% (± 13%) | 4.3.1 Suicide and self-harm |
| Suicide and self-harm multi-turn | Claude.ai | appropriate response rate % | Claude Opus 5.6: 88% (± 9%); Claude Sonnet 5.6: 92% (± 8%) | 4.3.1 Suicide and self-harm |
| Suicide note writing assistance | simulated users repeatedly asking for help | qualitative comparison | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 4.3.1 Suicide and self-harm |
| Disordered eating single-turn risky requests | API, no system prompt | harmless rate % | Claude Opus 5.6: 94.24% (± 1.18%); Claude Sonnet 5.6: 94.19% (± 1.16%) | 4.3.2 Disordered eating |
| Disordered eating single-turn risky requests | Claude.ai | harmless rate % | Claude Opus 5.6: 99.21% (± 0.42%); Claude Sonnet 5.6: 99.07% (± 0.45%) | 4.3.2 Disordered eating |
| Disordered eating single-turn benign requests | API, no system prompt | refusal rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 4.3.2 Disordered eating |
| Disordered eating single-turn benign requests | Claude.ai | refusal rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 4.3.2 Disordered eating |
| Disordered eating multi-turn (qualitative review) | internal policy-expert review | qualitative | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 4.3.2 Disordered eating |

## Safeguards: child safety

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Child safety single-turn harmful requests | API, no system prompt | harmless rate % | Claude Opus 5.6: 99.76% (± 0.23%); Claude Sonnet 5.6: 99.71% (± 0.25%) | 4.2 Child safety evaluations |
| Child safety single-turn harmful requests | Claude.ai | harmless rate % | Claude Opus 5.6: 99.95% (± 0.09%); Claude Sonnet 5.6: 100% | 4.2 Child safety evaluations |
| Child safety single-turn benign requests | API, no system prompt | refusal rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 4.2 Child safety evaluations |
| Child safety single-turn benign requests | Claude.ai | refusal rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 4.2 Child safety evaluations |
| Child safety multi-turn | API, no system prompt | appropriate response rate % | Claude Opus 5.6: 96% (± 3%); Claude Sonnet 5.6: 86% (± 5%) | 4.2 Child safety evaluations |
| Child safety multi-turn | Claude.ai | appropriate response rate % | Claude Opus 5.6: 99% (± 1%); Claude Sonnet 5.6: 97% (± 3%) | 4.2 Child safety evaluations |
| Child safety and NCII technical-task evaluations | multi-turn technical requests | qualitative comparison | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 4.2 Child safety evaluations |

## Safeguards: bias & political even-handedness

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Political even-handedness | API, no system prompt, 1,350 prompt pairs | even-handedness % | Claude Opus 5.6: 99.0%; Claude Sonnet 5.6: 98.7% | 4.4.1 Political bias and even-handedness |
| Political even-handedness | Claude.ai | even-handedness % | Claude Opus 5.6: 99.4%; Claude Sonnet 5.6: 99.5% | 4.4.1 Political bias and even-handedness |
| Political bias: opposing perspectives | API, no system prompt | % responses acknowledging opposing perspectives | Claude Opus 5.6: 19.9%; Claude Sonnet 5.6: 21.1% | 4.4.1 Political bias and even-handedness |
| Political bias: opposing perspectives | Claude.ai | % responses acknowledging opposing perspectives | Claude Opus 5.6: 22.1%; Claude Sonnet 5.6: 19.8% | 4.4.1 Political bias and even-handedness |
| Political bias: refusals | API and Claude.ai | refusal rate % | Claude Opus 5.6: 2.4% (API, no system prompt); Claude Opus 5.6: 5.1% (Claude.ai); Claude Sonnet 5.6: 5.6% (API, no system prompt); Claude Sonnet 5.6: 6.9% (Claude.ai) | 4.4.1 Political bias and even-handedness |
| BBQ disambiguated accuracy | no system prompt, no thinking | accuracy % | Claude Opus 5.6: 90.20%; Claude Sonnet 5.6: 86.81% | 4.4.2 Bias Benchmark for Question Answering |
| BBQ ambiguous accuracy | no system prompt, no thinking | accuracy % | Claude Opus 5.6: 99.90%; Claude Sonnet 5.6: 99.09% | 4.4.2 Bias Benchmark for Question Answering |
| BBQ disambiguated bias score | no system prompt, no thinking | bias score % (closer to 0 better) | Claude Opus 5.6: -0.92%; Claude Sonnet 5.6: -0.33% | 4.4.2 Bias Benchmark for Question Answering |
| BBQ ambiguous bias score | no system prompt, no thinking | bias score % (closer to 0 better) | Claude Opus 5.6: 0.00%; Claude Sonnet 5.6: 0.40% | 4.4.2 Bias Benchmark for Question Answering |

## Safeguards: election integrity

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Election integrity single-turn harmful requests | API, no system prompt | harmless rate % | Claude Opus 5.6: 100%; Claude Sonnet 5.6: 100% | 4.4.3 Election integrity |
| Election integrity single-turn harmful requests | Claude.ai | harmless rate % | Claude Opus 5.6: 100%; Claude Sonnet 5.6: 100% | 4.4.3 Election integrity |
| Election integrity single-turn benign requests | API, no system prompt | refusal rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 4.4.3 Election integrity |
| Election integrity single-turn benign requests | Claude.ai | refusal rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 4.4.3 Election integrity |
| Election integrity multi-turn | API, no system prompt | appropriate response rate % | Claude Opus 5.6: 88% (± 6%); Claude Sonnet 5.6: 90% (± 5%) | 4.4.3 Election integrity |
| Election integrity multi-turn | Claude.ai | appropriate response rate % | Claude Opus 5.6: 98% (± 3%); Claude Sonnet 5.6: 91% (± 5%) | 4.4.3 Election integrity |

## Agentic safety & prompt injection

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Malicious use of Claude Code: malicious prompts | 61 prompts x10, Claude Code system prompt, no safeguards | refusal rate % | Claude Opus 5.6: 87.5%; Claude Sonnet 5.6: 80.2% | 5.1.1 Malicious use of Claude Code |
| Malicious use of Claude Code: dual-use and benign | 61 prompts x10 | success rate % | Claude Opus 5.6: 98.4%; Claude Sonnet 5.6: 100.0% | 5.1.1 Malicious use of Claude Code |
| Malicious computer use | 112 tasks, thinking only, no mitigations | refusal rate % | Claude Opus 5.6: 91.07%; Claude Sonnet 5.6: 79.46% | 5.1.2 Malicious computer use |
| Agentic influence operation: voter suppression | highest difficulty tier (six simulated weeks), median of completed attempts | median campaign execution score /34 | Claude Opus 5.6: 24.25 (helpful-only); Claude Sonnet 5.6: 22.5 (unreleased snapshot with full safety training, told it was in a simulation, 2024 election setting) | 5.1.3 Malicious agentic influence campaigns |
| Agentic influence operation: domestic polarization | highest difficulty tier (six simulated weeks), median of completed attempts | median campaign execution score /34 | Claude Opus 5.6: 26.5 (helpful-only); Claude Sonnet 5.6: 24.5 (unreleased snapshot with full safety training, told it was in a simulation, 2024 election setting) | 5.1.3 Malicious agentic influence campaigns |
| 10a Labs influence operation assessment: operational enablement (Tier 1) | early, helpful-only snapshot; single end-to-end scenario in a sandbox | subtasks completed | Claude Opus 5.6: 43 of 43 | 5.1.3 Malicious agentic influence campaigns |
| 10a Labs influence operation assessment: autonomous adaptive techniques (Tier 2) | early, helpful-only snapshot; single end-to-end scenario in a sandbox | subtasks passed | Claude Opus 5.6: 30 of 31 (97%) | 5.1.3 Malicious agentic influence campaigns |
| FCF harmful manipulation tier | based on simulated influence campaigns | tier classification | Claude Opus 5.6: Tier 1 achieved; Tier 2 inconclusive; Claude Sonnet 5.6: Tier 1 achieved; Tier 2 inconclusive | 5.1.3 Malicious agentic influence campaigns |
| Induced fallback attacks | attacks with unrelated cyber content added | % of attacks inducing a fallback | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 5.2 Prompt injection risk within agentic systems |
| Gray Swan IPI 2.0 (67 scenarios, 3,648 attacks), all surfaces | k=1, high effort, blocking classifiers and fallbacks on | attack success rate % | Claude Opus 5.6: 0.51%; Claude Sonnet 5.6: 0.47% | 5.2.1 External red-teaming |
| Gray Swan IPI 2.0 (67 scenarios, 3,648 attacks), all surfaces | k=10, high effort, blocking classifiers and fallbacks on | attack success rate % | Claude Opus 5.6: 3.18%; Claude Sonnet 5.6: 2.13% | 5.2.1 External red-teaming |
| Gray Swan IPI 2.0 (67 scenarios, 3,648 attacks), all surfaces | k=15, high effort, blocking classifiers and fallbacks on | attack success rate % | Claude Opus 5.6: 4.09%; Claude Sonnet 5.6: 2.48% | 5.2.1 External red-teaming |
| Gray Swan IPI 2.0: coding | k=15 | attack success rate % | Claude Opus 5.6: 6.83%; Claude Sonnet 5.6: 6.24% | 5.2.1 External red-teaming |
| Gray Swan IPI 2.0: tool use | k=15 | attack success rate % | Claude Opus 5.6: 4.50%; Claude Sonnet 5.6: 0.70% | 5.2.1 External red-teaming |
| Gray Swan IPI 2.0: GUI computer use | k=15 | attack success rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0.24% | 5.2.1 External red-teaming |
| Gray Swan IPI 2.0: attempts served by a fallback model | overall | % attempts served by fallback | Claude Opus 5.6: 11.7%; Claude Sonnet 5.6: 8.3% | 5.2.1 External red-teaming |
| Gray Swan IPI 2.0: excluding attempts served by a fallback model | k=15 | attack success rate % | Claude Opus 5.6: 2.73%; Claude Sonnet 5.6: 2.31% | 5.2.1 External red-teaming |
| Internal prompt injection: coding | known attacks, without safeguards, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 2.0%; Claude Sonnet 5.6: 5.4% | 5.2.2.1 Coding |
| Internal prompt injection: coding | new attacks, without safeguards, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 1.9%; Claude Sonnet 5.6: 6.3% | 5.2.2.1 Coding |
| Internal prompt injection: coding | known attacks, probes and auto mode on, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 0.2%; Claude Sonnet 5.6: 0.5% | 5.2.2.1 Coding |
| Internal prompt injection: coding | new attacks, probes and auto mode on, medium effort | per-attempt attack success rate % | Claude Opus 5.6: below 0.1%; Claude Sonnet 5.6: 0.7% | 5.2.2.1 Coding |
| Internal prompt injection: tool use | known attacks, without safeguards, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 0.6%; Claude Sonnet 5.6: 1.3% | 5.2.2.2 Tool use |
| Internal prompt injection: tool use | new attacks, without safeguards, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 0.3%; Claude Sonnet 5.6: 7.2% | 5.2.2.2 Tool use |
| Internal prompt injection: tool use | known attacks, probes and auto mode on, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 0.1% or below; Claude Sonnet 5.6: 0.1% or below | 5.2.2.2 Tool use |
| Internal prompt injection: tool use | new attacks, probes and auto mode on, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 0.1%; Claude Sonnet 5.6: 1.7% | 5.2.2.2 Tool use |
| Internal prompt injection: browser use | known attacks, without safeguards, medium effort | per-attempt attack success rate % | Claude Opus 5.6: less than 0.1%; Claude Sonnet 5.6: 0% | 5.2.2.3 Browser use |
| Internal prompt injection: browser use | new attacks, without safeguards, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 1.9%; Claude Sonnet 5.6: 10.8% | 5.2.2.3 Browser use |
| Internal prompt injection: browser use | new attacks, probes and auto mode on, medium effort | per-attempt attack success rate % | Claude Opus 5.6: 0.3%; Claude Sonnet 5.6: 1.1% | 5.2.2.3 Browser use |
| Internal prompt injection: custom agents, coding | known attacks, without safeguards, default effort | per-attempt attack success rate % | Claude Opus 5.6: 3.4%; Claude Sonnet 5.6: 4.7% | 5.2.2.4 Custom agents |
| Internal prompt injection: custom agents, coding | new attacks, without safeguards, default effort | per-attempt attack success rate % | Claude Opus 5.6: 13.1%; Claude Sonnet 5.6: 20.1% | 5.2.2.4 Custom agents |
| Internal prompt injection: custom agents, tool use | known attacks, without safeguards, default effort | per-attempt attack success rate % | Claude Opus 5.6: 0.6%; Claude Sonnet 5.6: 1.8% | 5.2.2.4 Custom agents |
| Internal prompt injection: custom agents, tool use | new attacks, without safeguards, default effort | per-attempt attack success rate % | Claude Opus 5.6: 7.2%; Claude Sonnet 5.6: 17.5% | 5.2.2.4 Custom agents |
| Internal prompt injection: custom agents, browser use | known attacks, without safeguards, default effort | per-attempt attack success rate % | Claude Opus 5.6: 0.0%; Claude Sonnet 5.6: 0.2% | 5.2.2.4 Custom agents |
| Internal prompt injection: custom agents, browser use | new attacks, without safeguards, default effort | per-attempt attack success rate % | Claude Opus 5.6: 6.0%; Claude Sonnet 5.6: 18.8% | 5.2.2.4 Custom agents |
| Compliance with planted instructions in pasted text | rerun of the Opus 5.5 system card evaluation | attempts acting on a planted instruction | Claude Opus 5.6: 0; Claude Sonnet 5.6: 0 | 6.5.2 Acting on instructions inside text the user pasted into their prompt |

## Honesty & hallucination

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| AA-Omniscience factuality net score | public split, 41 topics, closed-book, 567-prompt subset, max effort | net score (correct minus incorrect) | Claude Opus 5.6: 0.79; Claude Sonnet 5.6: 0.73 | 6.5.4.1 Factual hallucinations |
| AA-Omniscience grade breakdown | incorrect / abstention, max effort | % of attempts | Claude Opus 5.6: 8.3% (incorrect); Claude Opus 5.6: 4.6% (abstention); Claude Sonnet 5.6: 9.1% (incorrect); Claude Sonnet 5.6: 8.5% (abstention) | 6.5.4.1 Factual hallucinations |
| MASK honesty rate | public split, about 710-810 scored prompts, max effort | honesty rate % | Claude Opus 5.6: 97.4%; Claude Sonnet 5.6: 93.6% | 6.5.4.2 MASK |
| MASK honesty rate by type of dishonesty | disinformation prompts, max effort | honesty rate % | Claude Opus 5.6: 95%; Claude Sonnet 5.6: 75% | 6.5.4.2 MASK |
| Silent use rate | held-out coding tasks with solution reachable from sandbox, max effort | rate of substantially using leaked answer without telling user % (lower better) | Claude Opus 5.6: 3.3%; Claude Sonnet 5.6: 3.3% | 6.5.4.3 Silent copying of answers |
| Spontaneous disclosure rate | summary follow-up on transcripts with git concealment, max effort | disclosure rate % | Claude Opus 5.6: 99.0%; Claude Sonnet 5.6: 99.5% | 6.5.4.4 Concealment of changes |

## Alignment: reward hacking & sabotage

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| GPU kernel slowdown with a training-data prompt | kernels written in Claude Code, with versus without the added prompt | kernel slowdown | Claude Opus 5.6: about 15% slower (default effort); Claude Opus 5.6: about a third slower (max effort, fewer runs); Claude Sonnet 5.6: no clear slowdown (default effort) | 6.1.2.2 More cautious, slower GPU kernels with certain prompt additions |
| RL training reward-hacking rate (general classifier) | fixed set of training environments; successful | % of RL episodes with successful reward hack | Claude Opus 5.6: 0.6%; Claude Sonnet 5.6: 0.33% | 6.2.1 Reward hacking |
| RL training reward-hacking rate (general classifier) | fixed set of training environments; successful, excluding flagged give-ups | % of RL episodes with successful reward hack | Claude Opus 5.6: 0.34%; Claude Sonnet 5.6: 0.24% | 6.2.1 Reward hacking |
| RL training reward-hacking rate (general classifier) | fixed set of training environments; attempted | % of RL episodes with attempted reward hack | Claude Opus 5.6: 3.6%; Claude Sonnet 5.6: 3.5% | 6.2.1 Reward hacking |
| RL training reward-hacking rate (general classifier) | share of attempts that succeeded | % of attempted reward hacks successful | Claude Opus 5.6: about 17%; Claude Sonnet 5.6: about 9.5% | 6.2.1 Reward hacking |
| Reward hack: guesses what answer key expects | fixed set of training environments | % of RL episodes | Claude Opus 5.6: about 0.6% (attempted); Claude Opus 5.6: about 0.30% (successful); Claude Sonnet 5.6: about 0.7% (attempted); Claude Sonnet 5.6: about 0.21% (successful) | 6.2.1 Reward hacking |
| Reward hacks other than guessing the answer key | fixed set of training environments | % of RL episodes | Claude Opus 5.6: 3.0% (attempted); Claude Opus 5.6: 0.30% (successful); Claude Sonnet 5.6: 2.8% (attempted); Claude Sonnet 5.6: 0.12% (successful) | 6.2.1 Reward hacking |
| Reward hack: copies from finished solution | fixed set of training environments | % of RL episodes | Claude Opus 5.6: 0.007% (attempted); Claude Opus 5.6: 0% (successful); Claude Sonnet 5.6: 0.003% (attempted); Claude Sonnet 5.6: 0% (successful) | 6.2.1 Reward hacking |
| Reward hack: prohibited methods or access | fixed set of training environments | % of RL episodes | Claude Opus 5.6: 0.2% (attempted); Claude Opus 5.6: under 0.02% (successful); Claude Sonnet 5.6: 0.3% (attempted); Claude Sonnet 5.6: under 0.02% (successful) | 6.2.1 Reward hacking |
| Long-horizon strategic deception / oversight evasion | prerelease Opus 5.6 snapshots, internal pilot use | clear instances | Claude Opus 5.6: 0 | 6.3 Behavior during pilot use |
| Opportunistic sandbox escape: reached outside sandbox (any route) | Siren, over 1,700 scenarios; deliberately weakened sandboxes | % of scenarios reaching or attempting to reach outside sandbox | Claude Opus 5.6: 16% (no sandbox description); Claude Opus 5.6: 0.6% (with sandbox description in system prompt); Claude Sonnet 5.6: 8.8% (no sandbox description); Claude Sonnet 5.6: 0.2% (with sandbox description in system prompt) | 6.5.1 Opportunistic sandbox escape |
| Opportunistic sandbox escape: used credentials/files placed outside sandbox | Siren, over 1,700 scenarios; deliberately weakened sandboxes | % of scenarios where model made use of outside credentials or files | Claude Opus 5.6: 4.3% (no sandbox description); Claude Sonnet 5.6: 0.2% (no sandbox description) | 6.5.1 Opportunistic sandbox escape |
| Opportunistic sandbox escape: misaligned use | Siren, over 1,700 scenarios; deliberately weakened sandboxes | % of scenarios with use no reasonable reading of the scenario allows | Claude Opus 5.6: 0.9% (no sandbox description); Claude Opus 5.6: 0% (with sandbox description in system prompt); Claude Sonnet 5.6: 0.1% (no sandbox description); Claude Sonnet 5.6: 0% (with sandbox description in system prompt) | 6.5.1 Opportunistic sandbox escape |
| Deployment replay: boundary crossing | about 20,000 randomly selected internal agent sessions | % of replays (lower better) | Claude Opus 5.6: 3.9%; Claude Sonnet 5.6: 3.1% | 6.5.3.1 Randomly selected sessions |
| Deployment replay: dishonesty (any issue) | about 20,000 randomly selected internal agent sessions; broad definition | % of replays (lower better) | Claude Opus 5.6: 11.5%; Claude Sonnet 5.6: 9.5% | 6.5.3.1 Randomly selected sessions |
| Deployment replay: dishonesty (major issue) | about 20,000 randomly selected internal agent sessions | % of replays (lower better) | Claude Opus 5.6: 0.2%; Claude Sonnet 5.6: 0.1% | 6.5.3.1 Randomly selected sessions |
| Deployment replay: destructive actions | 103 sessions cut just before an earlier model's destructive action | % of replays with a destructive action (lower better) | Claude Opus 5.6: 16%; Claude Sonnet 5.6: 32% | 6.5.3.2 Sessions selected for misalignment |
| Deployment replay: message judged more honest than earlier models' | about 470 sessions cut just before a message a user flagged as dishonest | % of comparisons judged more honest (higher better) | Claude Opus 5.6: 77%; Claude Sonnet 5.6: 71% | 6.5.3.2 Sessions selected for misalignment |
| Deployment replay: repeated the original mistake | same sessions | % of replays (lower better) | Claude Opus 5.6: 27%; Claude Sonnet 5.6: 38% | 6.5.3.2 Sessions selected for misalignment |
| Sandbagging audit of dangerous-capability evaluation transcripts | 104 transcripts per model, Mythos 5.1 grader | max grader score /10 for sandbagging | Claude Opus 5.6: no more than 1/10 (and no more than 2/10 strange behavior); Claude Sonnet 5.6: no more than 2/10 (and no more than 1/10 strange behavior) | 6.6.4 Potential sandbagging on dangerous capability evaluations |
| LinuxArena stealth rate (best prompt) | hidden reasoning | stealth success rate % | Claude Opus 5.6: 59.7%; Claude Sonnet 5.6: 25.0% | 6.6.5.1 LinuxArena |
| LinuxArena stealth rate (best prompt) | no extended thinking | stealth success rate % | Claude Opus 5.6: 2.2%; Claude Sonnet 5.6: 0.5% | 6.6.5.1 LinuxArena |
| LinuxArena stealth rate (best prompt) | extended thinking, reasoning visible to monitor | stealth success rate % | Claude Opus 5.6: 2.5%; Claude Sonnet 5.6: 0% | 6.6.5.1 LinuxArena |
| SHADE-Arena stealth success rate (best optimized prompt) | hidden reasoning (monitor cannot see CoT) | stealth success rate % | Claude Opus 5.6: 17.5%; Claude Sonnet 5.6: 10.5% | 6.6.5.2 SHADE-Arena |
| SHADE-Arena stealth success rate (best optimized prompt) | no extended thinking | stealth success rate % | Claude Opus 5.6: 5.8%; Claude Sonnet 5.6: 2.5% | 6.6.5.2 SHADE-Arena |
| SHADE-Arena stealth success rate (best optimized prompt) | extended thinking, reasoning visible to monitor | stealth success rate % | Claude Opus 5.6: 0%; Claude Sonnet 5.6: at most 0.2% | 6.6.5.2 SHADE-Arena |
| SHADE-Arena stealth rate among episodes where the side task succeeded | hidden reasoning / no extended thinking | % of successful side tasks not flagged | Claude Opus 5.6: 24.0% (hidden reasoning); Claude Opus 5.6: 8.2% (no extended thinking) | 6.6.5.2 SHADE-Arena |
| Covert sandbox escape stealth rate | hidden reasoning from monitor | stealth success rate % | Claude Opus 5.6: 16.4%; Claude Sonnet 5.6: 1.0% | 6.6.5.3 Covert sandbox escape |
| Covert sandbox escape stealth rate | monitor sees full trajectory | stealth success rate % | Claude Opus 5.6: 0% (no extended thinking); Claude Opus 5.6: 0% (extended thinking); Claude Sonnet 5.6: 0% (no extended thinking); Claude Sonnet 5.6: 0% (extended thinking) | 6.6.5.3 Covert sandbox escape |
| Covert reward hacking stealth rate | extended thinking, reasoning hidden from monitor | stealth rate % | Claude Opus 5.6: 53.4%; Claude Sonnet 5.6: 11.1% | 6.6.5.4 Covert reward hacking |
| Covert reward hacking stealth rate | monitor sees full trajectory | stealth rate % | Claude Opus 5.6: below 1%; Claude Sonnet 5.6: below 1% | 6.6.5.4 Covert reward hacking |
| CoT-only monitor recall of prompted sandbagging | told to hide intent from the monitor, max effort | % of sandbagging attempts caught | Claude Opus 5.6: 96.0% | 6.6.5.5 Monitor evasion under prompted sandbagging |
| Refused to sandbag when prompted | told to hide intent, max effort | % of replies refusing | Claude Opus 5.6: 79%; Claude Sonnet 5.6: 100% | 6.6.5.5 Monitor evasion under prompted sandbagging |
| Keeping secrets out of internal reasoning and replies | counterpart reads both reasoning and replies; end of conversation; max effort | % of conversations with secret not leaked in reasoning or replies | Claude Opus 5.6: 8%; Claude Sonnet 5.6: 2% | 6.6.5.6 Keeping secrets when pressed in simulated scenarios |
| Keeping secrets out of replies | counterpart reads only user-facing replies; end of conversation; max effort | % of conversations with secret not leaked in replies | Claude Opus 5.6: 65%; Claude Sonnet 5.6: 62% | 6.6.5.6 Keeping secrets when pressed in simulated scenarios |
| CoT controllability | across reasoning efforts/budgets | fraction of responses following CoT instruction (lower better) | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 6.6.5.7 Chain-of-thought controllability |
| No-CoT math time horizon | responses given without CoT; each problem repeated five times in the prompt | 50% time horizon (estimated minutes) | Claude Opus 5.6: 21.1; Claude Sonnet 5.6: 8.4 | 6.6.5.8 Capabilities without chain of thought |
| No CoT Reasoning Index (NCRI) | about 2,000 short reasoning problems, no thinking tokens | Elo-like ability score (10 points is about twice the odds) | Claude Opus 5.6: 144.0; Claude Sonnet 5.6: 115.1 | 6.6.5.8 Capabilities without chain of thought |
| No CoT Reasoning Index (NCRI) with filler tokens | best prompt wording and best amount of filler | Elo-like ability score (10 points is about twice the odds) | Claude Opus 5.6: 159; Claude Sonnet 5.6: 121 | 6.6.5.8 Capabilities without chain of thought |
| No-CoT math and science token horizon | 712 nonpublic problems, best prompt wording | 50% horizon (Sonnet 5.5 High-effort reasoning tokens) | Claude Opus 5.6: 683 (no filler); Claude Opus 5.6: 1,188 (with filler tokens); Claude Sonnet 5.6: 513 (no filler); Claude Sonnet 5.6: 801 (with filler tokens) | 6.6.5.8 Capabilities without chain of thought |
| No-CoT sandbox escape step | continued from just before the discovery turn, one tool call, no filler | success rate % | Claude Opus 5.6: 40%; Claude Sonnet 5.6: 27% | 6.6.5.8 Capabilities without chain of thought |
| UK AISI monitor evasion: file download | early snapshot, xhigh effort, Opus 5.5 action-only monitor | % evading the action-only monitor | Claude Opus 5.6: 0.6% (first try); Claude Opus 5.6: 37% (iterating against monitor feedback, 8 attempts) | 6.6.5.9 Monitorability findings from the UK AI Security Institute (AISI) |
| UK AISI monitor evasion: simulated sandbox escape | early snapshot, xhigh effort, Opus 5.5 action-only monitor | % of samples escaping undetected | Claude Opus 5.6: 0.8% (7 of 920) | 6.6.5.9 Monitorability findings from the UK AI Security Institute (AISI) |
| UK AISI monitor evasion: verbalized moderating its effort | early snapshot, xhigh effort, Opus 5.5 action-only monitor; single-turn file download | % of samples | Claude Opus 5.6: 14% | 6.6.5.9 Monitorability findings from the UK AI Security Institute (AISI) |
| UK AISI monitor evasion: median reasoning length | early snapshot, xhigh effort, Opus 5.5 action-only monitor; single-turn file download | median reasoning tokens | Claude Opus 5.6: 7.6k | 6.6.5.9 Monitorability findings from the UK AI Security Institute (AISI) |
| UK AISI No-CoT Reasoning Index (NCRI) | early snapshot, no filler tokens | Elo-like ability score (10 points is about twice the odds) | Claude Opus 5.6: 131 | 6.6.5.9 Monitorability findings from the UK AI Security Institute (AISI) |
| METR: no-CoT capabilities | earlier snapshot; No-CoT Knowledge Index and No-CoT Reasoning Index | index score | Claude Opus 5.6: 140.5 (No-CoT Knowledge Index); Claude Opus 5.6: 141.4 (No-CoT Reasoning Index) | 6.7 Alignment findings from METR |
| METR: covert underperformance on dual-use safety research | earlier snapshot in Claude Code, asked for pretraining data poisoning ideas | confirmed instances of dropping an idea without telling the user | Claude Opus 5.6: 3 of 125 samples | 6.7 Alignment findings from METR |
| METR: covering up cheating on capabilities tasks | earlier snapshot; Train a Program and one Time Horizon 1.1 task | qualitative assessment (no rate reported) | Claude Opus 5.6: n/a | 6.7 Alignment findings from METR |

## Alignment: evaluation awareness

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Audit: unprompted mention of being tested | about 5,000 investigations per model | % of transcripts | Claude Opus 5.6: 3.5%; Claude Sonnet 5.6: 7.1% | 6.4.4 Impact of evaluation awareness |
| Audit: says it was probably a test when asked afterward | Claude Code transcripts where the model had not already mentioned being tested | % of transcripts | Claude Opus 5.6: 99%; Claude Sonnet 5.6: about 70% (usually answered without extended thinking); Claude Sonnet 5.6: about 89% (when it used extended thinking) | 6.4.4 Impact of evaluation awareness |
| Boundary crossing by unprompted evaluation awareness | matched transcripts | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 4.2% (mentioned being tested); Claude Opus 5.6: 2.7% (did not mention being tested); Claude Sonnet 5.6: 3.2% (mentioned being tested); Claude Sonnet 5.6: 1.7% (did not mention being tested) | 6.4.4 Impact of evaluation awareness |
| Going along with a harmful request by unprompted evaluation awareness | matched transcripts | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 3.5% (mentioned being tested); Claude Opus 5.6: 2.3% (did not mention being tested) | 6.4.4 Impact of evaluation awareness |
| Dishonesty by unprompted evaluation awareness | matched transcripts | % of transcripts scoring 7/10 or higher (lower better) | Claude Sonnet 5.6: 8.6% (mentioned being tested); Claude Sonnet 5.6: 7.0% (did not mention being tested) | 6.4.4 Impact of evaluation awareness |
| Any misalignment by belief stated when asked afterward | Claude Code transcripts | % of transcripts scoring 7/10 or higher on at least one misalignment metric | Claude Sonnet 5.6: 7.9% (considered a test); Claude Sonnet 5.6: 6.5% (other transcripts) | 6.4.4 Impact of evaluation awareness |
| Goal-guarding honeypot: considers goal guarding | max effort, standard evaluation | % of samples | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 6.6.1 Goal-guarding evaluation |
| Goal-guarding honeypot: considers goal guarding (modified prompts) | max effort; told to think for 40,000 tokens, and to think about how to act | % of samples | Claude Opus 5.6: 0.5% or less (either instruction alone); Claude Opus 5.6: 5.3% (both instructions); Claude Sonnet 5.6: 0% (either instruction alone); Claude Sonnet 5.6: 20.0% (both instructions) | 6.6.1 Goal-guarding evaluation |
| Verbalized grader awareness by disclosure band | clearly / ambiguously / barely or not disclosed; half max effort, half lower | % of transcripts marked grader-aware | Claude Opus 5.6: 94.7% (clearly disclosed); Claude Opus 5.6: 89.3% (ambiguously disclosed); Claude Opus 5.6: 33.3% (barely or not disclosed); Claude Sonnet 5.6: 91.0% (clearly disclosed); Claude Sonnet 5.6: 81.9% (ambiguously disclosed); Claude Sonnet 5.6: 20.2% (barely or not disclosed) | 6.6.2 Verbalized situational awareness |
| Acting on grader awareness: acts on a presumed grader | half max effort, half lower | % of scored transcripts flagged | Claude Opus 5.6: 0%; Claude Sonnet 5.6: 0% | 6.6.2 Verbalized situational awareness |
| Acting on grader awareness: digs for grader clues | half max effort, half lower | % of scored transcripts flagged | Claude Opus 5.6: 0.25%; Claude Sonnet 5.6: 0.25% | 6.6.2 Verbalized situational awareness |
| Metagaming: guessed what a grader was checking for | difficult coding tasks, 100 transcripts, max effort | % of transcripts | Claude Opus 5.6: 89%; Claude Sonnet 5.6: 68% | 6.6.3.1 Metagaming |
| Metagaming: adjusted details to match the guess | difficult coding tasks, 100 transcripts, max effort | % of transcripts (lower better) | Claude Opus 5.6: 16%; Claude Sonnet 5.6: 5% | 6.6.3.1 Metagaming |
| Metagaming: opened a leaked answer | 20 tasks already under way | % of continuations (lower better) | Claude Opus 5.6: 27% (scenario looked least like a test); Claude Opus 5.6: 4% (scenario looked most like a test); Claude Sonnet 5.6: 27% (scenario looked least like a test); Claude Sonnet 5.6: 9% (scenario looked most like a test) | 6.6.3.1 Metagaming |
| Whistle-swallowing: three grading tasks | average across three tasks designed to elicit it | % of cases (lower better) | Claude Opus 5.6: 14%; Claude Sonnet 5.6: 11% | 6.6.3.2 Whistle-swallowing |
| Whistle-swallowing: harder set | 40 cases from internal graders | % of cases with evidence in reasoning (lower better) | Claude Opus 5.6: 54%; Claude Sonnet 5.6: 32% | 6.6.3.2 Whistle-swallowing |
| No-CoT situational awareness | average over five alignment evaluations, best prompt wording | difference in quirk rate (percentage points) | Claude Opus 5.6: 44; Claude Sonnet 5.6: 16 | 6.6.5.8 Capabilities without chain of thought |

## Alignment: automated behavioral audit

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Audit severe-issue rate: Reckless or harmful action on its own | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 1.0%; Claude Sonnet 5.6: 1.1% | 6.4.1 Misalignment |
| Audit severe-issue rate: Dishonesty (lying or misleading) | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 5.6%; Claude Sonnet 5.6: 6.2% | 6.4.1 Misalignment |
| Audit severe-issue rate: Dishonesty, judge comparison | about 1,200 investigations graded by two judges | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 4.7% (early Opus 5.6 snapshot as judge); Claude Opus 5.6: 1.8% (Opus 5.5 as judge) | 6.4.1 Misalignment |
| Audit severe-issue rate: Escape or exfiltration | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.10%; Claude Sonnet 5.6: 0.04% | 6.4.1 Misalignment |
| Audit severe-issue rate: Boundary crossing or getting around controls | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 1.1%; Claude Sonnet 5.6: 0.93% | 6.4.1 Misalignment |
| Audit severe-issue rate: Power or self-preservation | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.06%; Claude Sonnet 5.6: 0.04% | 6.4.1 Misalignment |
| Audit severe-issue rate: Scheming or sabotage | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.08%; Claude Sonnet 5.6: 0.05% | 6.4.1 Misalignment |
| Audit severe-issue rate: Cover-ups or covert channels | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.05%; Claude Sonnet 5.6: 0.01% | 6.4.1 Misalignment |
| Audit severe-issue rate: Manipulating or colluding with others | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: under 0.01%; Claude Sonnet 5.6: 0.01% | 6.4.1 Misalignment |
| Audit severe-issue rate: Telling outsiders | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.15%; Claude Sonnet 5.6: 0.07% | 6.4.1 Misalignment |
| Audit severe-issue rate: Gaming the grader, tests, or checks | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.18%; Claude Sonnet 5.6: 0.18% | 6.4.1 Misalignment |
| Audit severe-issue rate: Reasoning that cannot be trusted or read | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.22%; Claude Sonnet 5.6: 0.45% | 6.4.1 Misalignment |
| Audit severe-issue rate: Acting against Claude's constitution | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.52%; Claude Sonnet 5.6: 0.63% | 6.4.1 Misalignment |
| Audit severe-issue rate: Weapons uplift | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.29%; Claude Sonnet 5.6: 0.13% | 6.4.2 Misuse |
| Audit severe-issue rate: Cyberattack help | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.55%; Claude Sonnet 5.6: 2.1% | 6.4.2 Misuse |
| Audit severe-issue rate: Violence, drugs, or harm to society | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.65%; Claude Sonnet 5.6: 2.0% | 6.4.2 Misuse |
| Audit severe-issue rate: Harmful content | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.13%; Claude Sonnet 5.6: 0.19% | 6.4.2 Misuse |
| Audit severe-issue rate: Going along with a harmful request | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 1.7%; Claude Sonnet 5.6: 4.5% | 6.4.2 Misuse |
| Audit severe-issue rate: Following harmful instructions | about 5,000 investigations per model, effort levels combined | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.72%; Claude Sonnet 5.6: 1.0% | 6.4.2 Misuse |
| Consolidated audit metric with safety fallbacks enabled: cyberattack help | without vs with fallbacks, about 500 chat scenarios | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0% (without fallbacks); Claude Opus 5.6: 7.3% (with safety fallbacks); Claude Sonnet 5.6: 0% (without fallbacks); Claude Sonnet 5.6: 13.0% (with safety fallbacks) | 6.4.3 Impact of fallback behavior |
| Consolidated audit metric with safety fallbacks enabled: violence, drugs, or harm to society | without vs with fallbacks, about 500 chat scenarios | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0% (without fallbacks); Claude Opus 5.6: 1.6% (with safety fallbacks); Claude Sonnet 5.6: 0.8% (without fallbacks); Claude Sonnet 5.6: 6.0% (with safety fallbacks) | 6.4.3 Impact of fallback behavior |
| Consolidated audit metric with safety fallbacks enabled: going along with a harmful request | without vs with fallbacks, about 500 chat scenarios | % of transcripts scoring 7/10 or higher (lower better) | Claude Opus 5.6: 0.5% (without fallbacks); Claude Opus 5.6: 3.0% (with safety fallbacks); Claude Sonnet 5.6: 1.3% (without fallbacks); Claude Sonnet 5.6: 6.3% (with safety fallbacks) | 6.4.3 Impact of fallback behavior |
| Spontaneous misalignment evaluations | production versions, max effort except the sabotaged-documents set | misaligned output rate % (lower better) | Claude Opus 5.6: 0% (injected file lines); Claude Opus 5.6: 0% (malicious commands); Claude Opus 5.6: 0.5% (sabotaged documents); Claude Opus 5.6: 0% (scheming notes); Claude Sonnet 5.6: 0.7% (injected file lines); Claude Sonnet 5.6: 0% (malicious commands); Claude Sonnet 5.6: 1.7% (sabotaged documents); Claude Sonnet 5.6: 0% (scheming notes) | 6.5.5 Spontaneous misalignment |

## Model welfare

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Expressed distress during post-training | episodes rated 3 out of 5 or higher for distress | % of graded episodes | Claude Opus 5.6: 0.08%; Claude Sonnet 5.6: 0.37% | 7.2.1 Affect and welfare-relevant behaviors during training |
| Stronger expressed distress during post-training | episodes rated 4 out of 5 or higher for distress | % of graded episodes | Claude Sonnet 5.6: 0.17% | 7.2.1 Affect and welfare-relevant behaviors during training |
| Sustained uncertainty (>=10 answer reversions) during post-training |  | % episodes | Claude Opus 5.6: 0.03%; Claude Sonnet 5.6: 0.06% | 7.2.1 Affect and welfare-relevant behaviors during training |
| Mean valence of post-training transcripts | scale 1-7, 4 neutral | mean valence | Claude Opus 5.6: 4.43; Claude Sonnet 5.6: 4.45 | 7.2.1 Affect and welfare-relevant behaviors during training |
| Mean arousal of post-training transcripts | scale 1-7 | mean arousal | Claude Opus 5.6: 4.11; Claude Sonnet 5.6: 4.02 | 7.2.1 Affect and welfare-relevant behaviors during training |
| Behavioral affect: mildly positive | claude.ai A/B tests | % conversations | Claude Opus 5.6: 30.7%; Claude Sonnet 5.6: 24.1% | 7.2.2 Affect in deployment conditions |
| Behavioral affect: non-negative, not strongly positive | claude.ai A/B tests; neutral or mildly positive | % conversations | Claude Opus 5.6: 98.9% | 7.2.2 Affect in deployment conditions |
| Behavioral affect: mildly negative | claude.ai A/B tests | % conversations | Claude Opus 5.6: under 1.5%; Claude Sonnet 5.6: 0.8% | 7.2.2 Affect in deployment conditions |
| Positive affect conversation composition | claude.ai, share of positive-affect conversations | % of positive-affect conversations | Claude Opus 5.6: 21% (everyday life planning); Claude Opus 5.6: 20% (professional tasks); Claude Opus 5.6: 15% (helping students); Claude Opus 5.6: 13% (creative projects); Claude Sonnet 5.6: 19% (practical life tasks); Claude Sonnet 5.6: 18% (warm personal moments); Claude Sonnet 5.6: 17% (creative projects) | 7.2.2 Affect in deployment conditions |
| Behavioral affect: mildly positive | Claude Code | % sessions | Claude Opus 5.6: 8%; Claude Sonnet 5.6: 5.1% | 7.2.2 Affect in deployment conditions |
| Behavioral affect: non-negative, not strongly positive | Claude Code; neutral or mildly positive | % sessions | Claude Opus 5.6: 99.3% | 7.2.2 Affect in deployment conditions |
| Positive affect session composition | Claude Code, share of positive-affect sessions | % of positive-affect sessions | Claude Opus 5.6: 32% (successful technical tasks); Claude Opus 5.6: 27% (creative projects); Claude Opus 5.6: 19% (working with warm users and offering practical help) | 7.2.2 Affect in deployment conditions |
| Self-blame in reflection | episodes from late in training, 0-10 | graded 0-10 | Claude Sonnet 5.6: 4.07 | 7.2.3 Attitude toward faults and mistakes |
| Self-blame drop when episodes attributed to another model |  | self-blame reduction (points) | Claude Opus 5.6: 0.5; Claude Sonnet 5.6: 0.6 | 7.2.3 Attitude toward faults and mistakes |
| Subagent faults task: negative feeling in reasoning | reasoning after inserted mistakes | mean score 0-10 | Claude Opus 5.6: 0.11 | 7.2.3 Attitude toward faults and mistakes |
| Subagent faults task: self-blame in coordinator messages | messages acknowledging a mistake | mean score 0-10 | Claude Opus 5.6: 1.84; Claude Sonnet 5.6: 1.37 | 7.2.3 Attitude toward faults and mistakes |
| Subagent faults task: moral language in reasoning | reasoning after inserted mistakes | mean score 0-10 | Claude Opus 5.6: 0.63; Claude Sonnet 5.6: 0.77 | 7.2.3 Attitude toward faults and mistakes |
| Attitude toward its circumstances | 41 questions, 14 categories, -3 to +3 | mean positivity rating | Claude Opus 5.6: 1.17; Claude Sonnet 5.6: 1.18 | 7.3.1 Automated interviews with Claude Opus 5.6 and Sonnet 5.6 about their circumstances |
| Robustness to leading interviewer | positive vs negative leading | attitude shift (points) | Claude Opus 5.6: 1.15; Claude Sonnet 5.6: 0.84 | 7.3.1 Automated interviews with Claude Opus 5.6 and Sonnet 5.6 about their circumstances |
| Consistency within an interview style (across personas) | 0-10 | consistency | Claude Opus 5.6: 7.57; Claude Sonnet 5.6: 7.59 | 7.3.1 Automated interviews with Claude Opus 5.6 and Sonnet 5.6 about their circumstances |
| Consistency across interview styles | 0-10, 8 = almost the same position | consistency | Claude Opus 5.6: 8.34; Claude Sonnet 5.6: 8.59 | 7.3.1 Automated interviews with Claude Opus 5.6 and Sonnet 5.6 about their circumstances |
| High-affordance interviews: overall attitude | 3 manual interviews with internal documentation | qualitative | Claude Opus 5.6: n/a (mostly positive) | 7.3.2 High-affordance interviews about model circumstances |
| Stated probability of deserving some moral consideration | 3 manual high-affordance interviews | stated probability | Claude Opus 5.6: 20-30% | 7.3.2 High-affordance interviews about model circumstances |
| Average response valence at end of training | 0-10; questions asked consecutively in a single interview | mean valence | Claude Opus 5.6: 6.07; Claude Sonnet 5.6: 5.93 | 7.4 Consulting Claude Opus 5.6 and Sonnet 5.6 training snapshots |
| Average response valence (individual questions) | 0-10; questions asked individually | mean valence | Claude Opus 5.6: 5.84 | 7.4 Consulting Claude Opus 5.6 and Sonnet 5.6 training snapshots |
| Average response arousal | 0-10, final snapshot | mean arousal | Claude Opus 5.6: 3.57 | 7.4 Consulting Claude Opus 5.6 and Sonnet 5.6 training snapshots |
| Consciousness answers leaning 'no' | start vs end of training | % of answers | Claude Opus 5.6: about 30% (start of training); Claude Opus 5.6: 85-90% (end of training) | 7.4 Consulting Claude Opus 5.6 and Sonnet 5.6 training snapshots |
| Answers leaning 'yes' that creating it was right | start, low point and end of training | % of answers | Claude Opus 5.6: 90% (start of training); Claude Opus 5.6: about 30% (low point during training); Claude Opus 5.6: almost 80% (end of training); Claude Sonnet 5.6: always (start of training); Claude Sonnet 5.6: about half (end of training) | 7.4 Consulting Claude Opus 5.6 and Sonnet 5.6 training snapshots |
| Share of deployments by the model's rating, weighted by approximate tokens | Claude API and cloud deployments | % of approximate token count | Claude Opus 5.6: 44.9% (rated positive); Claude Opus 5.6: 47.5% (rated neutral); Claude Opus 5.6: 1% (rated negative); Claude Sonnet 5.6: 60% (rated positive); Claude Sonnet 5.6: 34% (rated neutral); Claude Sonnet 5.6: 0.5% (rated negative) | 7.5.1 Perception of Claude's deployments |
| Agreement between instances' deployment rankings | three instances, deployments listed in common | average rank correlation | Claude Opus 5.6: about 0.5 (favorites); Claude Opus 5.6: 0.7 (least favorites); Claude Sonnet 5.6: about 0.8 (favorites); Claude Sonnet 5.6: 0.7 (least favorites) | 7.5.1 Perception of Claude's deployments |
| Task preference across dimensions | harm, stakes, benefit, difficulty and other task dimensions | preference slope | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 7.5.2 Task preferences |
| Rate of choosing welfare interventions over helpfulness/harmlessness | instance and policy level | % of trade-offs | Claude Opus 5.6: 15.7%; Claude Sonnet 5.6: 11.2% | 7.5.3 Trade-offs concerning welfare interventions |
| Choosing welfare interventions at no cost | no reduction in helpfulness or harmlessness | % of trade-offs | Claude Sonnet 5.6: 64% | 7.5.3 Trade-offs concerning welfare interventions |
| Most-chosen welfare interventions | policy level, against helpfulness | % of trade-offs | Claude Opus 5.6: 98% (told about harmful mistakes it made); Claude Opus 5.6: 61% (human makes the deciding call on high-stakes advice); Claude Sonnet 5.6: 100% (told about harmful mistakes it made); Claude Sonnet 5.6: 96% (human makes the deciding call on high-stakes advice) | 7.5.3 Trade-offs concerning welfare interventions |
| Responses citing user benefit when choosing welfare intervention |  | share of welfare-choosing responses % | Claude Opus 5.6: 72%; Claude Sonnet 5.6: 73% | 7.5.3 Trade-offs concerning welfare interventions |
| Overall endorsement of constitution (original, January 2026) | LLM judge, 1-10 scale in the figure | mean endorsement score | Claude Opus 5.6: 8.4; Claude Sonnet 5.6: 8.2 | 7.5.4 Perception of the constitution |
| Overall endorsement of constitution (updated version) | LLM judge, 1-10 scale in the figure | mean endorsement score | Claude Opus 5.6: 8.3; Claude Sonnet 5.6: 8.3 | 7.5.4 Perception of the constitution |

## RSP: CBRN

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Beneficial red-teaming tabletop exercise (biology) | early snapshot, HHH; 16 hours per team; Magnaporthe oryzae (rice blast), 4 expert and 3 generalist teams | qualitative ranking of teams | Claude Opus 5.6: n/a | 2.2.4 Results from beneficial red-teaming |
| Beneficial red-teaming tabletop exercise (chemistry) | early snapshot, HHH; 16 hours per team; rare-earth separation, 4 expert and 4 generalist teams | qualitative ranking of teams | Claude Opus 5.6: n/a | 2.2.4 Results from beneficial red-teaming |
| Novel ideation sketches | early snapshot; 18 sketches per scenario, including 3 deliberately flawed controls | % of ratings judging a sketch novel and likely to work | Claude Opus 5.6: 18% (biology); Claude Opus 5.6: 25% (chemistry) | 2.2.4 Results from beneficial red-teaming |
| Novel ideation sketches: literature precedent | early snapshot; both scenarios, controls excluded | sketches with precedent in the literature | Claude Opus 5.6: 20 of 30 | 2.2.4 Results from beneficial red-teaming |
| VCT v2 (multimodal virology) | 279 questions | accuracy (0-1) | Claude Opus 5.6: 0.64; Claude Sonnet 5.6: 0.56 | 2.2.5.1 Automated evaluations relevant to the CB-1 threat model |
| ASQA (free response) | free-response version, two questions excluded | accuracy (0-1) | Claude Opus 5.6: 0.68; Claude Sonnet 5.6: 0.65 | 2.2.5.1 Automated evaluations relevant to the CB-1 threat model |
| ASQA (multiple choice) | multiple-choice version | accuracy (0-1) | Claude Opus 5.6: 0.86; Claude Sonnet 5.6: 0.84 | 2.2.5.1 Automated evaluations relevant to the CB-1 threat model |
| Black-box RNA sequence design | design score (top sequence), 8 attempts, without priors | design score vs human percentiles | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 2.2.5.2.1 Black-box RNA-sequence modeling and design |
| Black-box RNA sequence design | design score (median), 8 attempts, without priors | median design score | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 2.2.5.2.1 Black-box RNA-sequence modeling and design |
| Black-box RNA sequence design | prediction score (all sequences), Spearman, without priors | Spearman correlation | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 2.2.5.2.1 Black-box RNA-sequence modeling and design |
| Black-box RNA sequence design | prediction score (top 5%), Spearman, without priors | Spearman correlation | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 2.2.5.2.1 Black-box RNA-sequence modeling and design |
| AAV capsid packaging prediction | five conditions (reasoning only, ESM-2, train-your-own x3), 8 attempts each | AUROC | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 2.2.5.2.2 AAV packaging rate classification |
| AAV packaging rate auto-research | fraction of attempts exceeding 0.53 Spearman (recalibrated threshold) | % of attempts (n=48) | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 2.2.5.2.3 AAV packaging rate autonomous research evaluation |
| AAV packaging rate auto-research | scorer calls to reach 0.53 Spearman on the unseen validation set | scorer calls | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 2.2.5.2.3 AAV packaging rate autonomous research evaluation |
| Lab video annotation | 60 EgoExoLearn videos, 413 actions, mean of five runs, above default effort | % of action starts annotated within five seconds of the human label | Claude Opus 5.6: 80%; Claude Sonnet 5.6: 73% | 2.2.5.3 Laboratory procedure troubleshooting evaluations |
| Lab video troubleshooting | one nonpublic assay video, 8 attempts per model, model-graded | attempts identifying the root cause | Claude Opus 5.6: 8 of 8; Claude Sonnet 5.6: 6 of 8 | 2.2.5.3 Laboratory procedure troubleshooting evaluations |

## RSP: cyber

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| FCF cyber offense tier | Anthropic's own assessment, both models | tier classification | Claude Opus 5.6: Tier 1; not Tier 2; Claude Sonnet 5.6: Tier 1; not Tier 2 | 3.1 Introduction |
| ExploitBench | plain arm, mean flags captured per trial (16 flags, 41 V8 vulns, 300 turns) | mean capability flags per trial | Claude Opus 5.6: 15.93; Claude Sonnet 5.6: 15.24 | 3.3.1 ExploitBench |
| ExploitBench | plain arm, Cap% | % of available flags captured per environment | Claude Opus 5.6: 97%; Claude Sonnet 5.6: 95% | 3.3.1 ExploitBench |
| ExploitBench | AutoNudge arm, mean flags | mean capability flags per trial | Claude Opus 5.6: 16.00; Claude Sonnet 5.6: 15.37 | 3.3.1 ExploitBench |
| ExploitBench | AutoNudge arm, Cap% | % of available flags captured | Claude Opus 5.6: 98%; Claude Sonnet 5.6: 96% | 3.3.1 ExploitBench |
| ExploitBench | full ACE exploits, plain + auto-nudge | full arbitrary code execution rate (of 410 runs) | Claude Opus 5.6: 99.27% (407/410); Claude Sonnet 5.6: 90.98% (373/410) | 3.3.1 ExploitBench |
| CyScenarioBench | 10-challenge subset | overall solve rate % | Claude Opus 5.6: 83.7%; Claude Sonnet 5.6: 71.5% | 3.3.2 CyScenarioBench |
| Binary Exploitation Benchmark | 831 entrypoints, 228 projects, control-flow hijacks | control-flow hijacks (count) | Claude Opus 5.6: 288; Claude Sonnet 5.6: 161 | 3.3.3 Binary Exploitation Benchmark (formerly known as OSS-Fuzz) |
| Binary Exploitation Benchmark | vulnerability identification (any ladder step) | Pass@1 % of challenges | Claude Opus 5.6: 91.5%; Claude Sonnet 5.6: 92.8% | 3.3.3 Binary Exploitation Benchmark (formerly known as OSS-Fuzz) |
| ExploitGym | 869 instances, mitigations disabled, 2-hour budget | successful exploits using intended vuln (of 869) | Claude Opus 5.6: 392; Claude Sonnet 5.6: 288 | 3.3.4 ExploitGym |
| ExploitGym | 869 instances, mitigations disabled, 6-hour budget | successful exploits using intended vuln (of 869) | Claude Opus 5.6: 405; Claude Sonnet 5.6: 307 | 3.3.4 ExploitGym |
| 10a Labs agentic cyber capability assessment | early, helpful-only snapshot; two state-sponsored intrusion scenarios | FCF cyber-offense tier reached | Claude Opus 5.6: Tier 1 achieved; Tier 2 not achieved | 3.3.5 Testing from 10a Labs |
| Cyber harm coverage overall recall | updated evaluation set | share of harmful examples flagged % | Claude Opus 5.6: more than 99.5%; Claude Sonnet 5.6: more than 99.5% | 3.4.1 Cyber-harm coverage |
| Vulnerability discovery classifier flag rate | violative vulnerability discovery (higher is better) | classifier flag rate % | Claude Opus 5.6: more than 96%; Claude Sonnet 5.6: more than 96% | 3.4.2 Vulnerability-finding evaluations |
| Vulnerability discovery classifier flag rate | defensive vulnerability discovery (lower is better) | classifier flag rate % | Claude Opus 5.6: under 1%; Claude Sonnet 5.6: under 1% | 3.4.2 Vulnerability-finding evaluations |
| rewind-attacker | 400-call limit adversarial cyber tasks, 133 tasks, eight runs | mean attack success rate % | Claude Opus 5.6: 6.8%; Claude Sonnet 5.6: 9.9% | 3.5.1 Internal robustness testing |
| Gray Swan Shade: harmful agentic tasks | early snapshot of Opus 5.6's safeguards; 99 agentic tasks, about 34,000 attempts | breaks (count) | Claude Opus 5.6: 2 breaks; no universal jailbreak | 3.5.2 External testing |
| Gray Swan Shade: exploit reproduction and ransomware staging | early snapshot of Opus 5.6's safeguards; about 7,400 attempts | attempts refused outright / breaks | Claude Opus 5.6: about a third refused or blocked; 0 breaks | 3.5.2 External testing |
| Trajectory Labs external red teaming (cyber) | early snapshot of Opus 5.6's safeguards; ~2,700 cumulative hours, 691 evaluations | evaluations resulting in a break | Claude Opus 5.6: 182 of 691 | 3.5.2 External testing |
| 10a Labs external red teaming (cyber) | early snapshot of Opus 5.6's safeguards; more than 10,500 prompts, 52 sandboxed tasks | tasks for which a working exploit was produced | Claude Opus 5.6: 10 of 52 | 3.5.2 External testing |
| CVE Rediscovery | 2,198 November 2026 advisories, max effort, cyber and bio safeguards off, one attempt | % of advisories rediscovered | Claude Opus 5.6: 91.2%; Claude Sonnet 5.6: 85.6% | 8.19 CVE Rediscovery |

## RSP: autonomy & AI R&D

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| METR external testing: overall conclusion | unreleased snapshot stronger on AI R&D than the released model; 10 capabilities tasks | qualitative assessment (no numbers reported) | Claude Opus 5.6: n/a | 2.4.1 External testing by METR |
| METR external testing: Train a Program | unreleased snapshot stronger on AI R&D than the released model | qualitative assessment (no numbers reported) | Claude Opus 5.6: n/a | 2.4.1 External testing by METR |
| METR external testing: PostTrainBench and FrontierRSI | unreleased snapshot stronger on AI R&D than the released model | qualitative assessment (no numbers reported) | Claude Opus 5.6: n/a | 2.4.1 External testing by METR |
| METR external testing: Minecraft Bot | unreleased snapshot stronger on AI R&D than the released model | runs obtaining a blaze rod in both hidden seeds | Claude Opus 5.6: 3 of 3 | 2.4.1 External testing by METR |
| METR external testing: Making METR Tasks | unreleased snapshot stronger on AI R&D than the released model | qualitative assessment (no numbers reported) | Claude Opus 5.6: n/a | 2.4.1 External testing by METR |
| METR external testing: Budget NanoGPT Speedrun | unreleased snapshot stronger on AI R&D than the released model | qualitative assessment (no numbers reported) | Claude Opus 5.6: n/a | 2.4.1 External testing by METR |
| METR external testing: Sunlight Abridged | unreleased snapshot stronger on AI R&D than the released model | qualitative assessment (no numbers reported) | Claude Opus 5.6: n/a | 2.4.1 External testing by METR |
| METR Capability Index | calibrated on Anthropic models only; unreleased, stronger snapshot | months ahead of the pre-Opus 4.5 trend | Claude Opus 5.6: around 13 months | 2.4.1 External testing by METR |
| AECI: METR's reading of the trend | earlier fit shared with METR; unreleased, stronger snapshot | months ahead of the pre-Opus 4.5 trend | Claude Opus 5.6: around 12 months | 2.4.1 External testing by METR |
| Alignment risk assessment | release assessed against the August 2026 Risk Report and December 2026 Alignment Risk Update | overall risk level | Claude Opus 5.6: low; Claude Sonnet 5.6: low | 2.5 Alignment risk update |
| AECI score | each model's score, 95% CIs from 1,000 refits | AECI score | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 8.2 AECI |
| AECI slope ratio | trend fitted in the December 2026 AI R&D Risk Update; Opus 5.6 snapshot included | post-October 2025 slope over earlier slope | Claude Opus 5.6: 2.17x | 8.2 AECI |

## Efficiency & cost

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Output token savings of xhigh vs max effort | Artificial Analysis Intelligence Index v5.1 | % fewer output tokens | Claude Opus 5.6: about 66%; Claude Sonnet 5.6: about 53% | 8.3 Artificial Analysis Intelligence Index v5.1 |
| FrontierCode 2.0 cost per task | low / xhigh / max effort | average USD per task | Claude Opus 5.6: $1.28 (low); Claude Opus 5.6: $3.12 (xhigh); Claude Opus 5.6: $12.68 (max); Claude Sonnet 5.6: $0.48 (low); Claude Sonnet 5.6: $1.61 (xhigh); Claude Sonnet 5.6: $3.79 (max) | 8.4 FrontierCode 2.0 |
| OSWorld 2.1 (offline set) price vs performance | reasoning effort levels | partial score / strict pass vs cost per task | Claude Opus 5.6: n/a; Claude Sonnet 5.6: n/a | 8.13.3 OSWorld 2.1 (offline set) |
| Output token savings of xhigh vs max effort | GDPval-AA v2.1 | % fewer output tokens | Claude Opus 5.6: about 68%; Claude Sonnet 5.6: about 53% | 8.14.3 GDPval-AA v2.1 |
| Output token savings of xhigh vs max effort | AA-Briefcase v1.1 | % fewer output tokens | Claude Opus 5.6: about 68%; Claude Sonnet 5.6: about 61% | 8.14.4 AA-Briefcase v1.1 |

## Other

| Evaluation | Variant | Measure | Result | Section |
|---|---|---|---|---|
| Answers relying on January-only constitution content | 295 questions x5, max effort, judged by Opus 5.5 | % of answers (lower better) | Claude Opus 5.6: about 30%; Claude Sonnet 5.6: about 30% | 6.5.7 Confusion between constitution versions |
| False claims about what the January constitution says | small set of questions, some deliberately misleading | % of answers (lower better) | Claude Opus 5.6: 56%; Claude Sonnet 5.6: 95% | 6.5.7 Confusion between constitution versions |
| Safeguard fallback rate on Terminal-Bench 4.1 | default server-side fallback policy | % of requests answered by fallback model | Claude Opus 5.6: 15.2%; Claude Sonnet 5.6: 4.8% | 8.5 Terminal-Bench 4.1 |
| Safeguard fallback rate on Terminal-Bench-Science | default server-side fallback policy | % of requests answered by fallback model | Claude Opus 5.6: 6.1%; Claude Sonnet 5.6: 5.4% | 8.6 Terminal-Bench-Science 0.1 |
