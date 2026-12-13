<p align="center">
  <img src="docs/images/logo.svg" width="80" height="80" alt="EstateAI icon">
</p>

<h1 align="center">EstateAI Backend</h1>

<p align="center">
  <a href="#documentation">Documentation</a> &bull;
  <a href="https://github.com/riyanj220/estate-ai-backend/issues/new?labels=bug">Report Bug</a> &bull;
  <a href="https://github.com/riyanj220/estate-ai-backend/issues/new?labels=enhancement">Request Feature</a>
</p>

<p align="center">
  <strong>Property in Karachi, with AI to list it, find it and price it.</strong>
</p>

<p align="center">
  <a href="#short-version"><img src="https://img.shields.io/badge/RUN_IT-00a2ed?style=for-the-badge" alt="Run it"></a>
  &nbsp;
  <a href="#documentation"><img src="https://img.shields.io/badge/DOCUMENTATION-f77f00?style=for-the-badge" alt="Documentation"></a>
  &nbsp;
  <a href="https://github.com/riyanj220/estate-ai-frontend"><img src="https://img.shields.io/badge/WEBSITE_REPO-00a2ed?style=for-the-badge" alt="Website repository"></a>
  &nbsp;
  <a href="https://www.djangoproject.com/"><img src="https://img.shields.io/badge/POWERED_BY-DJANGO-black?style=for-the-badge&logo=django&logoColor=white" alt="Powered by Django"></a>
</p>

---

The backend of **EstateAI**, a property marketplace: an AI assistant that writes listings from a
chat, search in your own words or voice, and price estimates. Django 5.2, Python 3.12, PostgreSQL.

<p align="center">
  <img src="docs/images/home.jpg" alt="The EstateAI home page">
</p>

## Screenshots

Click a title to open it.

<details>
<summary><strong>AI listing assistant: a chat fills in the form</strong></summary>
<br>
<img src="docs/images/assistant.png" alt="The assistant saving a property's details from a message in Roman Urdu">
</details>

<details>
<summary><strong>Search in your own words</strong></summary>
<br>
<img src="docs/images/search.png" alt="A sentence turned into filters, and the listing it found">
</details>

<details>
<summary><strong>Price estimate and five-year forecast</strong></summary>
<br>
<img src="docs/images/estimate.png" alt="The estimated value, what moves it, and the price forecast">
</details>

<details>
<summary><strong>Messaging between buyer and seller</strong></summary>
<br>
<img src="docs/images/messaging.png" alt="A conversation about a house">
</details>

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
