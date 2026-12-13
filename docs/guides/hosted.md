# Running against hosted services

The application runs on your computer (<http://localhost:3000>) while the data lives in Supabase
PostgreSQL, photos in a private Supabase Storage bucket, and email goes through a real SMTP account.
This is not a public deployment.

Everything secret goes in `.env.hosted`, which git ignores. It is the whole configuration of this
mode. Never commit or share it.

## 1. Create the accounts

1. **Supabase project**: a new one, in a region near you. Keep the database password.
2. **Turn the Data API off** (Data API settings). The app never uses it.
3. **Database connection**: Connect, then **Session pooler**. Note the host and project ref. Not the
   transaction pooler (port 6543), which is refused.
4. **Storage**: a bucket with *Public* off and no policies; under S3 settings create an access key.
   That key can reach every bucket of the project, so treat it as a password.
5. **Email**: a Gmail account used only for this, with 2-Step Verification and an
   [app password](https://myaccount.google.com/apppasswords). Any SMTP provider works.

## 2. Fill in the file

```bash
cp .env.hosted.example .env.hosted
```

Replace every `<...>`. Generate each secret separately:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

## 3. Set it up once

```bash
uv sync --frozen --extra local-ai
```
```bash
uv run python scripts/supabase_setup.py
```
```bash
scripts/hosted.sh migrate --database=migrator
```
```bash
./app check
```
```bash
scripts/hosted.sh register_valuation_model
```
```bash
scripts/hosted.sh rebuild_knowledge_index
```
```bash
./app admin you@your-real-address
```

Then `./app start` runs the backend and the website. After pulling new code, `./app update`.

Sample data is refused unless `SEED_ALLOWED=true` is in the file; set it, run `./app seed demo`,
set it back. Sample addresses end in `.invalid` and are never mailed.

## Scheduled jobs

`./app jobs` refreshes listing flags and runs data retention once. Nothing schedules it for you; a
daily cron line does:

```cron
0 21 * * * /path/to/estate-ai-backend/scripts/hosted_jobs.sh >> $HOME/estate-hosted-jobs.log 2>&1
```

Cron has a short `PATH`, so add the folder that holds `uv`.

## Good to know

- Supabase's free plan has small limits, no automatic backups, and **pauses a project after a week
  without use** (restore it in the dashboard).
- **One bucket belongs to one database.** Cleanup deletes files that have no database record, so
  never point two databases at the same bucket.
- Tables live in the `estate` schema, never `public`.
- Every query travels to Supabase, so pages are slower than locally.
- `DB_SSLMODE=require` encrypts; `verify-full` with `DB_SSLROOTCERT` also checks the server.

## If something fails

| Message | Do |
| --- | --- |
| `Environment variable X is missing or not filled in` | fill `X` in `.env.hosted` |
| `does not resolve to the schema 'estate'` | run `scripts/supabase_setup.py` |
| setup: password authentication failed | use the database password, not your Supabase login |
| database checks fail after a quiet week | the project is paused: restore it |
| `media store` fails | check endpoint, region, bucket and S3 keys |
| `mail` fails | app password without spaces; `MAIL_FROM` equal to `MAIL_USER` |
