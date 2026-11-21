"""Milestone 7 stretch features: feature flags, AI narrator, weather alerts."""

from datetime import UTC, datetime
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
import respx
from sqlmodel import Session, select

from app import weather
from app.config import settings
from app.db import engine
from app.models import Device, Narration
from app.services import narrator, notifier

DEVICE = "6f1c2c0e-8f7a-4f53-9f0e-2d7a7f3b9a10"
TOKEN = "ExponentPushToken[abc123]"
NARRATED = "Rain drums on the walls. A note on the floor mentions {location}. It is damp and unwelcoming."


def new_run(client, **body):
    body = body or {"weather": "rain", "tremor": False, "location_name": "Lafayette"}
    return client.post("/api/v1/runs", json=body).json()["run"]["id"]


# ---------- flags ----------


def test_features_default(client):
    assert client.get("/api/v1/meta").json()["features"] == {
        "stats": True,
        "narrator": False,
        "notifications": False,
    }


def test_stats_flag_off_is_404(client, monkeypatch):
    monkeypatch.setattr(settings, "stats_enabled", False)
    assert client.get("/api/v1/stats").status_code == 404


# ---------- narrator ----------


@pytest.fixture
def narrator_on(monkeypatch):
    monkeypatch.setattr(settings, "narrator_enabled", True)
    monkeypatch.setattr(settings, "anthropic_api_key", "test-key")
    calls = []

    def fake_ask(seed, weather_state):
        calls.append((seed, weather_state))
        return NARRATED

    monkeypatch.setattr(narrator, "_ask", fake_ask)
    return calls


def test_narrated_room_is_generated_once_and_cached(client, narrator_on):
    run_id = new_run(client)
    assert client.get("/api/v1/meta").json()["features"]["narrator"] is True
    for _ in range(2):
        room = client.get(f"/api/v1/runs/{run_id}", params={"narrate": True}).json()["room"]
        assert room["description"] == NARRATED.replace("{location}", "Lafayette")
    assert len(narrator_on) == 1
    seed, state = narrator_on[0]
    assert state == "rain" and "{location}" in seed  # the cached text never contains a real place
    assert [c["id"] for c in room["choices"]] == ["left", "straight", "right"]  # exits untouched


def test_without_narrate_param_the_seed_text_is_used(client, narrator_on):
    run_id = new_run(client)
    room = client.get(f"/api/v1/runs/{run_id}").json()["room"]
    assert room["description"].startswith("You are in an empty room.")
    assert not narrator_on


def test_flag_off_or_no_key_uses_seed(client, narrator_on, monkeypatch):
    run_id = new_run(client)
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    room = client.get(f"/api/v1/runs/{run_id}", params={"narrate": True}).json()["room"]
    assert room["description"].startswith("You are in an empty room.") and not narrator_on


def test_tremor_runs_are_not_narrated(client, narrator_on):
    run_id = new_run(client, weather="rain", tremor=True)
    client.get(f"/api/v1/runs/{run_id}", params={"narrate": True})
    assert not narrator_on


@pytest.mark.parametrize(
    "reply",
    [None, "", "A room. No placeholder here.", "{location} " + "x" * 5000],
    ids=["error", "empty", "dropped-location", "too-long"],
)
def test_bad_replies_fall_back_and_are_not_cached(client, monkeypatch, narrator_on, reply):
    monkeypatch.setattr(narrator, "_ask", lambda seed, w: reply)
    run_id = new_run(client)
    room = client.get(f"/api/v1/runs/{run_id}", params={"narrate": True}).json()["room"]
    assert room["description"].startswith("You are in an empty room.")
    with Session(engine) as s:
        assert not s.exec(select(Narration)).all()


def test_daily_cap(client, narrator_on, monkeypatch):
    monkeypatch.setattr(settings, "narrator_daily_cap", 0)
    client.get(f"/api/v1/runs/{new_run(client)}", params={"narrate": True})
    assert not narrator_on


class FakeAnthropic:
    """Stands in for anthropic.Anthropic; records the request and returns or raises `result`."""

    def __init__(self, result):
        self.result, self.kwargs = result, None
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.kwargs = kwargs
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def fake_client(monkeypatch, result):
    fake = FakeAnthropic(result)
    monkeypatch.setattr(narrator.anthropic, "Anthropic", lambda **_: fake)
    return fake


def test_ask_sends_the_rules_and_returns_text(monkeypatch):
    reply = SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=" Damp. ")])
    fake = fake_client(monkeypatch, reply)
    assert narrator._ask("A room.", "rain") == "Damp."
    assert fake.kwargs["model"] == settings.narrator_model
    assert fake.kwargs["fallbacks"] == "default" and fake.kwargs["output_config"] == {"effort": "low"}
    assert "Never add, remove or rename exits" in fake.kwargs["system"]
    assert "Weather: rain" in fake.kwargs["messages"][0]["content"]


REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


