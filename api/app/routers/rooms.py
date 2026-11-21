from fastapi import APIRouter

from app.config import settings
from app.content import CONTENT
from app.models import Features, Meta
from app.weather import STATES

router = APIRouter(tags=["rooms"])


@router.get("/meta")
def meta() -> Meta:
    """Labels for the app: region names, ending names, weather states, and which extras are on."""
    features = Features(
        stats=settings.stats_enabled,
        narrator=settings.narrator_enabled and bool(settings.anthropic_api_key),
        notifications=settings.notifications_enabled,
    )
    return Meta(
        regions=CONTENT.regions, endings=CONTENT.endings, weather_states=list(STATES), features=features
    )
