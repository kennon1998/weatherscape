# What's next

Last updated 2026-11-21. Milestones M0 to M7 are built, pushed and green in CI. What's left needs
your accounts, a phone, or a decision.

## 1. Put the API online (free)

Full steps: [`docs/DEPLOY.md`](docs/DEPLOY.md) → "API".

- [ ] Create a free **Neon** project and copy its connection string.
- [ ] GitHub repo → Settings → Secrets → Actions: add `DATABASE_URL` (the Neon string).
- [ ] Create a free **Render** web service from the image `ghcr.io/kennon1998/weatherscape-api:latest`,
      named `weatherscape-api`. Add a registry credential (GitHub token with only `read:packages`),
      the env var `DATABASE_URL`, and health check path `/health`.
- [ ] Copy Render's deploy hook into the GitHub secret `RENDER_DEPLOY_HOOK`.
- [ ] GitHub → Actions → **Deploy API** → Run workflow. Then open
      <https://weatherscape-api.onrender.com/health>.
- [ ] If Render gave a different URL, update `mobile/eas.json` and the README's API docs link.

## 2. Build the Android app

- [ ] Create a free **Expo** account. In `mobile/`: `npx eas-cli@27.11.0 login`, then
      `npx eas-cli@27.11.0 init`, and commit the `app.json` change.
- [ ] expo.dev → Access tokens → GitHub secret `EXPO_TOKEN`.
- [ ] `git tag v0.1.0 && git push origin v0.1.0`. The APK is attached to a GitHub Release.

## 3. Try it on a real phone (never done yet)

- [ ] Install the APK and play every screen: start, practice mode, a death, a win, endings, settings,
      delete my data.
- [ ] Run the end-to-end test: install [Maestro](https://maestro.mobile.dev), then
      `maestro test mobile/.maestro/troll.yaml`.
- [ ] Record `docs/screenshots/run.gif`, `start.png`, `room.png` and `endings.png`, then uncomment the
      screenshots block at the top of `README.md`.

## 4. Dependabot pull requests (8 open)

- [ ] Safe to merge after CI passes: GitHub Actions bumps, `react-dom` patch, the Expo group.
- [ ] Check before merging: **TypeScript 7** and **ESLint 10** are major upgrades.
- [ ] Close the **Python 3.15** image PR if it's still open; the API is pinned to 3.12.

## 5. Optional extras (off until you turn them on)

Set these on Render; the app shows them automatically. Details in `docs/DEPLOY.md` → "Optional extras".

- [ ] AI narrator: `NARRATOR_ENABLED=true` + `ANTHROPIC_API_KEY`. **This costs money** (capped at 200
      new rooms a day; each room and weather pair is generated once).
- [ ] Weather alerts: `NOTIFICATIONS_ENABLED=true`. Needs step 2 done first. Free Render sleeps when
      idle, so alerts only go out while the API is awake.

## 6. Before making the repo public

- [ ] Decide when to make the repo public (the brief says to ask first). Once it is, the API image
      can be public too, and Render no longer needs the registry token.

## Picking up again

```sh
docker compose up                         # API + Postgres on http://localhost:8000
cd mobile && npx expo start               # the app
cd api && .venv/Scripts/pytest            # API tests (needs docker compose's Postgres running)
cd mobile && npm test                     # app tests
```

Docker may still be running from this session: `docker compose down` stops it.

## Known limits (fine for now, marked `shortcut:` in the code)

- The rate limiter, weather cache and alert job live inside one API process. Fine on one server;
  they would need Postgres or Redis if the API ever runs on more than one.
- The 3-second Open-Meteo timeout applies to connecting and reading separately (worst case about 6 s).
- The 16 KB body limit trusts the `Content-Length` header.
