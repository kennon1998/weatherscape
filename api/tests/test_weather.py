import httpx
import pytest
import respx

from app import weather
from app.config import settings
from app.content import CONTENT
from app.weather import STATES, current_weather, map_state

URL = settings.open_meteo_url


@pytest.fixture(autouse=True)
def empty_cache():
    weather._cache.clear()


def body(code=0, temp=20.0, wind=10.0, is_day=1):
    return {
        "current": {"weather_code": code, "temperature_2m": temp, "wind_speed_10m": wind, "is_day": is_day}
    }


def test_states_match_content():
    assert set(STATES) | {"tremor"} == set(CONTENT.weather_states)


@pytest.mark.parametrize(
    "codes, temp, wind, state",
    [
        ([95, 96, 99], 40, 80, "thunderstorm"),  # beats wind and heat
        ([71, 73, 75, 77, 85, 86], 0, 50, "snow"),
        ([51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82], 20, 50, "rain"),
        ([45, 48], 20, 50, "fog"),
        ([0, 1, 2, 3], 40, 40, "wind"),  # beats heat and cloud
        ([0, 1, 2, 3], 35, 10, "extreme_heat"),  # beats cloud
        ([2, 3], 20, 10, "cloudy"),
        ([0, 1, 4, 10, 50, 68, 70, 83, 94, 100], 20, 10, "clear"),  # 0, 1 and anything else
    ],
)
def test_mapping_table(codes, temp, wind, state):
    for code in codes:
        assert map_state(code, temp, wind) == state, code


@pytest.mark.parametrize(
    "temp, wind, state",
    [(20, 39.9, "clear"), (20, 40, "wind"), (34.9, 10, "clear"), (35, 10, "extreme_heat")],
)
def test_threshold_edges(temp, wind, state):
    assert map_state(0, temp, wind) == state


@respx.mock
def test_live_weather():
    route = respx.get(URL).respond(json=body(code=3, temp=12.5, wind=7.2, is_day=0))
    w = current_weather(30.224, -92.019)
    assert w == weather.Weather("cloudy", "live", 3, 12.5, 7.2, False)
    params = route.calls.last.request.url.params
    assert (params["latitude"], params["longitude"]) == ("30.22", "-92.02")
    assert params["current"] == "weather_code,temperature_2m,wind_speed_10m,is_day"


@respx.mock
def test_cache_per_rounded_location(monkeypatch):
    route = respx.get(URL).respond(json=body(code=61))
    now = 1000.0
    monkeypatch.setattr(weather.time, "monotonic", lambda: now)
    assert current_weather(30.221, -92.019).state == "rain"
    assert current_weather(30.224, -92.021).state == "rain"  # same rounded cell
    assert route.call_count == 1
    now += settings.weather_cache_seconds + 1
    current_weather(30.22, -92.02)
    assert route.call_count == 2


@pytest.mark.parametrize(
    "mock",
    [
        lambda r: r.mock(side_effect=httpx.ReadTimeout("slow")),
        lambda r: r.respond(500),
        lambda r: r.respond(text="not json"),
        lambda r: r.respond(json={"current": {}}),
        lambda r: r.respond(json={"current": {**body()["current"], "weather_code": None}}),
    ],
    ids=["timeout", "500", "bad-json", "missing-fields", "null-code"],
)
@respx.mock
def test_failures_fall_back_to_clear(mock):
    route = respx.get(URL)
    mock(route)
    assert current_weather(30.22, -92.02) == weather.Weather("clear", "fallback")
    current_weather(30.22, -92.02)
    assert route.call_count == 2  # fallbacks are not cached


@respx.mock
def test_timeout_is_configured():
    route = respx.get(URL).respond(json=body())
    current_weather(1, 1)
    assert route.calls.last.request.extensions["timeout"]["read"] == settings.weather_timeout_seconds


@respx.mock
def test_practice_mode_skips_open_meteo():
    route = respx.get(URL)
    assert current_weather(30.22, -92.02, practice="snow") == weather.Weather("snow", "practice")
    assert not route.called


@pytest.mark.parametrize(
    "url", ["postgres://u:p@h/db?sslmode=require", "postgresql://u:p@h/db?sslmode=require"]
)
def test_database_url_uses_psycopg3(url):
    from app.config import Settings

    assert Settings(database_url=url).database_url == "postgresql+psycopg://u:p@h/db?sslmode=require"
