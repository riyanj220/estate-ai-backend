<p align="center">
  <img src="docs/images/logo.svg" width="80" height="80" alt="EstateAI icon">
</p>

<h1 align="center">EstateAI Backend</h1>

<p align="center">
  <a href="docs/">Documentation</a>
</p>

<p align="center">
  <strong>Property in Karachi, with AI to list it, find it and price it.</strong>
</p>

<p align="center">
  <a href="https://github.com/riyanj220/estate-ai-frontend"><img src="https://img.shields.io/badge/FRONTEND_REPO-00a2ed?style=for-the-badge" alt="Frontend repository"></a>
  &nbsp;
  <a href="https://www.djangoproject.com/"><img src="https://img.shields.io/badge/POWERED_BY-DJANGO-black?style=for-the-badge&logo=django&logoColor=white" alt="Powered by Django"></a>
  &nbsp;
  <a href="https://groq.com/"><img src="https://img.shields.io/badge/POWERED_BY-GROQ_%2F_GEMINI-black?style=for-the-badge" alt="Powered by Groq and Gemini"></a>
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
| [Deployment](docs/guides/deploy.md) | how the public site runs on Heroku |
| [Looking after the live site](docs/guides/operations.md) | updates, administrators, logs, backups, problems |
| [Run it for development](docs/getting-started/running.md) | local database, or hosted services |
| [Tour of the code](docs/getting-started/project-tour.md) | where things are |
| [Testing](docs/guides/testing.md) | what to run |

## Run it with Docker

The whole application on your own computer, on Windows, macOS or Linux. You only need
[Docker](https://www.docker.com/products/docker-desktop/) and Git.

**1. Get both repositories, side by side**

```bash
git clone https://github.com/riyanj220/estate-ai-backend.git
```
```bash
git clone https://github.com/riyanj220/estate-ai-frontend.git
```
```bash
cd estate-ai-backend
```

**2. Create the `.env` file** (skip this if you were given one)

```bash
docker run --rm -v "${PWD}:/app" -w /app python:3.12-slim python scripts/bootstrap_env.py
```

For real AI answers, add a free key from [console.groq.com](https://console.groq.com) to `.env`:

```
AI_LLM_PROVIDER=groq
AI_SPEECH_PROVIDER=groq
GROQ_API_KEY=your-key
```

**3. Start**

```bash
docker compose -f compose.app.yml up -d --build
```

The first start takes several minutes. Then open <http://localhost:3000>.

**Stop** (your data stays)

```bash
docker compose -f compose.app.yml down
```

Logs, updates, settings and the hosted mode are in the [Docker guide](docs/guides/docker.md). Never
commit `.env` or `.env.hosted`.
