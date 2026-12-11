# Valuation: synthetic data, model and forecast parameters (FR-77, AD-12)

**All data here is synthetic.** The base rates, multipliers, noise and growth rates were invented for this project. The
reported accuracy shows that the pipeline works on that synthetic data; it says nothing about the real Karachi market
(SM-4a). Estimates approximate asking prices, not transaction prices.

## What is covered

- Sale only; (Category, Subtype) pairs (House, House), (Apartment, Apartment), (Plot, Residential Plot). Commercial
  Plot, Plot File, Shop and Office are not covered. Purpose and supportability are judged by the caller (Story 4.3).
- Karachi only: all 71 localities seeded by `catalog` migration `0004`, matched by name. A locality added or renamed
  later is not covered until the model is retrained.
- Marla and kanal areas need a marla basis.

## Where things live (`apps/valuation`)

| File | Content |
| --- | --- |
| `data/localities.yaml` | tier and base rate of each locality (versioned) |
| `data/generator.py` | the synthetic dataset |
| `data/training.py` | split, model, metrics, gate |
| `data/sales.py` | the synthetic sales history |
| `data/trends.py`, `data/artifacts/price-trends-1.json` | the learnt locality trends and their test |
| `forecasting.py` | applies a trend to an estimate |
| `data/forecast_v1.yaml`, `data/forecast.py` | the old fixed rates, kept as the comparison |
| `data/artifacts/` | committed model (`.pkl`) and its manifest (`.json`) |
| `features.py` | the one feature builder (training and inference) |
| `model_store.py` | artifact paths and hash-checked loading |

## Dataset assumptions

15 000 rows, seed `20261127`, Python's `random` only (no download, nothing stored: it is regenerated). Subtypes rotate
evenly; the locality is uniform. The manifest records the SHA-256 of the dataset the model was trained on.

`price = base_rate(locality) x area_sqft x subtype x size x attributes x amenities x noise`, rounded to PKR 1 000.

| Factor | Assumption |
| --- | --- |
| Base rate (PKR per sq ft) | per locality in `localities.yaml`: premium 24 000 to 38 000, upper_mid 14 500 to 21 000, mid 8 500 to 14 500, affordable 3 500 to 8 000 |
| Subtype | house 1.00, apartment 0.75, residential plot 0.70 |
| Size | `(area / typical) ^ -0.08`; typical 2 160 sq ft (house, plot), 1 300 (apartment) |
| Areas | apartment 450 to 3 550 sq ft; house 80 to 2 000 sq yd; plot 80 to 2 000 sq yd; 15% of houses and plots stated in marla (basis 225, 250 or 272.25) |
| Bedrooms | typical count from the area; +/-2% per bedroom above or below it |
| Bathrooms | +/-1% per bathroom above or below the bedroom count |
| Age | 0 to 40 years, -0.6% per year |
| Condition | new 1.08, excellent 1.04, good 1.00, needs renovation 0.85 |
| Covered area | around 1.2 x area (house), 0.85 x (apartment); `(ratio / typical) ^ 0.2` |
| Corner plot | 1.10 (15% of plots) |
| Road width | `(feet / 30) ^ 0.08` |
| Development | developed 1.00, partially 0.85, undeveloped 0.70 |
| Amenities | +0.8% per present amenity (0 to 8) |
| Noise | log-normal, sigma 0.10 |
| Missing values | each recommended field is blank in 25% of rows, although it still moved the price |

The generator and split were not tuned to improve the metrics (SM-C2).

To read the rows, export them as CSV (blank cell = not stated; `split` marks the held-out rows):

```bash
uv run python manage.py export_valuation_dataset
```

The file is written to `exports/valuation_dataset.csv` (not committed).

## Features (feature schema version 1)

Only registry fields flagged `valuation_input` are read (`features.SOURCE_FIELDS`, guarded by
`tests/valuation/test_features.py`); the private address, phone and Asking price are never read. Registry version 11
flagged `subtype` and `locality` for this.

| Feature | From |
| --- | --- |
| subtype, locality (categorical) | `subtype`, `locality` (name) |
| log_area_sqft | `area_value`, `area_unit`, `marla_basis` |
| bedrooms, bathrooms, covered_area_sqft | same ids |
| building_age (from 2026) | `construction_year` |
| condition, development (ordinal) | `condition`, `development_status` |
| corner_plot, road_width_ft | same ids |
| amenity_count | `amenities` (number marked present) |

