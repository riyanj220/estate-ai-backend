# The big picture

```mermaid
flowchart LR
    B[Browser] -->|pages, /api, /ws| N[Website<br>Next.js]
    N -->|/api and /ws passed through| D[Backend<br>Django on ASGI]
    D --> P[(PostgreSQL)]
    D --> F[(File storage<br>folder or S3 bucket)]
    D --> M[Mail server]
    D -->|only through kernel/ai| X[Groq, Gemini,<br>OpenStreetMap]
    J[Scheduled jobs<br>management commands] --> P
```

- **The browser only ever talks to the website.** Next.js forwards `/api/*` and `/ws` to the
  backend, so there is one origin, cookies stay first-party and no CORS setup exists.
- **The backend is one Django application**, divided into modules. It serves a JSON API and one
  WebSocket for live updates.
- **PostgreSQL holds everything**, including rate limits, audit records and search vectors. There is
  no cache server or queue to run.
- **Photos** go to a local folder or a private S3 bucket (Supabase Storage). They are always served
  through the backend, which checks who is asking.
- **Outside calls** leave from one package only, to a fixed list of hosts.

## One process, and what that means

Events between modules are delivered in the same process, and live updates use an in-memory channel
layer. That keeps the system simple to run, and it means **the backend runs as a single server
process**. Running several would first need a shared channel layer (for example Redis).

Slow work (AI calls, image processing, model predictions) runs on a small thread pool that always
keeps a worker free for quick requests. When it is full, AI features answer "not available right
now" instead of queueing.

## Read next

[Layers and rules](layers.md) · [A request's journey](request-journey.md) ·
[Data model](data-model.md) · [Security and privacy](security.md) · [Key decisions](decisions.md)
