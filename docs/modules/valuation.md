# Price estimates (`apps/valuation`)

An estimated value for a property, what pushes it up or down, and a five-year forecast. It is the
project's **own machine-learning model**, not a language model.

> **The training data is synthetic.** There is no open Karachi sales data, so the numbers are
> illustrative. They are not a valuation.

## What can be estimated

Properties **for sale** in Karachi: houses, apartments and residential plots, in covered areas, with
a known size. Anything else gets a short reason instead of a number (`supportability.py`).

## From training to a number

```mermaid
flowchart LR
    G[generator<br>15,000 synthetic sales] --> T[training] --> A[model file + manifest]
    A -->|register, with its hash| DB[(ValuationModelVersion)]
    L[listing] --> F[features] --> M[model] --> E[(PriceEstimate)]
    A --> M
```

- The committed model is in `data/artifacts/`. On a held-out fifth it is off by about 10% on
  average, against 14 to 17% for simple "average of the area" guesses.
- The file is a pickle, so it is loaded **only if its SHA-256 matches** the registered one.
- Inputs come only from registry fields marked `valuation_input`. The asking price and address can
  never reach the model (`features.py`).

## When estimates are computed

Publishing, or changing something that affects price, emits an event; the estimate is computed in the
background so nobody waits. An owner can also ask from the draft, or for details they type in.

## What the buyer sees

| Part | How | File |
| --- | --- | --- |
| Value | the model's answer | `services.py` |
| Compared with asking price | above, near or below | `comparison.py` |
| What moves it | the model is asked again with one detail swapped for a typical one | `drivers.py` |
| Five-year forecast | the area's own learnt trend applied to the value, with a low and high | `forecasting.py`, `data/trends.py` |

Drivers are the model's reaction, not market facts, and do not add up to a total. The forecast was
back-tested on synthetic history (about 4% error predicting three years ahead, against 6% for fixed rates).

## How it works inside

| Page | Answers |
| --- | --- |
| [Training data and model](valuation/data-and-model.md) | the price formula, the features, the model files |
| [Estimates and forecast](valuation/estimates-and-forecast.md) | when computed, what is stored, how drivers and forecast work |

## Retraining

```bash
uv run python manage.py train_valuation_model --model-version 2
uv run python manage.py register_valuation_model
uv run python manage.py train_price_trends
```

`data/localities.yaml` holds each area's assumed tier and base rate. Changing it, or the features,
means a new version and a new model. `export_valuation_dataset` writes the data to CSV for reading.

## Files

`services.py` · `selectors.py` · `features.py` · `model_store.py` · `supportability.py` ·
`comparison.py` · `drivers.py` · `forecasting.py` · `data/` (data and training). Tables:
`ValuationModelVersion`, `PriceEstimate`.

## Tests

```bash
uv run pytest tests/valuation
```