@pytest.mark.parametrize(
    "result",
    [
        anthropic.APITimeoutError(request=REQUEST),
        anthropic.APIConnectionError(request=REQUEST),
        anthropic.InternalServerError("boom", response=httpx2.Response(500, request=REQUEST), body=None),
        SimpleNamespace(stop_reason="refusal", content=[]),
        SimpleNamespace(stop_reason="max_tokens", content=[SimpleNamespace(type="text", text="cut")]),
    ],
    ids=["timeout", "network", "500", "refusal", "max-tokens"],
)
def test_ask_failures_return_none(monkeypatch, result):
    fake_client(monkeypatch, result)
    assert narrator._ask("A room.", "rain") is None


# ---------- weather alerts ----------


@pytest.fixture
def alerts_on(monkeypatch):
    monkeypatch.setattr(settings, "notifications_enabled", True)


def subscribe(client, **overrides):
    body = {
        "notify": True,
        "expo_push_token": TOKEN,
        "lat": 30.2241,
        "lon": -92.0198,
        "timezone": "America/Chicago",
    }
    return client.post("/api/v1/devices", json={**body, **overrides})


def test_alerts_flag_off_is_404(client):
    assert subscribe(client).status_code == 404


def test_subscribe_stores_rounded_location(client, alerts_on):
    assert subscribe(client).status_code == 204
    with Session(engine) as s:
        d = s.get(Device, DEVICE)
        assert (d.notify, d.expo_push_token, d.lat, d.lon, d.timezone) == (
            True,
            TOKEN,
            30.22,
            -92.02,
            "America/Chicago",
        )
    assert client.post("/api/v1/devices", json={"notify": False}).status_code == 204
    with Session(engine) as s:
        assert s.get(Device, DEVICE).notify is False


@pytest.mark.parametrize(
    "overrides",
    [{"expo_push_token": None}, {"expo_push_token": "not-a-token"}, {"timezone": "Mars/Base"}, {"lat": 99}],
)
def test_subscribe_validation(client, alerts_on, overrides):
    assert subscribe(client, **overrides).status_code == 422


def test_delete_my_data_removes_the_push_token(client, alerts_on):
    subscribe(client)
    client.delete("/api/v1/devices/me")
    with Session(engine) as s:
        assert s.get(Device, DEVICE) is None


def add_device(session, **fields):
    d = Device(device_id=DEVICE, expo_push_token=TOKEN, lat=30.22, lon=-92.02, timezone="America/Chicago")
    for k, v in {"notify": True, **fields}.items():
        setattr(d, k, v)
    session.add(d)
    session.commit()
    return d


NOON_CHICAGO = datetime(2026, 11, 20, 18, 0, tzinfo=UTC)  # 12:00 in America/Chicago
NIGHT_CHICAGO = datetime(2026, 11, 21, 5, 0, tzinfo=UTC)  # 23:00 the day before


def live(monkeypatch, state, source="live"):
    monkeypatch.setattr(notifier, "current_weather", lambda lat, lon: weather.Weather(state, source))


def test_first_check_only_records_the_weather(client, monkeypatch):
    live(monkeypatch, "thunderstorm")
    with Session(engine) as s:
        add_device(s, last_state=None)
        assert notifier.check_weather(s, NOON_CHICAGO) == []
        assert s.get(Device, DEVICE).last_state == "thunderstorm"


@pytest.mark.parametrize(
    "state, last_notified, now, alerts",
    [
        ("thunderstorm", None, NOON_CHICAGO, 1),
        ("rain", None, NOON_CHICAGO, 0),  # not an alert weather
        ("thunderstorm", None, NIGHT_CHICAGO, 0),  # quiet hours
        ("thunderstorm", datetime(2026, 11, 20, 15, 0, tzinfo=UTC), NOON_CHICAGO, 0),  # already today
        ("thunderstorm", datetime(2026, 11, 19, 18, 0, tzinfo=UTC), NOON_CHICAGO, 1),  # yesterday
    ],
)
def test_alert_rules(client, monkeypatch, state, last_notified, now, alerts):
    live(monkeypatch, state)
    with Session(engine) as s:
        add_device(s, last_state="cloudy", last_notified_at=last_notified)
        messages = notifier.check_weather(s, now)
        assert len(messages) == alerts
        assert s.get(Device, DEVICE).last_state == state
    if alerts:
        assert messages[0] == {"to": TOKEN, "title": "WeatherScape", "body": notifier.ALERTS[state]}


def test_fallback_weather_never_alerts(client, monkeypatch):
    live(monkeypatch, "clear", source="fallback")
    with Session(engine) as s:
        add_device(s, last_state="cloudy")
        assert notifier.check_weather(s, NOON_CHICAGO) == []
        assert s.get(Device, DEVICE).last_state == "cloudy"


@respx.mock
def test_send_switches_off_unregistered_tokens(client):
    route = respx.post(settings.expo_push_url).respond(
        json={"data": [{"status": "error", "details": {"error": "DeviceNotRegistered"}}]}
    )
    with Session(engine) as s:
        add_device(s)
        notifier.send(s, [{"to": TOKEN, "title": "WeatherScape", "body": "hi"}])
        assert route.called and s.get(Device, DEVICE).notify is False


@respx.mock
def test_send_survives_expo_errors(client):
    respx.post(settings.expo_push_url).respond(500)
    with Session(engine) as s:
        add_device(s)
        notifier.send(s, [{"to": TOKEN, "title": "WeatherScape", "body": "hi"}])
        assert s.get(Device, DEVICE).notify is True
