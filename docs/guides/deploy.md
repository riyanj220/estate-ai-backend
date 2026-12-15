# Deploying on Heroku

The public site is <https://estate-ai-karachi-6c5404ab6aee.herokuapp.com>.

## How it fits together

```mermaid
flowchart LR
  B[Browser] -->|pages, /api, /ws| W["Website app (Next.js)\nestate-ai-karachi"]
  W -->|/api and /ws forwarded| A["Backend app (Django, Daphne)\nestate-ai-backend"]
  A --> D[("Supabase\nPostgreSQL")]
  A --> P[("Supabase\nphoto storage")]
  A --> M[Mail server]
  A --> G[Groq and Gemini]
```

The browser only ever talks to the website, so the sign-in cookie stays on one address. Both apps
are in Heroku's Europe region. The website is on Heroku rather than Vercel because Vercel does not
forward the `/ws` connection to another server, which stops live chat.

| Part | Runs on | Cost |
| --- | --- | --- |
| Backend | a Heroku app, container stack, one Eco dyno | both dynos share the flat $5 Eco plan |
| Website | a second Heroku app, Node buildpack, one Eco dyno | (covered by the GitHub student credit) |
| Database and photos | Supabase, as in [hosted mode](hosted.md) | free plan |

You need a Heroku account with a payment method, the **Eco dynos plan** subscribed, and the
[Heroku CLI](https://devcenter.heroku.com/articles/heroku-cli), signed in (`heroku login`).
Add no add-ons and no other dyno type: those are billed on top.

## Backend

```bash
heroku create <backend-app> --stack container
```

Set the variables of `.env.hosted` on the app (Settings > Config Vars, or `heroku config:set`),
**except** `MIGRATOR_PASSWORD` and `PURGE_PASSWORD`, which a serving process never holds, and with:

| Variable | Value |
| --- | --- |
| `DJANGO_SETTINGS_MODULE` | `config.settings.cloud` |
| `DJANGO_ALLOWED_HOSTS` | the backend app's host name (`heroku domains -a <backend-app>`) |
| `FRONTEND_BASE_URL` | the website app's `https://` address, without a trailing slash |

```bash
git push https://git.heroku.com/<backend-app>.git main
```
```bash
heroku ps:type eco -a <backend-app>
```

Heroku builds the image named in `heroku.yml`. Keep it at **one dyno**: live delivery is held in
that process's memory.

## Website

In the frontend repository:

```bash
heroku create <website-app>
```
```bash
heroku config:set BACKEND_URL=https://<backend host name> AI_FEATURES=1 -a <website-app>
```
```bash
git push https://git.heroku.com/<website-app>.git main
```
```bash
heroku ps:type eco -a <website-app>
```

`BACKEND_URL` is read when the site is built, so set it before the first push. Leave
`SAMPLE_SIGN_IN` unset.

## Afterwards

- **A new version:** commit, push to GitHub, then push the repository that changed to its own Heroku
  app, from its own folder. A push to GitHub alone does not change the live site. If Git rejects
  the push, check the folder; never force it.
- **Logs:** `heroku logs --tail -a <app>`.
- **Speed:** the database is in another region (Mumbai), so each query costs a long round trip.
- **Sleep:** an Eco dyno sleeps after 30 idle minutes; the next visit waits for it to wake.
- **Memory:** the local search model takes the backend to about 800 MB, above an Eco dyno's
  512 MB. Heroku lets it run on disk-backed memory (log line `R14`), which is slower, and stops it
  only at 1 GB (`R15`). If it is too slow, set `AI_EMBEDDING_PROVIDER=gemini` and rebuild both
  indexes.
- **Database changes and daily jobs** are still run from the owner's computer: `./app update` and
  `./app jobs`.
- **Sample accounts:** their passwords are in this repository. On a public site, change or remove
  them.
