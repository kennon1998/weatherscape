from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app import weather
from app.models import Place, WeatherOut

router = APIRouter(tags=["weather"])


@router.get("/weather")
def get_weather(
    lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
    lon: Annotated[float | None, Query(ge=-180, le=180)] = None,
    practice: Annotated[weather.State | None, Query(alias="weather")] = None,
) -> WeatherOut:
    if practice is None and (lat is None or lon is None):
        raise HTTPException(422, "send lat and lon, or weather for practice mode")
    w = weather.current_weather(lat or 0, lon or 0, practice)
    return WeatherOut(**w.__dict__)


@router.get("/geocode")
def geocode(q: Annotated[str, Query(min_length=2, max_length=100)]) -> list[Place]:
    try:
        return [Place(**p) for p in weather.geocode(q)]
    except weather.GeocodeUnavailable:
        raise HTTPException(502, "City search is unavailable right now") from None
