# The training data and the model

## The data is made by a formula

No open Karachi sales data exists, so [`data/generator.py`](../../../apps/valuation/data/generator.py)
writes **15,000 invented sales** from a fixed seed, the same every time:

```
price = area's rate per sq ft × size × type × size discount × property details × amenities × noise
```

| Factor | Assumption |
| --- | --- |
| Area's base rate | per locality, 71 of them in `data/localities.yaml`, grouped into four tiers |
| Type | house 1.0, apartment 0.75, residential plot 0.70 |
| Size | larger costs a little less per square foot |
| Homes | more rooms up, about 0.6% down per year of age, condition 0.85 to 1.08 |
| Plots | corner +10%, wider road up, undeveloped down to 0.70 |
| Amenities | +0.8% each |
| Noise | about ±10% |

A quarter of the optional details are left blank, as real sellers would. The model can only learn
what this formula puts in.

## Features

[`features.py`](../../../apps/valuation/features.py) is the one builder used for training **and** for
real listings, so they cannot drift apart. Twelve inputs: subtype, locality, log of area in square
feet, bedrooms, bathrooms, covered area, building age, condition, corner plot, road width,
development, number of amenities. A blank stays blank; the model handles it.

## The model

A scikit-learn `HistGradientBoostingRegressor` (boosted decision trees) predicting the **logarithm of
price per square foot**. 80% of the data trains it, 20% tests it.

| Method | Average error |
| --- | --- |
| the model | 9.7% (R² 0.98) |
| median rate of the locality and type | 13.9% |
| median rate of the locality | 17.2% |

Training writes nothing if the error is above 20%.

## Files and registration

| File in `data/artifacts/` | Holds |
| --- | --- |
| `karachi-sale-price-1.pkl` | the trained model and its locality list (committed, 600 KB) |
| `karachi-sale-price-1.json` | seed, data hash, library version, metrics, **SHA-256 of the pkl** |
| `price-trends-1.json` | each locality's price history and growth |

`register_valuation_model` records the version and hash in `ValuationModelVersion`. At run time the
newest registered version is loaded, only if the file's bytes still match the hash.
