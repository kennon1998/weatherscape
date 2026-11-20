from fastapi import APIRouter

from app.content import CONTENT
from app.models import Meta
from app.weather import STATES

router = APIRouter(tags=["rooms"])


@router.get("/meta")
def meta() -> Meta:
    """Labels for the app: region names, ending names, weather states."""
    return Meta(regions=CONTENT.regions, endings=CONTENT.endings, weather_states=list(STATES))
