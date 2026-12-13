# Testing

The tests need the Docker database (`docker compose up -d --wait`) and `.env`. They never call an AI
provider and refuse to run against a database on another machine.

## What to run

Run what your change affects; the whole suite takes several minutes.

| Goal | Command |
| --- | --- |
| What changed against `main` | `./app test` (runs `scripts/test-changed.sh`) |
| One module | `uv run pytest -n 3 tests/listings` |
| The cross-cutting guards | `uv run pytest -m guard` |
| Speed budgets | `uv run pytest -m perf -s` |
| Everything | `uv run pytest -n 3` |

If your shell sets `DJANGO_SETTINGS_MODULE`, prefix with `env -u DJANGO_SETTINGS_MODULE`.

`apps/<module>` is tested in `tests/<module>`; HTTP routes are tested in `tests/api`.

## The guards

These protect rules that span modules. Run them after touching a route, a response shape, a service
signature or more than one module.

| Folder | Protects |
| --- | --- |
| `tests/architecture` | single writers, egress, layering, wording |
| `tests/authz` | every route declares who may call it, and the matrix is current |
| `tests/privacy` | no private value in any public response or log |
| `tests/api/test_openapi.py` | `openapi.yaml` is current |

The privacy sweep stores marked phone numbers and addresses, calls every route as three different
callers and searches every response and log line for them. For a new route it may say:

- `cannot tell who sees <route>`: declare it in `tests/privacy/audience.py`
- `cannot build a URL for <route>`: add its parameter to `seed()` in `test_canary_sweep.py`

## Lint and style

```bash
uv run ruff check . && uv run ruff format --check . && uv run lint-imports
```

## CI

On every push to `main` that touches more than documentation: lint and import rules, the whole test
suite on a fresh PostgreSQL, the speed budgets, a secret scan and a dependency audit
(`.github/workflows/`).

The website has its own tests; see its repository.
