# Making common changes

## Add a property field

1. Define it **at the end** of `apps/catalog/registry/fields.yaml`, and raise `version`.
2. `uv run python scripts/registry_lock.py`
3. Add the column to the right side table in `apps/listings/models.py`, and one entry in
   `STORAGE` in `apps/listings/fields.py`.
4. `uv run python manage.py makemigrations listings`, then migrate.
5. `uv run python manage.py spectacular --file openapi.yaml`, then `npm run api:sync` in the website.

Forms, validation, filters and AI extraction follow from the definition.
`tests/listings/test_fields.py` fails if the registry and storage disagree.

## Add an API route

1. Put the rule in a service or selector of the owning module; `actor` is the first argument.
2. Add the view in `apps/presentation/api/` and its path in `config/urls.py`.
3. Declare the permission on the view (`AllowPublic`, `RequireSignedIn`, `RequireAdmin`).
4. Regenerate the contract and the permission table:
   `uv run python manage.py spectacular --file openapi.yaml` and
   `uv run python scripts/authz_matrix.py`.
5. Run `uv run pytest -m guard` plus your tests.

## React to something another module did

1. Define the event in the emitting module's `events.py` (ids only) and `emit` it inside the
   transaction.
2. Subscribe in your module's `apps.py`, with the handler in `subscribers.py`.

Remember an event handler can fail without undoing the change. See [events](../architecture/layers.md#events).

## Add an AI feature

1. Declare a `Feature` (timeout, input cap, limit) in `apps/kernel/ai/gateway.py` and its switch in
   `ai/oversight.py`.
2. Redact the text, call the gateway, and treat the answer as untrusted.
3. Handle the fallback: the screen must still work.
4. Test with the stub adapter.

## Keep records and cleanup working

- A new security-relevant action: `audit.register_action` in the module's `apps.py`.
- A new table holding account data: register an eraser, and a retention job if it expires.
- A new in-app notification: `notifications.register_kind`, and its sentence in the website.
- A new kind of stored file: its folder in `apps/kernel/storage/keys.py`.
