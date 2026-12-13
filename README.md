# EstateAI backend

The backend of **EstateAI**, a property marketplace for Karachi with an AI listing assistant,
natural-language search and price estimates. Django 5.2, Python 3.12, PostgreSQL. The website is in
[estate-ai-frontend](https://github.com/riyanj220/estate-ai-frontend).

## Documentation

**Start at [docs/README.md](docs/README.md).** It explains what the product does, how it is put
together and what each module is for.

| Quick links | |
| --- | --- |
| [Run everything with Docker](docs/guides/docker.md) | one command, any operating system |
| [Run it for development](docs/getting-started/running.md) | local database, or hosted services |
| [Tour of the code](docs/getting-started/project-tour.md) | where things are |
| [Testing](docs/guides/testing.md) | what to run |

## Short version

```bash
python3 scripts/bootstrap_env.py
```
```bash
uv sync --frozen --extra local-ai
```
```bash
docker compose up -d --wait
```
```bash
uv run python manage.py migrate --database=migrator
```
```bash
./app local
```

Never commit `.env` or `.env.hosted`.
