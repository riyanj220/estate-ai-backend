# Running the project

Put the two repositories side by side:

```
some-folder/
  estate-ai-backend/
  estate-ai-frontend/
```

## Which way to run it

| Way | Database and photos | Use it when | Guide |
| --- | --- | --- | --- |
| Docker | its own, or hosted | you only want to use or show the application | [Docker](../guides/docker.md) |
| `./app start` | hosted (Supabase) | you work on the code against the real services | [Hosted services](../guides/hosted.md) |
| `./app local` | a local Docker database | you work on the code on your own | below |

## Working on the code, locally

You need [uv](https://docs.astral.sh/uv/) (it installs Python 3.12), Node 24 and Docker.

```bash
python3 scripts/bootstrap_env.py          # creates .env with random passwords
```
```bash
uv sync --frozen --extra local-ai         # Python packages
```
```bash
(cd ../estate-ai-frontend && npm ci)      # website packages
```
```bash
docker compose up -d --wait               # PostgreSQL and a mail catcher
```
```bash
uv run python manage.py migrate --database=migrator
```
```bash
uv run python manage.py register_valuation_model   # for price estimates
```
```bash
uv run python manage.py seed_demo_data    # accounts user1..user5 and 100 listings
```
```bash
./app local                               # http://localhost:3000
```

Sent emails appear at <http://localhost:8025>. To use real AI, put a `GROQ_API_KEY` or
`GEMINI_API_KEY` in `.env` and set the providers ([settings](../reference/settings.md)). Without
keys a recorded stand-in answers, so everything still runs.

Sample sign-ins: `user1@sample.estate-ai.invalid` / `user1user1` (individual) and `user4` / `user4user4`
(agency). Create an administrator with `./app admin you@example.com` or
`manage.py provision_admin create`, and sign in at `/admin/sign-in`.
