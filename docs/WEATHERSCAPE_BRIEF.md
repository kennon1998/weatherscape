# WeatherScape: Complete Build Brief for Claude Code

This is the single source of truth for building WeatherScape. Read the whole file before writing any code. When this brief and your own preferences disagree, follow the brief. When the brief is silent, choose the simplest option that keeps the project production quality, and list that decision in your end of milestone summary.

**Owner and sole author:** Kennon LeJeune (GitHub: `kennon1998`). Do not add any other names as authors, contributors or credits anywhere.

---

## 1. The product in one paragraph

WeatherScape is a mobile text adventure maze. The real weather where the player is standing decides which paths open, which close, and which ones kill you. Snow freezes a lake you can walk across. A thunderstorm powers a generator that opens a secret room. Fog hides a lighthouse beam you can follow, and also gets you lost in a cornfield. There are 46 rooms in 7 regions and 7 endings, written in a dry, silly voice (a flying cheeto bat guards a door; the Master of the Dungeon files formal complaints). The player plays on their phone; a Python REST API runs the game and talks to a free weather service.

## 2. Background (for the README, not for code)

- WeatherScape began in Spring 2020 as Kennon's course project for CMPS 453 Software Engineering at the University of Louisiana at Lafayette. Kennon created the concept and wrote the game code (Django). That code was not kept.
- This repository is a 2026 ground up rebuild written from scratch. The only things carried over are the room writing, the weather idea, and the prototype layout (a room image area on top, room text in a box, a command line where you type `/right`).
- The README must open with this notice, word for word:

  > **School project.** WeatherScape began in Spring 2020 as my course project for CMPS 453 Software Engineering at the University of Louisiana at Lafayette, where I designed the concept and wrote the game code. This repository is a 2026 ground up rebuild, written from scratch from my original room data, prototypes and design notes.

## 3. Goals and non goals

**Goals (what "done" means):**

1. A React Native app (Expo, TypeScript) that plays the full game on Android and iOS.
2. A FastAPI REST API that owns all game logic, versioned under `/api/v1`, with OpenAPI docs at `/docs`.
3. Live weather from Open Meteo (free, no key) mapped to 8 game weather states, plus a rare random "tremor" event.
4. PostgreSQL for runs, endings and stats, with Alembic migrations.
5. Docker Compose for local development (API + Postgres in one command).
6. GitHub Actions CI on every push; CD that deploys the API and builds an Android preview.
7. Automated tests on both sides, including one full playthrough test per ending.
8. A deployed, publicly reachable API and an installable Android build linked from the README.
9. A "Practice mode" weather picker so anyone (including recruiters) can try every weather path without waiting for a storm.

**Stretch goals (milestone 7, only after everything above works):** push notifications when the weather opens new paths, an optional AI narrator, a stats screen.

**Non goals:** user accounts or passwords, ads, payments, multiplayer, a web front end, Unity, stock photos, child safe mode.

## 4. Architecture

```
 ┌───────────────────────────┐        HTTPS/JSON         ┌──────────────────────────────┐
 │  Mobile app (Expo, TS)    │ ───────────────────────▶ │  FastAPI REST API (Python)    │
 │  - Expo Router screens    │                           │  - engine.py (pure logic)     │
 │  - TanStack Query         │ ◀─────────────────────── │  - weather.py (Open Meteo)    │
 │  - expo-location (GPS)    │                           │  - routers (v1)               │
 │  - device id in SecureStore│                          │  - SQLModel + Alembic         │
 └───────────────────────────┘                           └──────────────┬───────────────┘
                                                                         │
                                         ┌───────────────────────────────┼─────────────────┐
                                         ▼                               ▼                 ▼
                                 PostgreSQL (runs,              Open Meteo API      (stretch) Expo Push,
                                 endings, stats, cache)         + geocoding API      Anthropic API
```

Rules that keep this clean:

- **All game rules live in the API.** The app never decides outcomes. It never receives a choice's outcome or destination before the player picks it.
- `engine.py` is pure functions with no I/O, so it is trivially testable.
- No user accounts. Each install generates a random UUID device id, stored in `expo-secure-store`, and sends it as the `X-Device-Id` header. Runs and endings hang off that id.
- Coordinates are rounded to 2 decimals (about 1 km) **on the phone** before they are ever sent.

