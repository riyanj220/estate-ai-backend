# Estimates, drivers and forecast

## When one is computed

```mermaid
flowchart LR
    P[listing published] --> S[background worker]
    C[price-related edit] --> S
    O[owner asks] --> N[computed now]
    V[signed-in viewer,<br>none stored] --> N
    S & N --> DB[(PriceEstimate)]
```

A visitor never triggers a computation; they see a stored one or nothing. Only publicly visible
listings are estimated automatically.

## What is stored

Table `valuation_priceestimate`, one row per computation:

| Column | Holds |
| --- | --- |
| `account_id`, `listing_id` | owner; no listing id for typed-in details |
| `model_version`, `feature_schema_version` | which model |
| `inputs`, `inputs_sha256` | exactly what the model saw; if the listing no longer matches, the row is not used |
| `value` | rupees |
| `drivers` | `[{"factor": "locality", "percent": "34.2"}, ...]` |
| `forecast` | the forecast at that time (served figures are recalculated on read) |

Rows go when the listing is deleted or the account closed; typed-in ones after 90 days.

## Drivers: "what moves this price"

For each detail the listing states, the model is asked again with only that detail set to a typical
value (age 20, condition good, road 30 ft, 4 amenities...; the location against the middle locality).
The difference is that detail's effect. The six largest above 1% are shown.

## The five-year forecast

Trees cannot predict beyond the years they saw, so the trend is a separate calculation
([`data/trends.py`](../../../apps/valuation/data/trends.py)):

```mermaid
flowchart LR
    H[40,000 invented sales<br>2018-2026] --> R[regression removes<br>what the property is] --> I[price index per<br>locality and year] --> L[fit a line:<br>yearly growth + wobble]
```

- A locality with few sales leans towards the city's year; its growth is blended 70/30 with its
  tier's.
- **Base** = estimate grown at that rate. **Low and high** widen with the wobble and with the years
  (about 80% of outcomes).
- The past five years shown are the same index applied backwards.

Back-test: learning only up to 2023 and predicting 2026 missed by 4.0% on average, against 6.1% for
fixed assumed rates and 22% for "no change". All on invented history.

## Asking price verdict

Within 5% of the estimate is "about equal", otherwise above or below. A per-unit price is multiplied
by the area first; rentals have no verdict.
