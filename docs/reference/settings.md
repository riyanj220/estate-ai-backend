# Settings

Configuration comes from environment variables: `.env` locally, `.env.hosted` for hosted mode.
`.env.example` and `.env.hosted.example` are the templates.

Settings modules in `config/settings/`: `base` (shared), `local`, `test`, `docker`, `hosted`, `cloud` (the [public deployment](../guides/deploy.md)), `prod`.

## Core

| Variable | Default | Meaning |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | required | signing and encryption; changing it breaks stored second factors |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | exact host names |
| `CSRF_TRUSTED_ORIGINS`, `FRONTEND_BASE_URL` | `http://localhost:3000` | the website's address; also used in email links |
| `TRUSTED_PROXIES` | none | proxies whose client address is believed |
| `MEDIA_ROOT` | `./media` | where photos are stored locally |

## Database

`POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, and a password for each
[role](../architecture/data-model.md#database-roles): `MIGRATOR_PASSWORD`, `RUNTIME_PASSWORD`,
`PURGE_PASSWORD` (optional). Hosted mode adds `SUPABASE_PROJECT_REF`, `DB_SCHEMA`, `DB_SSLMODE`,
`DB_SSLROOTCERT` and the `S3_*` storage variables.

## Mail

`MAIL_HOST`, `MAIL_PORT`, `MAIL_FROM`, and for a real provider `MAIL_USER`, `MAIL_PASSWORD`,
`MAIL_USE_TLS`, `MAIL_USE_SSL`. Local mode only accepts a mail server on this computer.

## AI

| Variable | Default | Meaning |
| --- | --- | --- |
| `AI_PROVIDER` | `stub` | default provider: `stub`, `gemini`, `groq` |
| `AI_LLM_PROVIDER`, `AI_SPEECH_PROVIDER`, `AI_EMBEDDING_PROVIDER` | as above | per job; embeddings may be `local` |
| `AI_ASSISTANT_PROVIDER` | as LLM | only the assistant |
| `GROQ_API_KEY`, `GEMINI_API_KEY` | none | free keys from the providers |
| `GROQ_MODEL` / `GROQ_FALLBACK_MODEL` | `openai/gpt-oss-20b` / `-120b` | the fallback is tried when the first is over its limit |
| `GROQ_SPEECH_MODEL` | `whisper-large-v3-turbo` | |
| `GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL` | see `.env.example` | |
| `LOCAL_EMBEDDING_MODEL`, `LOCAL_MODEL_DIR` | a multilingual MiniLM, `.models` | the in-process model |
| `AI_DAILY_BUDGET` / `AI_RESERVED_PERCENT` | 450 / 50 | requests a day per provider; share kept for sellers |

For all AI features on free tiers: `groq` for text and speech, `local` for embeddings.

## Behaviour

| Variable | Default | Meaning |
| --- | --- | --- |
| `AREA_MAPS_FETCH` | `1` | fetch area maps from OpenStreetMap |
| `SEED_ALLOWED` | off | permit sample data |
| `SESSION_IDLE_SECONDS` / `SESSION_ABSOLUTE_SECONDS` | 1 day / 14 days | session lifetime |
| `ADMIN_SESSION_IDLE_SECONDS` / `ADMIN_SESSION_ABSOLUTE_SECONDS` | 30 min / 8 hours | for administrators |
| `SESSION_MAX_OPEN` | 10 | sessions per account |
| `RUNTIME_EXECUTOR_MAX_WORKERS` / `RUNTIME_EXECUTOR_RESERVED_WORKERS` | 4 / 1 | background threads, and how many stay free for quick work |

The website has its own variables (`BACKEND_URL`, `AI_FEATURES`, `SAMPLE_SIGN_IN`); see its README.

Rate limits are not settings: they are rows of the `RateLimitPolicy` table.