## 5. Repository layout (monorepo)

The repo already contains `api/app/data/rooms_seed.json`, `tools/`, `docs/maze_map.*` and this brief. Build everything else around them.

```
weatherscape/
  CLAUDE.md                     # short pointer to this brief (already exists)
  README.md
  LICENSE                       # MIT, Kennon LeJeune
  docker-compose.yml            # api + postgres for local dev
  .github/workflows/
    ci.yml                      # content, api, mobile jobs
    deploy-api.yml              # on main: build image, push to GHCR, deploy
    mobile-preview.yml          # on tag v*: EAS Android preview build
  docs/
    WEATHERSCAPE_BRIEF.md       # this file
    maze_map.png / .svg / .dot  # generated by tools/draw_map.py
    screenshots/                # added in milestone 6
  tools/
    build_rooms.py              # generates the seed (edit content here)
    validate_maze.py            # reachability / no traps / ending in every weather
    draw_map.py                 # regenerates docs/maze_map.*
  api/
    pyproject.toml
    Dockerfile
    alembic.ini
    alembic/versions/
    app/
      main.py                   # FastAPI app, CORS, routers, health
      config.py                 # pydantic-settings; all thresholds and env vars
      db.py                     # engine/session
      models.py                 # SQLModel tables + Pydantic API schemas
      content.py                # loads + validates rooms_seed.json at startup
      engine.py                 # pure game logic
      weather.py                # Open Meteo client, WMO mapping, cache
      routers/
        weather.py rooms.py runs.py endings.py stats.py devices.py
      services/
        narrator.py             # stretch
        notifier.py             # stretch
      data/rooms_seed.json      # game content (already exists)
    tests/
      conftest.py               # test DB, client, frozen weather
      test_content.py test_engine.py test_weather.py
      test_api.py test_playthroughs.py
  mobile/
    app.json / app.config.ts
    package.json  tsconfig.json  eas.json
    app/                        # Expo Router
      _layout.tsx
      index.tsx                 # Start screen
      play/[runId].tsx          # Room screen
      endings.tsx
      settings.tsx
    src/
      api/client.ts             # typed fetch wrapper, X-Device-Id header
      api/types.ts              # generated from OpenAPI (openapi-typescript)
      hooks/                    # useRun, useChoose, useWeather, useEndings
      components/               # RoomCard, ChoiceList, CommandInput, WeatherBackdrop, StatusBar, OutcomeSheet
      lib/commands.ts           # /left /straight /right / number parser
      lib/device.ts             # device id in SecureStore
      lib/location.ts           # permission + rounding
      theme.ts
    __tests__/
    .maestro/                   # end to end flows
```

## 6. Game content model

`api/app/data/rooms_seed.json` is generated by `tools/build_rooms.py`. **Do not hand edit the JSON.** To change content, edit `build_rooms.py`, then run `python tools/build_rooms.py && python tools/validate_maze.py && python tools/draw_map.py`. Do not change any room's text, choices or rules unless Kennon asks; if something looks wrong, list it in your summary instead.

Top level keys: `version`, `start_room` (1), `weather_states`, `outcomes`, `regions` (key → display name), `endings` (key → display name), `rooms`.

