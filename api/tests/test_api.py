"""Every endpoint and error code in brief section 8."""

import json

import httpx
import pytest
import respx
from sqlmodel import Session, select

from app import log
from app.config import settings
from app.content import CONTENT
from app.db import engine
from app.models import Run, RunEvent
from app.weather import STATES

ROOM_KEYS = {"id", "name", "region", "region_name", "description", "choices", "weather_state"}
RUN_KEYS = {"id", "status", "current_room", "moves", "deaths", "weather_state", "weather_source", "tremor"}
RUN_KEYS |= {"location_name", "visited_rooms", "created_at"}
TROLL = ["straight", "right", "bridge", "wait"]
OTHER_DEVICE = "0b9f4e9e-1c55-4a0c-b0a3-6f0c2b8e1d22"


def assert_no_leak(room):
    """The app only ever sees ids and text for choices; outcomes stay on the server."""
    assert set(room) == ROOM_KEYS
    assert all(set(c) == {"id", "text"} for c in room["choices"])


def start(client, **body):
    r = client.post("/api/v1/runs", json=body or {"weather": "clear", "tremor": False})
    assert r.status_code == 201, r.text
    assert_no_leak(r.json()["room"])
    return r.json()["run"]["id"]


def play(client, run_id, *choices):
    for choice_id in choices:
        r = client.post(f"/api/v1/runs/{run_id}/choose", json={"choice_id": choice_id})
        assert r.status_code == 200, r.text
        assert_no_leak(r.json()["room"])
    return r.json()


# ---------- weather, geocode, meta ----------


def test_weather_live(client):
    r = client.get("/api/v1/weather", params={"lat": 30.22, "lon": -92.02})
    assert r.json() == {
        "state": "rain",
        "wmo_code": 61,
        "temperature_c": 12.0,
        "wind_kmh": 10.0,
        "is_day": True,
        "source": "live",
    }


def test_weather_practice(client):
    r = client.get("/api/v1/weather", params={"weather": "snow"})
    assert r.json()["state"] == "snow" and r.json()["source"] == "practice"


@pytest.mark.parametrize(
    "params", [{}, {"lat": 30}, {"lat": 91, "lon": 0}, {"lat": 0, "lon": 181}, {"weather": "hail"}]
)
def test_weather_bad_params(client, params):
    assert client.get("/api/v1/weather", params=params).status_code == 422


@respx.mock
def test_geocode(client):
    place = {
        "name": "Lafayette",
        "admin1": "Louisiana",
        "country": "United States",
        "latitude": 30.22,
        "longitude": -92.02,
    }
    respx.get(settings.geocode_url).respond(json={"results": [place] * 7})
    r = client.get("/api/v1/geocode", params={"q": "Lafayette"})
    assert r.status_code == 200
    assert (
        r.json()
        == [
            {
                "name": "Lafayette",
                "region": "Louisiana",
                "country": "United States",
                "lat": 30.22,
                "lon": -92.02,
            }
        ]
        * 5
    )


@respx.mock
def test_geocode_no_match(client):
    respx.get(settings.geocode_url).respond(json={"generationtime_ms": 0.1})
    assert client.get("/api/v1/geocode", params={"q": "Zzzzz"}).json() == []


@respx.mock
@pytest.mark.parametrize(
    "reply", [httpx.Response(500), httpx.ConnectTimeout("slow"), httpx.Response(200, text="x")]
)
def test_geocode_upstream_failure(client, reply):
    route = respx.get(settings.geocode_url)
    route.mock(side_effect=reply) if isinstance(reply, Exception) else route.mock(return_value=reply)
    assert client.get("/api/v1/geocode", params={"q": "Lafayette"}).status_code == 502


def test_geocode_query_too_short(client):
    assert client.get("/api/v1/geocode", params={"q": "L"}).status_code == 422


def test_meta(client):
    assert client.get("/api/v1/meta").json() == {
        "regions": CONTENT.regions,
        "endings": CONTENT.endings,
        "weather_states": list(STATES),
        "features": {"stats": True, "narrator": False, "notifications": False},
    }


# ---------- device id ----------


@pytest.mark.parametrize(
    "headers", [{"X-Device-Id": ""}, {"X-Device-Id": "not-a-uuid"}, {"X-Device-Id": "123"}]
)
@pytest.mark.parametrize(
    "method, path",
    [
        ("post", "/api/v1/runs"),
        ("get", "/api/v1/runs/6f1c2c0e-8f7a-4f53-9f0e-2d7a7f3b9a10"),
        ("post", "/api/v1/runs/6f1c2c0e-8f7a-4f53-9f0e-2d7a7f3b9a10/choose"),
        ("get", "/api/v1/endings"),
        ("delete", "/api/v1/devices/me"),
    ],
)
def test_bad_device_id_is_400(client, method, path, headers):
    r = client.request(method, path, headers=headers, json={"weather": "clear", "choice_id": "left"})
    assert r.status_code == 400


