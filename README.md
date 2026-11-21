# WeatherScape

A text adventure maze where the real weather at your location decides which paths open, close, or kill you.

> **School project.** WeatherScape began in Spring 2020 as my course project for CMPS 453 Software Engineering at the University of Louisiana at Lafayette, where I designed the concept and wrote the game code. This repository is a 2026 ground up rebuild, written from scratch from my original room data, prototypes and design notes.

<!-- Screenshots: add docs/screenshots/run.gif, start.png, room.png and endings.png from a phone, then
     uncomment this block.
<p align="center">
  <img src="docs/screenshots/run.gif" width="240" alt="A run from start to an ending">
  <img src="docs/screenshots/start.png" width="240" alt="Start screen">
  <img src="docs/screenshots/room.png" width="240" alt="A room in the rain">
  <img src="docs/screenshots/endings.png" width="240" alt="Endings screen">
</p>
-->

## How the weather works

When you start a run, the API asks [Open-Meteo](https://open-meteo.com) for the current conditions
where you are (rounded to about 1 km on your phone) and turns them into one of 8 game weathers.
The first matching row wins:

| Priority | Weather | When |
| --- | --- | --- |
| 1 | Thunderstorm | WMO code 95, 96, 99 |
| 2 | Snow | WMO 71, 73, 75, 77, 85, 86 |
| 3 | Rain | WMO 51 to 67, 80 to 82 |
| 4 | Fog | WMO 45, 48 |
| 5 | Wind | wind ≥ 40 km/h |
| 6 | Extreme heat | temperature ≥ 35 °C |
| 7 | Cloudy | WMO 2, 3 |
| 8 | Clear | WMO 0, 1, and anything else |

Every run also has a 3% chance of being a **tremor** run, which collapses some tunnels and tracks.
If Open-Meteo is down or slow, the game falls back to clear skies.

The same room in two weathers. The Lake on a **clear** day:

> You come across a lake. The water is too dangerous to swim across.
> 1. To your left you see a patchy boat that might be able to make it across
> 2. To your right you see a well along the shore of the lake

The Lake when it **snows**:

> You come across a lake. The water is too dangerous to swim across. The freezing temperatures have frozen the lake solid.
> 1. To your left you see a patchy boat that might be able to make it across
> 2. To your right you see a well along the shore of the lake
> 3. Walk across the frozen lake

(In the rain, that patchy boat sinks. So do you.)

## The maze

46 rooms in 7 regions, 7 endings, 134 choices and 55 weather rules. Solid gray arrows exist in every
weather; dashed colored arrows only in the weather they name.

![Maze map](docs/maze_map.png)

## Try it

- **Android:** download the APK from the [latest release](https://github.com/kennon1998/weatherscape/releases/latest).
- **No storm outside?** Tap **Practice mode** on the start screen to play in any of the 8 weathers,
  with or without a tremor. Your endings still count.
- Type `/left`, `/straight` or `/right` (or a choice number) in the command line, just like the 2020
  prototype, or tap the choices.

## Tech stack

| Piece | Why |
| --- | --- |
| **React Native + Expo (TypeScript)** | One codebase for Android and iOS, with EAS to build installable APKs in CI. |
| **Expo Router** | File-based screens and tabs with almost no navigation code. |
| **TanStack Query** | Caching, retries and loading states for server data without hand-written stores. |
| **Reanimated** | Weather effects run on the UI thread, so animations stay smooth while text types out. |
| **FastAPI** | Typed request and response models give validation and OpenAPI docs for free; the app's API types are generated from them. |
| **PostgreSQL + SQLModel + Alembic** | Runs, endings and stats in a real database with versioned migrations. |
| **Open-Meteo** | Free weather and city search with no API key. |
| **Docker Compose** | `docker compose up` gives the API and Postgres locally in one command. |
| **GitHub Actions** | Tests on every push; deploys the API and builds the Android app. |
| **Render + Neon** | Free hosting for the API container and Postgres. |

## Architecture

```
 ┌───────────────────────────┐        HTTPS/JSON         ┌──────────────────────────────┐
 │  Mobile app (Expo, TS)    │ ───────────────────────▶ │  FastAPI REST API (Python)    │
 │  - Expo Router screens    │                           │  - engine.py (pure logic)     │
 │  - TanStack Query         │ ◀─────────────────────── │  - weather.py (Open Meteo)    │
 │  - expo-location (GPS)    │                           │  - routers (v1)               │
 │  - device id in SecureStore│                          │  - SQLModel + Alembic         │
 └───────────────────────────┘                           └──────────────┬───────────────┘
                                                                         │
                                                  ┌──────────────────────┴──────────┐
                                                  ▼                                 ▼
                                          PostgreSQL (runs,                  Open Meteo API
                                          endings, stats)                    + geocoding API
```

All game rules live in the API. The app never learns where a choice leads until you pick it.
There are no accounts: each install creates a random device id, and **Settings → Delete my data**
erases everything tied to it.

## Run locally

Needs Docker, Node 22+ and Python 3.12.

```sh
docker compose up                 # Postgres + API with live reload on http://localhost:8000
cd mobile && npm ci && npx expo start
```

To play on a phone on your Wi-Fi, copy `mobile/.env.example` to `mobile/.env` and set
`EXPO_PUBLIC_API_URL` to your computer's LAN address. After changing the API, run
`npm run gen:api` in `mobile/` to regenerate the app's types.

Game content is generated. Edit `tools/build_rooms.py`, then run
`python tools/build_rooms.py && python tools/validate_maze.py && python tools/draw_map.py`.

Deploying (Neon, Render, EAS) is described in [`docs/DEPLOY.md`](docs/DEPLOY.md).

## API docs

Interactive OpenAPI docs: <https://weatherscape-api.onrender.com/docs> (or <http://localhost:8000/docs>
locally). Everything is under `/api/v1`: weather, city search, runs (start, resume, choose, restart),
endings and stats.

## Tests and CI

[![CI](https://github.com/kennon1998/weatherscape/actions/workflows/ci.yml/badge.svg)](https://github.com/kennon1998/weatherscape/actions/workflows/ci.yml)

- **Content:** the maze validator runs on every push: every room reachable, no trap rooms, an ending
  reachable in every weather, and the map up to date.
- **API (pytest, real Postgres):** one test per weather rule generated from the content, every
  weather mapping row and threshold edge, Open-Meteo failures, every endpoint and error code, and a
  full playthrough for each of the 7 endings. `engine.py` and `weather.py` must stay above 90%
  coverage.
- **Mobile (Jest + Testing Library):** the command parser, choices, command line, outcome sheet,
  start and endings screens, and every weather backdrop.
- **End to end (Maestro):** [`mobile/.maestro/troll.yaml`](mobile/.maestro/troll.yaml) plays a
  practice run to The Troll's Wish.

## What's new in the 2026 rebuild

- A native mobile app (Android and iOS) instead of a Django web page
- A versioned REST API with OpenAPI docs, where all game rules live
- PostgreSQL with migrations for runs, endings found and death stats
- Docker for local development and deployment
- CI/CD: tests on every push, automatic API deploys, Android builds on release tags
- A 46 room maze with a validator that proves every weather can be won and no room traps you
- Practice mode, animated weather, haptics, and a "delete my data" button
- Optional extras, each behind a server flag: an everyone's-stats screen, weather alert push
  notifications, and an AI narrator that retells rooms in the mood of the weather (it can never
  change the exits)

## License

[MIT](LICENSE) © Kennon LeJeune