Each room: `id`, `name`, `region`, `description` (may contain `{location}`: replace with the player's city, or "your area"), `choices`, `weather_rules`.

Each choice: `id`, `text`, `outcome`, and depending on outcome `to` (room id), `message`, `ending` (required on every `win`).

| Outcome | Effect |
| --- | --- |
| `move` | Go to room `to` (an optional `message` is shown first) |
| `death` | Show `message`, count a death, return the player to room 1 |
| `win` | Show `message`, record `ending`, run status becomes `won` |
| `restart` | Show `message`, return to room 1 without counting a death |
| `blocked` | Show `message`, stay in the room |
| `nothing` | Show `message`, stay in the room |

Each weather rule: `when` (list of states) plus any of `append` (text added to the description), `override` (map of choice id → fields that replace `text`, `outcome`, `to`, `message`, `ending`), `add` (extra choices that only exist in that weather), `disable` (choice ids hidden in that weather).

**Rule resolution (implement exactly this):** start from the room's base choices. Walk `weather_rules` in file order; a rule is active if its `when` contains the run's weather state, or contains `tremor` and the run is a tremor run. For each active rule apply `add`, then `override`, then collect `disable`. After all rules, remove disabled choices. Description = base description plus every active `append`, separated by a space. A choice that is not visible may not be chosen (422).

### The maze at a glance

46 rooms, 7 regions, 7 endings, 134 base choices, 55 weather rules. See `docs/maze_map.png`: solid gray arrows exist in every weather, dashed colored arrows only in the named weather.

| Region | Rooms | Weather that matters |
| --- | --- | --- |
| The Entrance | Starting Room | none |
| The Drowned Wing | Lake, Well, Dock, Boathouse, Waterfall Ledge, Sunken Chapel, Ice Cave, Lighthouse, Flooded Cellar | rain floods it; snow freezes new paths open; fog reveals the lighthouse beam |
| The Keep | Armory, Sacrificial Chamber, Bridge Over Pit, Barracks, Secret Passage, Ramparts, Bell Tower, Throne Room, Forge | thunderstorm and wind are deadly up high; cloudy unlocks the throne |
| The Gallery | Hallway, Empty Room, Movie Theatre, Dark Room, Kitchen, Library, Observatory, Mirror Hall, Ballroom | clear sky points the telescope at the exit; rain wakes the gods |
| The Wilds | Cavern, Forest, Fountain, Scarecrow Field, Windmill, Greenhouse, Dry Riverbed, Hedge Maze | fog gets you lost; wind flings you onto the ramparts; heat dries the fountain |
| The Underworks | Prison, Stairwell, Sewer, Mine Cart Tracks, Boiler Room, Generator Room, Crypt | thunderstorm powers the generator; tremor collapses tracks and tunnels |
| The Way Out | Weather Machine, Antechamber, The Exit | the finale |

| Ending key | Name | Reference route (used in tests) |
| --- | --- | --- |
| `troll` | The Troll's Wish | clear: straight, right, bridge, wait |
| `shrek` | Enlightened (Shrek) | cloudy: left, boat, prison, rec, screen1 |
| `gods` | Favor of the Gods | rain: right, door2, door, pray |
| `revenant` | Moral Victory (The Revenant) | snow: left, boat, prison, rec, screen1 |
| `weather_machine` | Weather Controller | thunderstorm: left, well, well, stairs, vent, lever, sunny |
| `true_exit` | The Way Out | clear: left, boat, boathouse, downstream, behind, swim, barrels, light, gate, leave |
| `throne` | New Master of the Dungeon | cloudy: straight, left, tapestry, left, sit |

Pathing rules the content follows (keep them true if content changes): every region connects to at least two others; one way drops say so in the choice text; every weather opens at least one route the others don't; every weather, with or without tremor, has at least one reachable ending; no reachable room can trap the player; the fastest win takes 4 or more choices.

## 7. Weather

**Current conditions:** `GET https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=weather_code,temperature_2m,wind_speed_10m,is_day&temperature_unit=celsius&wind_speed_unit=kmh`

**City search:** `GET https://geocoding-api.open-meteo.com/v1/search?name={city}&count=5` (the app shows the matches and the player picks one).

**Mapping to exactly one game state.** Check in priority order; first match wins:

| Priority | State | Rule |
| --- | --- | --- |
| 1 | `thunderstorm` | WMO code 95, 96, 99 |
| 2 | `snow` | WMO 71, 73, 75, 77, 85, 86 |
| 3 | `rain` | WMO 51 to 67, 80 to 82 |
| 4 | `fog` | WMO 45, 48 |
| 5 | `wind` | wind_speed_10m ≥ 40 km/h |
| 6 | `extreme_heat` | temperature_2m ≥ 35 °C |
| 7 | `cloudy` | WMO 2, 3 |
| 8 | `clear` | WMO 0, 1, and anything else |

Thresholds live in `config.py`. **Tremor:** when a run starts, roll a 3% chance (configurable) that it is a tremor run; store it on the run. Use a per run seeded RNG so tests are deterministic. **Cache** current weather per rounded lat/lon for 10 minutes (in memory is fine; a Postgres table is fine too). **Failure:** if Open Meteo errors or takes over 3 seconds, use `clear` and return `"source": "fallback"`. **Practice mode:** any endpoint that takes location also accepts `weather` to force a state; runs record `weather_source: "live" | "practice" | "fallback"`.

## 8. REST API (v1)

JSON everywhere. Every request from the app sends `X-Device-Id: <uuid>`; reject missing or malformed ids on `/runs`, `/endings`, `/devices` with 400. Errors use FastAPI's `{"detail": ...}`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | `{"status":"ok","content_version":2}` |
| GET | `/api/v1/weather?lat=&lon=` | `{state, wmo_code, temperature_c, wind_kmh, is_day, source}` |
| GET | `/api/v1/geocode?q=` | up to 5 `{name, region, country, lat, lon}` |
| GET | `/api/v1/meta` | regions, endings, weather states (for the app's labels) |
| POST | `/api/v1/runs` | body `{lat, lon, location_name}` or `{weather}` → `{run, room}` |
| GET | `/api/v1/runs/{run_id}` | `{run, room}` (resume) |
| POST | `/api/v1/runs/{run_id}/choose` | body `{choice_id}` → `{outcome, message, ending?, run, room}` |
| POST | `/api/v1/runs/{run_id}/restart` | back to room 1, same weather and tremor flag |
| GET | `/api/v1/endings` | all 7 endings with `found_at` or null for this device |
| GET | `/api/v1/stats` | aggregate: deaths per room per weather, most found ending, average moves to win (no device data) |
| POST | `/api/v1/devices` | stretch: register push token + rounded location + timezone |
| DELETE | `/api/v1/devices/me` | delete every run, ending and token for this device |

`room` payload (what the app renders): `{id, name, region, region_name, description, choices: [{id, text}], weather_state}`. Never include `outcome`, `to`, `message` or `ending` for unchosen choices.

`run` payload: `{id, status: "active"|"won", current_room, moves, deaths, weather_state, weather_source, tremor, location_name, visited_rooms, created_at}`.

Status codes: 404 unknown run, 409 choosing in a finished run, 422 choice not visible in this room and weather, 403 run belongs to another device, 429 when a device exceeds 60 requests per minute (simple in memory limiter is fine).

### Database tables (SQLModel + Alembic)

- `runs`: id uuid pk, device_id, created_at, location_name, lat, lon (rounded), weather_state, weather_source, tremor bool, current_room, moves, deaths, status, visited_rooms jsonb.
- `run_events`: id, run_id fk, at, room_id, choice_id, outcome, weather_state (powers `/stats`).
- `endings_found`: device_id, ending_key, run_id, found_at; unique (device_id, ending_key).
- `devices` (stretch): device_id pk, expo_push_token, lat, lon, timezone, notify bool, last_state, last_notified_at.
- `narrations` (stretch): room_id, weather_state, text, created_at; unique (room_id, weather_state).

## 9. Mobile app

**Stack:** Expo (current stable SDK at scaffold time, pinned), Expo Router, TypeScript in strict mode, TanStack Query for server state, `expo-location`, `expo-secure-store`, `@react-native-async-storage/async-storage` (cache only), `expo-haptics`, `react-native-reanimated` for weather effects. Types for the API are generated from the API's OpenAPI schema with `openapi-typescript` (`npm run gen:api`). The API base URL comes from `EXPO_PUBLIC_API_URL`.

**Look:** keep the 2020 title screen mood: near black stormy background, a big orange `WEATHERSCAPE` title, light text, large rounded buttons. Dark theme only. No stock photos: every visual is drawn in code.

### Screens (Expo Router, bottom tabs: Play, Endings, Settings)

1. **Start (`/`)**: title, one line pitch, a weather card for the current location (icon, state name, temperature), and three buttons: "Use my location" (asks for foreground location permission with a clear explanation; rounds coordinates before sending), "Pick a city" (search via `/geocode`), and "Practice mode" (choose any of the 8 states; tremor can be toggled). If an active run exists, show "Continue".
2. **Room (`/play/[runId]`)**: follows the 2020 prototype layout:
   - top: `WeatherBackdrop`, an animated area for the current weather (falling rain, drifting snow, lightning flashes, rolling fog, heat shimmer, swaying grass for wind, a gentle sun for clear, slow clouds for cloudy; a short screen shake on tremor runs). Under 60 lines of animation code per effect; respect the OS "reduce motion" setting.
   - region name and room name, then the description in a bordered card with a typewriter effect (tap to skip).
   - `ChoiceList`: one large button per visible choice, numbered.
   - `CommandInput`: a text field at the bottom where the player can type `/left`, `/straight`, `/right` (first, second, third visible choice), a number, or `/help`. Unknown input shows a short in character hint like "The Master doesn't understand that. Try /left, /straight or /right."
   - `StatusBar`: weather chip, moves, deaths.
3. **Outcome sheet**: bottom sheet after `death` (red, heavy haptic, "Try again"), `win` (gold, success haptic, ending name, moves, "See endings"), `restart` (neutral), and `nothing` / `blocked` (a small toast instead of a sheet).
4. **Endings (`/endings`)**: all 7 endings as cards, locked or found with the date found. Lock text gives a weather hint ("Something happens on the bridge when the sky is perfectly clear").
5. **Settings (`/settings`)**: temperature units for display, practice mode default, notifications toggle (stretch), "Delete my data" (calls `DELETE /devices/me` and resets the device id), and an About section with the school project notice and a link to the GitHub repo.

**Accessibility:** every control has an accessibility label; text scales with system font size; color is never the only signal (death also shows an icon and the word); tap targets at least 44 pt.

**Offline:** show a friendly "The Master's line is down" screen with Retry when the API is unreachable.

## 10. Testing

**API (pytest, run in CI against a real Postgres service container):**

- `test_content.py`: port every check in `tools/validate_maze.py` (valid targets and endings, every room reachable in some weather, every ending reachable in some weather, every weather with and without tremor has a reachable ending, no trap rooms).
- `test_engine.py`: generated from the seed, one test per weather rule proving the API shows and resolves it exactly as written.
- `test_weather.py`: one test per row of the mapping table plus threshold edges (39.9 vs 40 km/h, 34.9 vs 35 °C); Open Meteo mocked with `respx`: success, timeout, 500, bad JSON (fallback to clear).
- `test_api.py`: every endpoint and every error code in section 8; outcomes never leak in room payloads.
- `test_playthroughs.py`: the 7 reference routes in section 6, each must end in its ending.
- Coverage at least 90% for `engine.py` and `weather.py`.

**Mobile:** `tsc --noEmit` clean, ESLint + Prettier clean, Jest + React Native Testing Library for `commands.ts`, `ChoiceList`, `CommandInput`, `OutcomeSheet` and the endings screen. One Maestro flow in `.maestro/troll.yaml`: start in practice mode `clear`, play straight, right, bridge, wait, assert the win sheet shows "The Troll's Wish".

## 11. DevOps

- **Local:** `docker compose up` starts Postgres and the API with live reload on `localhost:8000`; `cd mobile && npx expo start` runs the app against it.
- **CI (`ci.yml`, every push and PR):** `content` job (run `tools/validate_maze.py`; fail if `docs/maze_map.dot` is out of date with the seed), `api` job (ruff, pytest with coverage, Postgres service), `mobile` job (npm ci, typecheck, lint, jest).
- **CD (`deploy-api.yml`, on main):** build the API Docker image, push to GitHub Container Registry, run Alembic migrations, deploy. Use Render or Fly.io for the API and Neon (or the host's managed Postgres) for the database; pick whichever has a free or cheapest tier at build time and **ask Kennon before creating any paid resource**. Secrets live in GitHub Actions secrets and the host's env, never in the repo.
- **Mobile builds (`mobile-preview.yml`, on tags `v*`):** EAS Build Android preview (APK), attached to the GitHub Release. iOS builds need an Apple Developer account; skip iOS distribution unless Kennon says he has one.
- **Security basics:** Dependabot for pip and npm, GitHub secret scanning, CORS limited to what the app needs, request size limits, the rate limiter from section 8, and a short `SECURITY.md`.
- **Observability:** structured JSON logs with a request id, `/health` for uptime checks, and log the weather source on every run start.

## 12. Stretch features (milestone 7)

1. **Weather alerts (push notifications):** opt in from Settings. The app registers its Expo push token, rounded location and timezone via `POST /devices`. A scheduled job (APScheduler in the API process, every 30 minutes) checks weather per unique rounded location; when a device's state changes into thunderstorm, snow, fog or clear, send one notification through the Expo Push API, for example "A thunderstorm just rolled in. Something in the Underworks has power." At most one per device per day, never between 22:00 and 08:00 local time.
2. **AI narrator (optional, off by default):** `GET /api/v1/runs/{id}` accepts `narrate=true`. `services/narrator.py` calls the Anthropic API (model from env `NARRATOR_MODEL`, key from `ANTHROPIC_API_KEY`) to rewrite the room description in 2 to 3 sentences in the mood of the current weather. Hard rules for the prompt and the code: never add, remove or rename exits or facts; on timeout (5 s), error or missing key, return the seed text; cache each (room, weather) result in `narrations` so each pair is generated once; daily call cap in config.
3. **Stats screen:** a small screen that charts `/stats` (deadliest room in each weather, most found ending).

## 13. Build order and definition of done

Work milestone by milestone. Commit after each meaningful step with clear messages. At the end of each milestone, stop and post a summary: what was built, test results, decisions made, anything in the content that looked off.

| # | Milestone | Done when |
| --- | --- | --- |
| M0 | Scaffold | Monorepo layout from section 5, `pyproject.toml`, Expo app created, ruff/ESLint/Prettier configured, CI green with placeholder tests |
| M1 | Engine and content | `content.py`, `engine.py`, `test_content.py`, `test_engine.py`, `test_playthroughs.py` (engine level) all pass |
| M2 | Weather | `weather.py` with mapping, cache, fallback, practice override; `test_weather.py` passes |
| M3 | API and database | All section 8 endpoints except stretch ones, Alembic migrations, Docker Compose, `test_api.py` passes |
| M4 | Mobile core | Start, Room, Outcome sheet, Endings, Settings working against the local API; command input works; Jest tests pass |
| M5 | Ship it | API deployed with a public URL, Android preview APK on a GitHub Release, Maestro flow passes |
| M6 | Polish | Weather animations, haptics, accessibility pass, offline screen, README complete with screenshots and a short GIF of a run |
| M7 | Stretch | Section 12 features, each behind a config flag |

## 14. README (write last)

In this order: title and one line pitch; the school project notice from section 2; a GIF of a run and 3 screenshots; "How the weather works" (the mapping table and one room shown in two weathers); the maze map image; "Try it" (APK download link, practice mode tip); tech stack with one line on why each piece was chosen; architecture diagram; run locally; API docs link; tests and CI badge; "What's new in the 2026 rebuild" (mobile app, REST API, PostgreSQL, Docker, CI/CD, 46 room maze with a validator); license. GitHub topics: `school-project`, `react-native`, `expo`, `typescript`, `fastapi`, `rest-api`, `postgresql`, `docker`, `text-adventure`, `open-meteo`.

## 15. Rules for Claude Code

1. Kennon LeJeune is the only author. Never add other names, and keep the README notice exactly as written.
2. Never commit secrets, API keys, `.env` files or real coordinates.
3. Ask before creating paid cloud resources, publishing to an app store, or making the repo public.
4. Do not edit room content unless asked; run the three tools scripts after any content change.
5. Keep game logic out of the app.
6. Prefer boring, well documented libraries; pin versions; no experimental packages.
7. Write tests with the code, not after.
8. Keep commits small and messages descriptive.
