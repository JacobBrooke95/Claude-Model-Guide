# AECI forecast model (aeci-v1, draft before review)

Forecasts Anthropic's capability index on the scale of Anthropic's post of 2026-12-04: the internal frontier, the released frontier and the next release in each family. Methods, pre-registration and every backtest table: [METHODS.md](METHODS.md).

```
python3 capability/aeci/run.py            # everything (~1.5 min)
python3 capability/aeci/run.py --check    # outputs current? strict JSON, ordered quantiles, frozen predictions
python3 -m pytest capability/aeci/tests -q
python3 capability/aeci/grade.py          # grade frozen predictions once values are published
```
