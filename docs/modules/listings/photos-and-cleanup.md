# Photos, views, favourites and clean-up

## Uploading a photo

```mermaid
flowchart LR
    U[file, max 5 MiB] --> V[decode and re-encode<br>off the request thread] --> L[lock, count and<br>storage cap] --> S[write file, rows,<br>revision+1]
```

- The file is checked from its bytes and **re-encoded**, which drops hidden data such as GPS
  ([rules](../kernel.md)).
- At most 10 photos. The first is the cover.
- The file goes to `users/<account>/listings/<listing>/<random name>`; only
  [`keys.py`](../../../apps/kernel/storage/keys.py) decides that. The database keeps one `MediaAsset`
  row (key, type, size, dimensions) and `ListingImage` points at it.
- If saving fails, the file is removed again.

## Showing a photo

Files are never public links. `GET /api/v1/listings/{id}/images/{image_id}` asks
`image_for_serving` each time: anyone for a public listing (cached 60 seconds), otherwise only the
owner or a reviewing administrator; everyone else gets `404`. The floor plan uses the same route.

## Views and favourites

- A view is counted once per browser per period; the owner and administrators are not counted. Only
  a hash of the browser is kept (`ListingViewBucket`), and a number per listing (`ListingViewCount`).
- Favourites are `SavedListing` rows, at most 500. One that stops being public shows as unavailable,
  with no details.

## Idle drafts (`retention.py`)

A draft untouched for 180 days gets a notice; 30 days later it is deleted with its photos, unless it
was opened or edited. If the notice could not be acted on in time, a new short grace period is given.
Published listings are never removed this way.
