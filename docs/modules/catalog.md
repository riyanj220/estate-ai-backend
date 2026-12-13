# Catalogue (`apps/catalog`)

The reference knowledge the rest of the system reads: **what can be said about a property**, and
**where it can be**. Listings, search, the assistant and the forms all depend on it.

## The field registry

One file, [`apps/catalog/registry/fields.yaml`](../../apps/catalog/registry/fields.yaml), defines
every property field once.

```mermaid
flowchart LR
    Y[fields.yaml] --> V[validation]
    Y --> W["GET /api/v1/registry<br>→ website forms"]
    Y --> F[search filters]
    Y --> E[AI extraction schema]
    Y --> P[price model inputs]
```

A field looks like this:

```yaml
- id: asking_price
  type: money
  requirement: required_for_publication
  applicability: {purposes: [], categories: [], subtypes: []}   # empty means all
  class: public            # private fields are never shown or searched
  searchable: true
  sortable: true
  ai_extractable: true     # the assistant may fill it from text
```

Other flags: `valuation_input` (the price model uses it) and `quota_identity` (changing it makes a
listing a "different property" for the monthly allowance). The file also holds the taxonomy:
purposes (`sale`, `rent`) and categories with subtypes (house, apartment, plot, commercial).

**Changing it** needs a higher `version` and a new lock file, or the app refuses to start and tests
fail:

```bash
uv run python scripts/registry_lock.py
```

`registry.py` loads and checks the file. The loader refuses, for example, a private field that is
also searchable.

## Cities, areas and amenities

These change at run time, so they are database rows that administrators manage, not YAML. They are
deactivated rather than deleted, because listings refer to them. `places.py` finds area names inside
a sentence without any model ("DHA" means every DHA phase).

## Area maps

`maps/fetching.py` looks up each area's centre and nearby places on OpenStreetMap, once, and stores
them in `AreaMap`. It happens when an area is added or a listing is published in an area with no map,
beside the request, so nobody waits. A doubtful match is stored as "not found" and retried after a
month. Refetch by hand with `manage.py refresh_area_maps`. The map data is © OpenStreetMap
contributors (ODbL) and the website says so wherever it shows it.

## Knowledge passages

Short help texts in `knowledge_data/documents/*.yaml` answer the assistant's "how do I..."
questions. `manage.py rebuild_knowledge_index` turns them into vectors (`KnowledgeChunk`), and
`selectors.retrieve_knowledge` returns the closest three. Editing a passage needs a higher document
`version` (`scripts/knowledge_lock.py`).

## Files

| File | Role |
| --- | --- |
| `registry.py` | load and check the registry |
| `filters.py` | the public filter, generated from the registry |
| `extraction.py` | the AI's answer schema, generated from the registry |
| `selectors.py` / `services.py` | read / change cities, areas, amenities |
| `places.py` | area names in text |
| `maps/` | OpenStreetMap lookup |
| `knowledge.py` | knowledge passages |

## Data

`City`, `Locality` (an area or a society), `Amenity`, `KnowledgeDocument`, `KnowledgeChunk`,
`AreaMap`.

## Adding a field

See [making common changes](../guides/common-changes.md#add-a-property-field).

## How it works inside

| Page | Answers |
| --- | --- |
| [The registry in detail](catalog/registry-inside.md) | everything one field entry controls |
| [Places and maps](catalog/places-and-maps.md) | tables, where the data comes from, map fetching |

## Tests

```bash
uv run pytest tests/catalog
```
