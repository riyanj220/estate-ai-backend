# Running EstateAI with Docker

The whole application on one computer: Windows, macOS or Linux. No Python, Node or PostgreSQL to
install.

## What you need

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows, macOS), started; or
  Docker Engine with the Compose plugin (Linux). On Windows keep its default WSL 2 engine.
- Git, an internet connection (the AI features and the map background use it) and about 5 GB of
  free disk space.

## 1. Get the code

Put both repositories **side by side** in one folder. **Every command below is run inside
`estate-ai-backend`**; the frontend folder is only read from there.

```
git clone https://github.com/riyanj220/estate-ai-backend.git
git clone https://github.com/riyanj220/estate-ai-frontend.git
cd estate-ai-backend
```

The result looks like this:

```
some-folder/
  estate-ai-backend/     <- run the commands here
    .env                 <- you create this (step 2)
    compose.app.yml
    compose.hosted.yml
  estate-ai-frontend/    <- built automatically; nothing to run here
```

The commands are the same in PowerShell, Command Prompt and a Linux or macOS terminal.

## 2. Create the settings file

```
docker run --rm -v "${PWD}:/app" -w /app python:3.12-slim python scripts/bootstrap_env.py
```

This writes `.env` with fresh passwords for your own database. In Command Prompt write `%cd%`
instead of `${PWD}`. On Linux add `--user "$(id -u):$(id -g)"` after `--rm`, so that the file
belongs to you.

**Nothing else is needed.** The first start creates the sample data: accounts, listings with photos,
price estimates and the search index.

For real AI answers, add a free key from console.groq.com to `.env`. Without it the assistant and
search answer with a recorded stand-in.

```
AI_LLM_PROVIDER=groq
AI_SPEECH_PROVIDER=groq
GROQ_API_KEY=your-key
```

### Optional: files from the project owner

These are private, never in the repository and not part of the Docker images. You only need them to
see the owner's own data.

| File, inside `estate-ai-backend` | What it does |
| --- | --- |
| `.env` | replaces the one above, with the owner's AI keys |
| `snapshot/data.sql.gz`, `snapshot/media.tar.gz` | a copy of the owner's data and photos, loaded instead of the sample data on the first start |
| `.env.hosted` | required for hosted mode only |

## 3. Start

Pick one mode.

**Local** (recommended): your own database and photos, nothing shared with anyone.

```
docker compose -f compose.app.yml up -d --build
```

**Hosted**: the owner's live database, photo storage and email. What you change there is changed
for everyone.

```
docker compose -f compose.hosted.yml up -d --build
```

The first start downloads and builds for several minutes; later starts take seconds. Then open
<http://localhost:3000>. In local mode, emails the site sends arrive at <http://localhost:8025>.

If port 3000 is already taken, set `APP_PORT` (see Settings below).

The sign-in page offers two sample accounts, an individual and an agency (`user1`, `user4`).

## Everyday commands

Use the same `-f` file you started with (`compose.app.yml` shown).

| To | Run |
| --- | --- |
| See what is running | `docker compose -f compose.app.yml ps` |
| Read the logs | `docker compose -f compose.app.yml logs -f backend frontend` |
| Stop (data stays) | `docker compose -f compose.app.yml down` |
| Update after `git pull` in both folders | `docker compose -f compose.app.yml up -d --build` |
| Start again with fresh data (**deletes your local data**) | `docker compose -f compose.app.yml down -v` and then start |

Create an administrator (asks for a password):

```
docker compose -f compose.app.yml run --rm backend python manage.py provision_admin create --email you@example.com
```

The administrator screens are at <http://localhost:3000/admin/sign-in>. An administrator from a
snapshot cannot be used: its second sign-in step is not copied.

## Settings

Add these to `.env` (create the file if you only use hosted mode):

| Variable | Default | Meaning |
| --- | --- | --- |
| `APP_PORT` | `3000` | the port of the website |
| `APP_MAIL_PORT` | `8025` | the port of the local mail page |
| `SAMPLE_SIGN_IN` | `1` | `0` leaves the sign-in form empty |
| `FRONTEND_DIR` | `../estate-ai-frontend` | where the frontend code is |

In hosted mode, `FRONTEND_BASE_URL` in `.env.hosted` must match the port, or saving anything is
refused.

## What runs

| Service | Local | Hosted |
| --- | --- | --- |
| `frontend` | the website, the only thing reachable from your browser | same |
| `backend` | Django with the search model inside the image | same |
| `db`, `mail` | PostgreSQL and a mail catcher | not started |
| `migrate`, `restore`, `first-run` | run once at each start, then exit; `restore` and `first-run` do nothing when there is data | not started |
| `jobs` | flags and data retention, once a day | not started |

Everything listens on `127.0.0.1` only. This package is for running on your own computer, not for
putting on the internet: that needs HTTPS and the production settings.

In hosted mode nothing migrates the live database. After a change that needs it, the owner runs
`./app update`.

## For the owner: refresh and share the snapshot

On Linux, macOS or WSL, with `uv` and `.env.hosted`:

```
bash docker/snapshot/export.sh
```

It reads the hosted database and photos (it changes nothing there) and writes `snapshot/`. Sign-ins,
one-time links, counters and logs are left out. **The snapshot still holds every account, message
and password hash**: send it privately, together with `.env`, and never commit or upload it. It is
loaded only into an empty database.