def test_missing_device_id_is_400(client):
    client.headers.pop("X-Device-Id")
    assert client.get("/api/v1/endings").status_code == 400


# ---------- runs ----------


def test_create_live_run(client):
    r = client.post("/api/v1/runs", json={"lat": 30.2241, "lon": -92.0198, "location_name": "Lafayette"})
    assert r.status_code == 201
    run, room = r.json()["run"], r.json()["room"]
    assert set(run) == RUN_KEYS
    assert (run["status"], run["current_room"], run["moves"], run["deaths"]) == ("active", 1, 0, 0)
    assert (run["weather_state"], run["weather_source"], run["visited_rooms"]) == ("rain", "live", [1])
    assert room["id"] == 1 and "Lafayette" in room["description"] and room["weather_state"] == "rain"
    with Session(engine) as s:
        stored = s.get(Run, run["id"])
        assert (stored.lat, stored.lon) == (30.22, -92.02)  # only rounded coordinates are stored


def test_create_practice_run_with_tremor(client):
    r = client.post("/api/v1/runs", json={"weather": "fog", "tremor": True})
    run = r.json()["run"]
    assert (run["weather_state"], run["weather_source"], run["tremor"]) == ("fog", "practice", True)
    assert "your area" in r.json()["room"]["description"]


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"lat": 30},
        {"lat": 30, "lon": -92, "tremor": True},
        {"weather": "hail"},
        {"weather": "clear", "location_name": "x" * 101},
        {"lat": -91, "lon": 0},
    ],
)
def test_create_run_validation(client, body):
    assert client.post("/api/v1/runs", json=body).status_code == 422


def test_resume_run(client):
    run_id = start(client)
    play(client, run_id, "left")
    r = client.get(f"/api/v1/runs/{run_id}")
    assert r.status_code == 200
    assert r.json()["run"]["current_room"] == 2 and r.json()["room"]["name"] == "Lake"
    assert_no_leak(r.json()["room"])


def test_unknown_run_is_404(client):
    missing = "00000000-0000-4000-8000-000000000000"
    assert client.get(f"/api/v1/runs/{missing}").status_code == 404
    assert client.post(f"/api/v1/runs/{missing}/choose", json={"choice_id": "left"}).status_code == 404
    assert client.post(f"/api/v1/runs/{missing}/restart").status_code == 404


def test_other_devices_run_is_403(client):
    run_id = start(client)
    other = {"X-Device-Id": OTHER_DEVICE}
    assert client.get(f"/api/v1/runs/{run_id}", headers=other).status_code == 403
    assert (
        client.post(f"/api/v1/runs/{run_id}/choose", json={"choice_id": "left"}, headers=other).status_code
        == 403
    )
    assert client.post(f"/api/v1/runs/{run_id}/restart", headers=other).status_code == 403


def test_choose_move(client):
    run_id = start(client)
    body = play(client, run_id, "left")
    assert (body["outcome"], body["message"], body["ending"]) == ("move", None, None)
    assert (body["run"]["current_room"], body["run"]["moves"], body["run"]["visited_rooms"]) == (2, 1, [1, 2])


def test_invisible_choice_is_422(client):
    run_id = start(client)  # clear weather: the lake has no ice path
    play(client, run_id, "left")
    r = client.post(f"/api/v1/runs/{run_id}/choose", json={"choice_id": "ice"})
    assert r.status_code == 422
    assert client.get(f"/api/v1/runs/{run_id}").json()["run"]["moves"] == 1  # nothing was recorded


def test_choose_death(client):
    run_id = start(client, weather="rain", tremor=False)
    body = play(client, run_id, "left", "boat")
    assert body["outcome"] == "death" and body["message"]
    assert (body["run"]["current_room"], body["run"]["deaths"], body["run"]["moves"]) == (1, 1, 2)


def test_win_then_409(client):
    run_id = start(client)
    body = play(client, run_id, *TROLL)
    assert (body["outcome"], body["ending"], body["run"]["status"]) == ("win", "troll", "won")
    r = client.post(f"/api/v1/runs/{run_id}/choose", json={"choice_id": "wait"})
    assert r.status_code == 409


def test_restart_keeps_weather_and_resets_counters(client):
    run_id = start(client, weather="rain", tremor=True)
    play(client, run_id, "left", "boat", "left")
    r = client.post(f"/api/v1/runs/{run_id}/restart")
    run = r.json()["run"]
    assert (run["current_room"], run["moves"], run["deaths"], run["visited_rooms"]) == (1, 0, 0, [1])
    assert (run["weather_state"], run["tremor"], run["status"]) == ("rain", True, "active")
    assert_no_leak(r.json()["room"])