Missing optional values stay missing (the model handles them). `plot_width`, `plot_depth` and `frontage_ft` are flagged
but unused (the area covers the first two; frontage applies to shops only).

## Model and evaluation

scikit-learn `HistGradientBoostingRegressor` (300 trees, 15 leaves, learning rate 0.08) predicting log price per square
foot. 80/20 split by the same seed; metrics are on the total price of the 3 000 held-out rows. Baselines are the median
training price per square foot times the area, grouped by locality (SM-4a) and, as a harder check, by locality and
subtype. Gate: MAPE at most 20% and below both baselines, else nothing is written.

Version 1 (trained with scikit-learn 1.9.1; artifact 615 KB, in git), on the synthetic held-out rows:

| Predictor | MAE (PKR) | MAPE | R² |
| --- | --- | --- | --- |
| Model | 3 985 267 | 9.74% | 0.978 |
| Baseline: locality | 6 979 649 | 17.17% | 0.934 |
| Baseline: locality and subtype | 5 883 160 | 13.87% | 0.948 |

Log-normal noise of sigma 0.10 alone puts the best possible MAPE near 8%.

## Registering, loading, retraining

```bash
uv run python manage.py register_valuation_model          # after migrate; idempotent
uv run python manage.py train_valuation_model --model-version 2   # writes data/artifacts/
```

- The artifact is committed, so a deploy needs no training: migrate, then register.
- `ValuationModelVersion` records name, version, feature-schema version, metrics, training time and the artifact's
  SHA-256. `selectors.current_model()` is the highest registered version for this code's feature schema.
- A pickle can run code, so `selectors.load_model` unpickles only bytes whose SHA-256 equals the registered one. The
  hash protects against a changed or damaged file; whoever can commit to the repository or write the database is trusted.
- The scikit-learn version must equal the training one (`uv.lock` pins it). Upgrading it means retraining as a new
  version, in the same change.
- To retrain: change the data or code, train the next version, commit both files, register after deploying. Raise
  `FEATURE_SCHEMA_VERSION` if features change. A registered version never changes its artifact.

## The 5-year forecast (version 2): trends learnt from sales

**The sales history is synthetic** (`data/sales.py`, seed `20261212`): 40 000 sales from 2018 to
2026. Each is a property like those of the price dataset, priced for today and moved back by its
locality's price level of that year. Every locality gets its own yearly growth (around 10% premium,
9% upper_mid, 7.5% mid, 6% affordable, spread 2.5 points), a swing shared by the city (slow
2019-2020, boom 2021-2022, cooling 2023) and noise of its own.

**Training** (`data/trends.py`, `python manage.py train_price_trends`, artifact
`data/artifacts/price-trends-1.json`):

1. A linear regression explains the log price per square foot by the property's details, its
   locality and the year, which separates price movement from a change in what happened to sell.
   The residuals per locality and year give each locality a price index.
2. A straight line through the log of that index is the locality's yearly growth (70% its own, 30%
   its tier's); how far the years stray from the line is its uncertainty.

The gradient boosting price model is not used for this: a tree model cannot predict beyond the
years it has seen.

**Test:** trained on sales up to 2023 only and asked about 2026, the average miss over the 71
localities is **4.0%**, against 6.1% for one assumed rate per tier (version 1,
`data/forecast_v1.yaml`) and 22.1% for "prices stay the same". It shows the method recovers trends
that are in the data; it says nothing about the real market.

**Served** (`forecasting.compute`): the past as the estimate moved back by the index, each of the
next five years as low, middle and high (middle = estimate x e^(growth x years); low and high span
about 80% and widen with the square root of the years), the past and expected yearly growth, and the
number of sales behind it. It is worked out when read, so older stored estimates show it too.

## Estimate requests (Story 4.3)

