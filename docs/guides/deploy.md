# Deploying on free hosting

| Part | Runs on | Cost |
| --- | --- | --- |
| Website | Vercel (Hobby plan) | free |
| Backend | Azure Container Apps, one copy at most, asleep when idle | inside the monthly free grant |
| Database and photos | Supabase, as in [hosted mode](hosted.md) | free plan |
| Backend image | GitHub Container Registry | free for public images |

## Backend

1. In the GitHub repository: **Actions > Backend image > Run workflow**. It publishes
   `ghcr.io/<owner>/estate-ai-backend`. The package must be public.
2. The container runs with `DJANGO_SETTINGS_MODULE=config.settings.cloud`, port 8000, external
   ingress, 0.5 CPU and 1 GiB (the local search model needs about 0.8 GB), 0 to 1 copies. Never
   more than one: live delivery is held in that process's memory.
3. Its environment holds the variables of `.env.hosted`, the passwords and keys as secrets, except:
   `MIGRATOR_PASSWORD` and `PURGE_PASSWORD` (not given to a serving process), and
   - `DJANGO_ALLOWED_HOSTS`: the backend's own host name,
   - `FRONTEND_BASE_URL`: the website's `https://` address.

## Website

Import the frontend repository in Vercel and set:

| Variable | Value |
| --- | --- |
| `BACKEND_URL` | `https://<backend host name>` (read when the site is built) |
| `AI_FEATURES` | `1` |

Leave `SAMPLE_SIGN_IN` unset. Then put the address Vercel gives into the backend's
`FRONTEND_BASE_URL`; until the two match, signing in and saving are refused.

## Afterwards

- A new backend version: run the workflow again, then point the container app at the new image.
- Database changes and the daily jobs are still run from the owner's computer: `./app update` and
  `./app jobs`.
- The sample accounts' passwords are in this repository. On a public site, change or remove them.
- The first request after a quiet spell waits for the backend to start.