def test_restart_after_win_plays_again(client):
    run_id = start(client)
    play(client, run_id, *TROLL)
    assert client.post(f"/api/v1/runs/{run_id}/restart").json()["run"]["status"] == "active"
    assert play(client, run_id, "straight")["run"]["current_room"] != 1


def test_every_weather_payload_has_no_leaks(client):
    for state in STATES:
        for tremor in (False, True):
            start(client, weather=state, tremor=tremor)


def test_events_are_recorded(client):
    run_id = start(client, weather="rain", tremor=False)
    play(client, run_id, "left", "boat")
    with Session(engine) as s:
        events = s.exec(select(RunEvent).order_by(RunEvent.id)).all()
    assert [(e.room_id, e.choice_id, e.outcome, e.weather_state) for e in events] == [
        (1, "left", "move", "rain"),
        (2, "boat", "death", "rain"),
    ]


# ---------- endings, stats, delete ----------


def test_endings(client):
    assert [e["found_at"] for e in client.get("/api/v1/endings").json()] == [None] * 7
    play(client, start(client), *TROLL)
    endings = client.get("/api/v1/endings").json()
    assert [e["key"] for e in endings] == list(CONTENT.endings)
    first_found = next(e["found_at"] for e in endings if e["key"] == "troll")
    assert first_found and all(e["found_at"] is None for e in endings if e["key"] != "troll")

    play(client, start(client), *TROLL)  # finding it again keeps the first date
    again = client.get("/api/v1/endings").json()
    assert next(e["found_at"] for e in again if e["key"] == "troll") == first_found
    other = client.get("/api/v1/endings", headers={"X-Device-Id": OTHER_DEVICE}).json()
    assert all(e["found_at"] is None for e in other)


def test_stats(client):
    assert client.get("/api/v1/stats").json() == {
        "deaths": [],
        "most_found_ending": None,
        "average_moves_to_win": None,
    }
    play(client, start(client, weather="rain", tremor=False), "left", "boat", "left", "boat")
    play(client, start(client), *TROLL)  # 4 moves
    other = {"X-Device-Id": OTHER_DEVICE}
    client.headers.update(other)
    play(client, start(client), *TROLL)  # 4 moves
    play(client, start(client, weather="cloudy", tremor=False), "straight", "left", "tapestry", "left", "sit")

    stats = client.get("/api/v1/stats").json()
    assert stats == {
        "deaths": [{"room_id": 2, "room_name": "Lake", "weather_state": "rain", "deaths": 2}],
        "most_found_ending": {"key": "troll", "name": "The Troll's Wish", "count": 2},
        "average_moves_to_win": 4.3,
    }


def test_delete_my_data(client):
    other = {"X-Device-Id": OTHER_DEVICE}
    mine = start(client)
    play(client, mine, *TROLL)
    theirs = client.post("/api/v1/runs", json={"weather": "clear", "tremor": False}, headers=other).json()[
        "run"
    ]["id"]
    for choice_id in TROLL:
        client.post(f"/api/v1/runs/{theirs}/choose", json={"choice_id": choice_id}, headers=other)

    assert client.delete("/api/v1/devices/me").status_code == 204
    assert client.get(f"/api/v1/runs/{mine}").status_code == 404
    assert all(e["found_at"] is None for e in client.get("/api/v1/endings").json())
    with Session(engine) as s:
        assert not s.exec(select(RunEvent).where(RunEvent.run_id == mine)).all()
    # The other device keeps everything.
    assert client.get(f"/api/v1/runs/{theirs}", headers=other).status_code == 200
    assert any(e["found_at"] for e in client.get("/api/v1/endings", headers=other).json())


def test_rate_limit_is_429(client, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_per_minute", 3)
    assert [client.get("/api/v1/meta").status_code for _ in range(4)] == [200, 200, 200, 429]
    assert client.get("/api/v1/meta", headers={"X-Device-Id": OTHER_DEVICE}).status_code == 200
    assert client.get("/health").status_code == 200  # uptime checks are never limited


# ---------- operations ----------


def test_request_id_is_echoed(client):
    assert client.get("/api/v1/meta", headers={"X-Request-Id": "abc123"}).headers["X-Request-Id"] == "abc123"
    assert len(client.get("/api/v1/meta").headers["X-Request-Id"]) == 32


def test_large_body_is_413(client):
    r = client.post(
        "/api/v1/runs", content=b"{" + b" " * 20_000 + b"}", headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 413


def test_run_start_logs_weather_source_as_json(client, caplog):
    start(client, weather="snow", tremor=False)
    record = next(r for r in caplog.records if r.getMessage() == "run started")
    assert record.fields["source"] == "practice" and record.fields["weather"] == "snow"
    line = json.loads(log.JsonFormatter().format(record))
    assert line["msg"] == "run started" and line["source"] == "practice" and "request_id" in line
