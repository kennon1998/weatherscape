"""Open Meteo client: current conditions mapped to one game weather state (brief section 7)."""

import time
from dataclasses import dataclass
from typing import Literal

import httpx

from app.config import settings

State = Literal["clear", "cloudy", "rain", "snow", "thunderstorm", "wind", "fog", "extreme_heat"]
STATES: tuple[str, ...] = State.__args__
Source = Literal["live", "practice", "fallback"]

THUNDERSTORM = {95, 96, 99}
SNOW = {71, 73, 75, 77, 85, 86}
RAIN = set(range(51, 68)) | {80, 81, 82}
FOG = {45, 48}
CLOUDY = {2, 3}


@dataclass(frozen=True)
class Weather:
    state: State
    source: Source
    wmo_code: int | None = None
    temperature_c: float | None = None
    wind_kmh: float | None = None
    is_day: bool | None = None


def map_state(wmo_code: int, temperature_c: float, wind_kmh: float) -> State:
    """Priority order from the brief; first match wins."""
    if wmo_code in THUNDERSTORM:
        return "thunderstorm"
    if wmo_code in SNOW:
        return "snow"
    if wmo_code in RAIN:
        return "rain"
    if wmo_code in FOG:
        return "fog"
    if wind_kmh >= settings.wind_kmh:
        return "wind"
    if temperature_c >= settings.extreme_heat_c:
        return "extreme_heat"
    if wmo_code in CLOUDY:
        return "cloudy"
    return "clear"


# shortcut: per-process dict that never evicts; fine for one API instance, move to Postgres if we scale out.
_cache: dict[tuple[float, float], tuple[float, Weather]] = {}


def current_weather(lat: float, lon: float, practice: State | None = None) -> Weather:
    """Live weather for a rounded location, or the forced state in practice mode. Never raises."""
    if practice is not None:
        return Weather(practice, "practice")
    key = (round(lat, 2), round(lon, 2))
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    try:
        weather = _fetch(*key)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return Weather("clear", "fallback")  # not cached, so the next request retries Open Meteo
    _cache[key] = (time.monotonic() + settings.weather_cache_seconds, weather)
    return weather


def _fetch(lat: float, lon: float) -> Weather:
    # shortcut: httpx applies the timeout per phase (connect, read), not to the whole call.
    r = httpx.get(
        settings.open_meteo_url,
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "weather_code,temperature_2m,wind_speed_10m,is_day",
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
        },
        timeout=settings.weather_timeout_seconds,
    )
    r.raise_for_status()
    cur = r.json()["current"]
    code, temp, wind = int(cur["weather_code"]), float(cur["temperature_2m"]), float(cur["wind_speed_10m"])
    return Weather(map_state(code, temp, wind), "live", code, temp, wind, bool(cur["is_day"]))


class GeocodeUnavailable(Exception):
    """Open Meteo's city search failed (API: 502)."""


def geocode(query: str) -> list[dict]:
    """Up to 5 matching places as {name, region, country, lat, lon}."""
    try:
        r = httpx.get(
            settings.geocode_url,
            params={"name": query, "count": 5},
            timeout=settings.weather_timeout_seconds,
        )
        r.raise_for_status()
        results = r.json().get("results", [])  # Open Meteo omits "results" when nothing matches
        return [
            {
                "name": p["name"],
                "region": p.get("admin1"),
                "country": p.get("country"),
                "lat": p["latitude"],
                "lon": p["longitude"],
            }
            for p in results[:5]
        ]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise GeocodeUnavailable from e
