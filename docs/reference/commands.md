# Commands

## `./app`

| Command | Does |
| --- | --- |
| `start` | backend and website against hosted services |
| `local` | backend and website against the Docker database |
| `update` | after new code: install packages, migrate, refresh derived data |
| `seed` / `seed fresh` / `seed demo` | sample data (needs `SEED_ALLOWED=true`) |
| `admin <email>` | create an administrator (`admin <email> reset-password` resets one) |
| `jobs` | flags and retention once |
| `check` | database, storage and mail |
| `test` | tests for what changed |
| `manage <args>` | any command below, against hosted services |

`./app` commands use `.env.hosted`, except `local` and `test`. For the local database, use
`uv run python manage.py <command>`.

## `manage.py`

| Command | Does |
| --- | --- |
| `migrate --database=migrator` | apply schema changes |
| `grant_runtime_privileges` | repair "permission denied" on a table |
| `provision_admin create\|reset-password\|reset-second-factor\|disable\|enable\|remove --email` | administrators |
| `seed_demo_data` | accounts `user1` to `user5` and about 100 listings |
| `seed_sample_data [--reseed \| --reset] [--yes] [--listings N]` | development sample marketplace |
| `run_flags`, `run_retention [--dry-run]` | the daily jobs |
| `purge_audit_records [--dry-run]` | delete audit records older than 24 months |
| `check_services` | hosted settings only: database, bucket, mail |
| `register_valuation_model` | record the committed price model |
| `train_valuation_model --model-version N`, `train_price_trends`, `export_valuation_dataset` | [price model](../modules/valuation.md) |
| `explain_price_estimates` | add drivers to old estimates |
| `rebuild_knowledge_index` | index the assistant's help passages |
| `index_listings` | make search vectors for all public listings |
| `download_embedding_model` | fetch the local model once |
| `evaluate_search`, `evaluate_speech`, `evaluate_knowledge`, `ai_provider_trial` | measure real AI (spends allowance) |
| `refresh_area_maps [--name]` | fetch missing area maps |
| `export_media` | copy stored files to a folder |
| `events_schema --file events.schema.json` | regenerate the live-update contract |
| `spectacular --file openapi.yaml` | regenerate the API contract |

## Scripts

| Script | Does |
| --- | --- |
| `scripts/bootstrap_env.py` | create `.env` with random secrets |
| `scripts/supabase_setup.py` | roles, schema and extensions on Supabase |
| `scripts/registry_lock.py`, `knowledge_lock.py` | lock a new registry or knowledge version |
| `scripts/authz_matrix.py` | regenerate the permission table |
| `scripts/test-changed.sh` | tests for changed files |
| `docker/snapshot/export.sh` | snapshot of the hosted data for Docker |
