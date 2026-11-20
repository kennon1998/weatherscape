# Deploying WeatherScape

Everything below is free tier. Nothing here needs a credit card. Both workflows skip quietly until
their secrets exist.

## API: Neon (Postgres) + Render (web service)

1. **Neon:** create a free project at <https://neon.com>. Copy the connection string
   (`postgresql://...?sslmode=require`). The API adds the driver name itself.
2. **GitHub secret:** repo → Settings → Secrets and variables → Actions → New secret
   `DATABASE_URL` = that connection string.
3. **Render:** create a free **Web Service** at <https://render.com> → "Deploy an existing image":
   - Image URL: `ghcr.io/kennon1998/weatherscape-api:latest`
   - Because the repo is private, the image is private too: add a registry credential with your
     GitHub username and a token that has only the `read:packages` scope.
   - Name it `weatherscape-api` (the app's preview build expects
     `https://weatherscape-api.onrender.com`; if the name is taken, change `mobile/eas.json`).
   - Environment: `DATABASE_URL` = the same Neon string. Health check path: `/health`.
   - The first image only exists after step 5, so let Render's first deploy fail, or run step 5
     first.
4. **GitHub secret:** Render service → Settings → Deploy Hook → copy it into a secret named
   `RENDER_DEPLOY_HOOK`.
5. Re-run the **Deploy API** workflow (Actions → Deploy API → Run workflow). It builds the image,
   pushes it to GHCR, runs `alembic upgrade head` against Neon, then tells Render to deploy that
   exact image. After that it runs on every green CI on `main`.

Free Render services sleep after 15 minutes without traffic; the first request after that takes
about a minute.

## Android preview APK: EAS

1. Create a free account at <https://expo.dev>, then in `mobile/`: `npx eas-cli@27.11.0 login`
   and `npx eas-cli@27.11.0 init`. This writes the project id into `app.json`; commit it.
2. expo.dev → Account settings → Access tokens → create one → GitHub secret `EXPO_TOKEN`.
3. Tag a release: `git tag v0.1.0 && git push origin v0.1.0`. The **Android preview** workflow
   builds the APK on EAS and attaches it to a GitHub Release.

## Maestro end-to-end flow

Install [Maestro](https://maestro.mobile.dev), install the APK on an emulator or phone, then run
`maestro test mobile/.maestro/troll.yaml`.
