# Looking after the live site

Start here if you are coming back to the project after a while. How the site was first set up is in
[Deploy](deploy.md).

| What | Where |
| --- | --- |
| Website | <https://estate-ai-karachi-6c5404ab6aee.herokuapp.com> |
| Administrator sign-in | the website address followed by `/admin/sign-in` |
| Heroku apps | `estate-ai-karachi` (website), `estate-ai-backend` (backend), both in Europe |
| Database and photos | the Supabase project named in `.env.hosted` (Mumbai) |
| Code | [backend](https://github.com/riyanj220/estate-ai-backend), [website](https://github.com/riyanj220/estate-ai-frontend) |
| Secrets | `.env.hosted` on the owner's computer, and each Heroku app's Config Vars. Never in git |

The commands below expect the two repositories side by side in `~/Riyan/projects`.

## Coming back after a break

1. **Supabase.** A free project is paused after a week without use. Restore it in the
   [dashboard](https://supabase.com/dashboard). **A project paused for more than 90 days cannot be
   restored there**, so do not leave it that long without a [backup](#backups).
2. **Heroku.** Open [Billing](https://dashboard.heroku.com/account/billing): check the credit left
   and that the Eco plan is still subscribed. When the credit runs out, the card is charged.
3. Open the website, then run `./app check` in the backend folder (database, storage, mail).
4. If something fails, read [When something is wrong](#when-something-is-wrong).

## Before you leave it for months

- Make a [backup](#backups) and keep it and a copy of `.env.hosted` somewhere private.
- Or, to stop all charges: `heroku ps:scale web=0 -a estate-ai-karachi` and
  `heroku ps:scale web=0 -a estate-ai-backend`, then unsubscribe the Eco plan on the Billing page.
  To start again, subscribe and scale each back to `web=1`.

## Publishing a change

Commit and push to GitHub as usual. That does **not** change the live site. Then push the
repository that changed to its Heroku app:

```bash
cd ~/Riyan/projects/estate-ai-backend && git push https://git.heroku.com/estate-ai-backend.git main
```
```bash
cd ~/Riyan/projects/estate-ai-frontend && git push https://git.heroku.com/estate-ai-karachi.git main
```

- Heroku receives `main` only.
- A rejected push usually means the wrong folder. Never add `--force`.
- If the change has a new database migration, run `./app update` in the backend folder first.
- To undo a bad change, `git revert` it, then push to GitHub and Heroku again.

## The laptop and the live site share one database

`./app start`, `update`, `seed`, `admin`, `jobs` and `manage` use `.env.hosted`, so **they act on
the live data**. In particular, `./app seed fresh` deletes and recreates the sample data that
visitors see. To experiment safely, use `./app local`, which uses the Docker database.

## Administrators

Administrators can only be made from a computer with `.env.hosted`, never through the website.

```bash
./app admin you@your-address
```
```bash
./app admin you@your-address reset-password
```
Lost the authenticator app:
```bash
./app manage provision_admin reset-second-factor --email you@your-address
```
`disable`, `enable` and `remove` work the same way as `reset-second-factor`.

## Daily jobs

Nothing on Heroku runs them. Run them from the backend folder now and then:

```bash
./app jobs
```

## Looking at the live apps

Replace `<app>` with `estate-ai-backend` or `estate-ai-karachi`.

| To | Run |
| --- | --- |
| Sign in to Heroku (first time) | `npm install -g heroku`, then `heroku login` |
| See whether it is running | `heroku ps -a <app>` |
| Watch the logs | `heroku logs --tail -a <app>` |
| Restart | `heroku restart -a <app>` |
| See past releases | `heroku releases -a <app>` |
| See the settings (**shows secrets**) | `heroku config -a <app>` |
| Change a setting (restarts the app) | `heroku config:set NAME=value -a <app>` |

The website reads `BACKEND_URL` when it is built: after changing it, publish the website again.

## Backups

Supabase's free plan makes none. With Docker running:

```bash
cd ~/Riyan/projects/estate-ai-backend && bash docker/snapshot/export.sh
```

This writes the data and photos to `snapshot/`. It **contains every account, message and password
hash**: never commit or upload it publicly. The [Docker guide](docker.md) says how to run the
application from it. Loading it into a new Supabase project is not scripted.

## A new computer

1. Clone both repositories side by side.
2. Install `uv`, Node 24 and the Heroku CLI.
3. Restore your copy of `.env.hosted`. Without one, `heroku config -a estate-ai-backend` shows every
   value except the two passwords the live app never holds, `MIGRATOR_PASSWORD` and
   `PURGE_PASSWORD`: choose new ones and run `scripts/supabase_setup.py`
   ([hosted mode](hosted.md)). Keep `DJANGO_SECRET_KEY` as it is, and set `FRONTEND_BASE_URL` to
   `http://localhost:3000` in the file.
4. `./app update`, then `./app check`.

## When something is wrong

| You see | Do |
| --- | --- |
| "Application error" on the site | `heroku logs --tail -a <app>`, then `heroku restart -a <app>` |
| Pages load but show no listings or "Could not check your session" | restore the Supabase project; check the backend logs; check `BACKEND_URL` on the website |
| Sign-in or saving refused on the website | `FRONTEND_BASE_URL` on the backend must be the website's exact address, without a trailing slash |
| First visit is very slow | normal: the apps were asleep. The first search by description also loads the local model |
| `R14` in the backend logs | expected with the local model ([Deploy](deploy.md#afterwards)) |
| AI features stopped | check the Groq and Gemini keys and their free limits |
| No emails | check the mail app password; `./app check` |