| Route (signed in, `X-CSRFToken`) | Body |
| --- | --- |
| `POST /api/v1/estimates` | `{purpose, category, subtype, fields: {...}}`; `fields` takes only the model inputs |
| `POST /api/v1/listings/{id}/estimate` | none; uses the saved Draft or Published Listing (the owner's recompute) |

Both answer `200` with `{status, estimated_value, currency, model_version, estimated_at, reason, message}`. `status` is
`available` (`estimated_value` is a PKR decimal string rounded to 1 000; `reason`, `message` null) or `unavailable`
(`estimated_value`, `model_version`, `estimated_at` null).

| `reason` | When |
| --- | --- |
| `rent_not_supported` | purpose is not sale |
| `type_not_supported` | not (house, house), (apartment, apartment) or (plot, residential_plot) |
| `locality_missing`, `locality_not_covered` | no locality; not a Karachi locality the model knows |
| `area_missing`, `marla_basis_unknown` | no area or unit; marla or kanal without a basis |
| `temporarily_unavailable` | no registered model, executor full, timeout or failure |

The first reason in that order wins. Errors: `400` (invalid or unaccepted values), `401` Visitor, `403` Suspended,
Deactivated or administrator, `404` not the account's own Listing, `409` own Listing that is Archived, Sold or Rented, `429` more
than 20 requests an hour per account (scope `estimates`; every attempt counts, both routes together).

- Inference (and the hash-checked load) runs on the heavy slots of the runtime executor, with a 20 second limit that
  only the cold first load approaches. `uv run pytest -m perf -s tests/perf/test_estimate_budget.py` checks p95 < 1 s.
- Each computation is in the AI request log (`price_estimate`, `local`, model and version, latency, outcome), with no
  content. Unsupported requests compute nothing and are not logged there.
- Each result is a `PriceEstimate` row: account, Draft id (null for entered attributes), model version,
  feature-schema version, value, and `inputs` (the non-private feature snapshot) with its SHA-256.
- Removal: `listing.deleted` removes a Draft's estimates after commit; the retention job `valuation.estimates`
  repairs missed ones and deletes estimates of entered attributes after 90 days.

The Draft preview (`GET /api/v1/listings/{id}/preview`, Story 4.4) carries `estimate`: `{estimated_value, currency,
model_version, estimated_at}` of the newest stored estimate of that Listing, or null when there is none or the saved
model inputs changed since. Reading it computes nothing. Publication never depends on an estimate.

## Estimates of published Listings (Stories 4.5 to 4.7)

- `listing.published` (also a republication) and `listing.model_inputs_changed` schedule the computation on the
  runtime executor's background worker after commit; the request never waits and no heavy slot is taken. A Listing that is not publicly visible is skipped (a Draft
  edit computes nothing). `VALUATION_BACKGROUND_ESTIMATES = False` (tests) runs it in the calling thread.
- Only an estimate whose snapshot hash matches the saved model inputs is shown. A full executor, a failure or a lost
  event leaves the Listing without one (unavailable, never stale) until it is repaired.
- `selectors.current_estimate` repairs: it computes a missing or outdated estimate for a signed-in reader. A Visitor
  only reads what is stored. The owner may recompute at any time (the `POST` above, same throttle).
- A new model version applies to estimates computed after it is deployed; stored ones are not rewritten.

`GET /api/v1/public/listings/{id}/estimate` is public (`404` unless publicly visible, `Cache-Control: no-store`). It
answers the estimate shape above plus:

| Key | Meaning |
| --- | --- |
| `asking_total` | total Asking price; a `per_unit` price times the area in its unit; null for rent |
| `comparison` | `{verdict, percent}`: the Asking price is `about_equal` (within 5% inclusive), `above` or `below` the estimate |
| `forecast` | `{horizon_years, low, base, high, annual_growth_percent, past_growth_percent, sales, history, projection}`; null whenever the estimate is unavailable |
| `can_recompute` | true for the signed-in owner |

No user-facing string may say "demo" or "demonstration" (SM-4c, `tests/architecture/test_no_demo_wording.py`; the
frontend has its own scan).

## Price drivers

`valuation/drivers.py` says what moves one estimate. For each detail the Listing states, the model prices the same
property with only that detail swapped for a typical one (condition "good", 20 years old, 4 amenities, a 30 ft road,
not a corner, developed, the usual rooms and covered area for its size); the locality is compared with the middle
locality the model covers. The percent is `own / swapped - 1`. Differences under 1% are left out, at most six are kept,
and they do not add up to a total. Size is held as it is. This explains the model's answer, trained on synthetic data;
it is not a statement about the market.

They are stored with the estimate (`PriceEstimate.drivers`) and returned by the public listing estimate. Estimates
stored earlier are filled by `manage.py explain_price_estimates` (`./app update` runs it); the value does not change.
