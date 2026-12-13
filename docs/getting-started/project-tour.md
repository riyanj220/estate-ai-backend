# Tour of the code

## The top level

```
apps/              the application, one folder per module
config/            settings, URL table, server entry point
tests/             mirrors apps/, plus architecture, authorisation, privacy and speed tests
docker/            what the Docker package runs
scripts/           helpers behind ./app, CI and maintenance
docs/              this documentation
app                the everyday launcher: ./app start, update, seed, admin, test
openapi.yaml       the HTTP API contract (the website's types are generated from it)
events.schema.json the live-update messages
```

## The modules

```
apps/kernel/         shared core: AI gateway, file storage, rate limits, audit, events, mail
apps/catalog/        field registry, cities and areas, amenities, maps, knowledge passages
apps/identity/       accounts, sessions, profiles
apps/listings/       listings and their rules
apps/valuation/      price estimates
apps/search/         natural-language and voice search
apps/assistant/      the listing chat
apps/messaging/      conversations between accounts
apps/governance/     verification, reports, moderation, support, account closure
apps/presentation/   the HTTP API, administrator API and WebSocket
```

## Inside a module

Most modules use the same file names, so once you know one you can find your way in any:

| File | What belongs there |
| --- | --- |
| `models.py` | the database tables. Private to the module |
| `services.py` (or `services/`) | every change to those tables |
| `selectors.py` | every read; returns plain values, never table objects |
| `events.py` | what the module announces |
| `subscribers.py` | what it does when others announce something |
| `apps.py` | start-up wiring: flags, retention jobs, erasers |
| `management/commands/` | command-line tools |
| `migrations/` | database changes |

So "where is a listing changed?" is always `apps/listings/services.py` and its neighbours, and
"where is it read?" is `apps/listings/selectors.py`.

## Where to look for

| Looking for | Start at |
| --- | --- |
| a URL | `config/urls.py` |
| what a route does | `apps/presentation/api/` or `apps/presentation/adminapi/` |
| the list of property fields | `apps/catalog/registry/fields.yaml` |
| the publish rules | `apps/listings/publication.py`, `apps/listings/completeness.py` |
| who may see a listing | `apps/listings/policy.py` |
| anything that calls an AI | `apps/kernel/ai/` |
| the assistant's next question | `apps/assistant/planner.py` |
| where files are stored | `apps/kernel/storage/keys.py` |
