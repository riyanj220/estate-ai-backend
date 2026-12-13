# Area maps

A Listing's map shows its **locality**, never its address: a circle around the area's centre and the mosques, schools, hospitals,
parks and gyms found near it. The data is OpenStreetMap's (© OpenStreetMap contributors, ODbL).

Each locality's map is stored in the database (`catalog.AreaMap`) and served by `GET /api/v1/public/areas`.

**Where maps come from**
- The seeded Karachi localities are filled by a migration (`apps/catalog/maps/snapshot.json`), with no fetching.
- A map is fetched by itself, beside the request, when an administrator adds or renames a locality, and when a Listing is published
  in a locality that has none. It needs internet; if the services cannot be reached, nothing is stored and it is tried again next time.
  If only the nearby places cannot be had (that service is often busy), the circle is shown without them and they are tried again
  after a day.
- `uv run python manage.py refresh_area_maps` fetches every missing one (`./app update` runs it for the hosted database).
  `--name "Clifton"` fetches one again.

**When there is no map**
A result is only kept when it is a place or an area (not a road or a shop of the same name) within 60 km of its city. Otherwise the
locality is marked `not_found`, the pages show no map for it, and it is looked for again after 30 days.

Only locality and city names are sent to OpenStreetMap, at most one request a second. `AREA_MAPS_FETCH=0` turns fetching off.
The map pictures (tiles) are still loaded by the viewer's browser from OpenStreetMap.
