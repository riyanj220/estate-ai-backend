# From a sentence to filters

`POST /api/v1/public/search` with `{query, previous?}`, each up to 500 characters.
[`services.interpret_query`](../../../apps/search/services.py), then
[`interpretation.interpret`](../../../apps/search/interpretation.py).

## What the model receives

- fixed instructions, plus **the list of known cities and areas**, so that "ڈی ایچ اے" or a misheard
  word can be written the way the catalogue spells it
- the redacted request (and the earlier one, when refining: "cheaper", "make it Clifton")
- a strict JSON schema generated from the field registry and the amenity list

## What it answers

For *"3 bed flat in Gulshan under 2 crore, quiet, near a park"*:

```json
{"purpose": null, "categories": ["apartment"], "subtypes": [], "city": null,
 "localities": ["Gulshan-e-Iqbal"],
 "numbers": [{"field": "bedrooms", "comparison": "unstated", "value": "3", "unit": null, "must": false},
             {"field": "asking_price", "comparison": "under", "value": "2", "unit": "crore", "must": false}],
 "marla_basis": null, "options": [], "amenities": [{"code": "nearby_park", "must": false}],
 "unsupported": [], "meaning": "quiet", "understood": "...", "question": null}
```

The model reports numbers **as said**. It never does arithmetic.

## What code does with it

| Step | Rule |
| --- | --- |
| Units | crore, lakh, marla, kanal, gaz are converted by code |
| A bare number | a price is a maximum, parking a minimum, rooms exact |
| Marla with no size stated | every basis (225 to 272.25 sq ft) is included, and the buyer is told |
| Strict or preference | price and area are always strict; rooms when compared ("at least"); others only with "must" |
| Places | matched to the catalogue by code; "DHA" means every DHA phase |
| Unsupported wishes | kept only if the words really occur in the request |
| Every parameter | must be accepted by the ordinary public filter, or it is dropped |
| Model sentences shown | at most 200 characters, no links or addresses |

The result is a set of **query parameters**, for example
`category=apartment&locality=<id>&bedrooms_min=3&bedrooms_max=3&asking_price_max=20000000&prefer_amenities=nearby_park`,
plus notices such as "Nearby facilities are seller-declared".

## Strict and preferred

A `prefer_` parameter never hides a listing. With `sort=relevance`, listings are ordered by how many
preferences they meet, then newest.

## Refusals and failures

An unreadable answer or an empty one tells the buyer to use the filters. Only the rate limit is an
error (`429`). Neither the request nor the answer is stored or logged; the log records only whether
the answer was clean, repaired or rejected.
