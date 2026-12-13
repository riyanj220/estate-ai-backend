# Cities, areas, amenities and maps

## Where they are stored

| Table | Holds | First filled by |
| --- | --- | --- |
| `City` | name, active | migration `0002` (Karachi) |
| `Locality` | area of a city, its kind | migration `0004` |
| `Amenity` | code, label, kind, group, order | migration `0006` |
| `AreaMap` | centre, up to 3 mosques, parks, schools, hospitals and gyms within 1,500 m | migration `0009` |
| `KnowledgeDocument`, `KnowledgeChunk` | the [knowledge base index](../assistant/knowledge-base.md) | `rebuild_knowledge_index` |

So a fresh database already knows Karachi, and its maps work offline: they are loaded from the
committed `maps/snapshot.json` (70 areas).

## Finding an area name in a sentence

`places.py`, no model: the text is split into words and compared with every active area name, allowing
for spacing and punctuation. "DHA" alone matches every DHA phase; in a long sentence only a clear
whole name counts.

## Fetching a map

```mermaid
flowchart LR
    T["area added or renamed,<br>or a listing published there"] --> B[background thread] --> N[Nominatim:<br>find the centre] --> O[Overpass:<br>what is around] --> D[(AreaMap)]
```

- One request at a time, at most one a second (the free services' rule).
- A match must be a place or area within 60 km of the city, so a shop with the same name is ignored.
- Not found is retried after 30 days; a missing places list after a day.
- Refetch: `manage.py refresh_area_maps`. Switch off: `AREA_MAPS_FETCH`.

The website draws a circle of about 600 m around the centre, never a property's exact position. Map
data © OpenStreetMap contributors (ODbL).
