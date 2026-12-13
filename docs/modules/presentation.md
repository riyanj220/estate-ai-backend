# API and live updates (`apps/presentation`)

The only part that knows about HTTP. It turns requests into calls to the modules below and their
answers into JSON. **No business rules live here.**

```mermaid
flowchart LR
    R[request] --> A[who is it?<br>authentication, actors] --> P[may they call this?<br>permissions, throttle] --> V[view] --> S[service or selector]
```

| Folder | Serves |
| --- | --- |
| `api/` | visitors and signed-in users, under `/api/v1/` |
| `adminapi/` | administrators, under `/api/v1/admin/` |
| `realtime/` | the WebSocket at `/ws` |

One file per topic (`api/listings.py`, `api/search.py`, `adminapi/reports.py`...). The URL table is
`config/urls.py`.

## Conventions

| Topic | Rule |
| --- | --- |
| Permission | every view declares one: public, signed in or admin. Declaring none closes it |
| CSRF | required on unsafe requests with a session |
| Errors | one shape: `code`, `message`, `request_id`, field codes ([journey](../architecture/request-journey.md)) |
| Lists | cursor pages, never page numbers |
| Private reads | `POST` with a reason, so it never lands in a URL or log |
| Sensitive input | searches are `POST`, so text is not in a URL |
| Caching | only public listings and images, for 60 seconds |
| Health | `GET /api/v1/health` |

## The contract with the website

`openapi.yaml` describes every route, and the website generates its TypeScript types from it. The
running schema is at `/api/v1/schema`. After changing an API, regenerate it (a test fails when it is
stale):

```bash
uv run python manage.py spectacular --file openapi.yaml
```

## Live updates

One receive-only socket per browser tab, authenticated by the session cookie and checked against the
allowed origin. It announces: message created or deleted, someone typing, support updated. Events
carry ids only; the browser then reads the data over the API. The socket re-checks the session, so
signing out or suspension stops delivery. At most 5 connections per account.

The message shapes are in `events.schema.json`:

```bash
uv run python manage.py events_schema --file events.schema.json
```

## Who may call what

The full table is generated: [authorisation matrix](../reference/authorisation-matrix.md).

## How it works inside

[One API request](presentation/request-inside.md): from cookie to JSON.

## Tests

```bash
uv run pytest tests/api tests/authz
```
