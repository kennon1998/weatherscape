"""Stretch: optional AI narrator. Rewrites a room description in the mood of the weather.

Never changes the game: exits and choices are sent separately and never pass through here. Any
problem (flag off, no key, timeout, refusal, a reply that breaks the rules, daily cap) returns the
seed text. Each (room, weather) pair is generated once and cached in the narrations table.
"""

import logging
from datetime import UTC, datetime

import anthropic
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import Session, func, select

from app.config import settings
from app.models import Narration

log = logging.getLogger(__name__)
PLACEHOLDER = "{location}"

SYSTEM = """You narrate rooms in WeatherScape, a text adventure maze with a dry, silly voice.
Rewrite the room description you are given in 2 to 3 sentences, in the mood of the current weather.
Hard rules:
- Keep every fact, object, creature, door and direction exactly as given.
- Never add, remove or rename exits, objects, creatures or facts.
- If the text contains {location}, keep that token exactly as written; it is filled in later.
- Reply with the rewritten description only: no title, no quotes, no notes."""


def narrate(session: Session, room_id: int, weather_state: str, seed: str) -> str:
    """Narrated text for this room and weather, or `seed` unchanged. `seed` keeps {location}."""
    if not settings.narrator_enabled or not settings.anthropic_api_key:
        return seed
    cached = session.exec(
        select(Narration.text).where(Narration.room_id == room_id, Narration.weather_state == weather_state)
    ).first()
    if cached:
        return cached

    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    made_today = session.exec(select(func.count()).where(Narration.created_at >= today)).one()
    if made_today >= settings.narrator_daily_cap:
        return seed

    text = _ask(seed, weather_state)
    if not _follows_rules(seed, text):
        return seed
    session.exec(
        insert(Narration)
        .values(room_id=room_id, weather_state=weather_state, text=text)
        .on_conflict_do_nothing()  # another request generated it first; both texts are fine
    )
    session.commit()
    return text


def _follows_rules(seed: str, text: str | None) -> bool:
    return bool(text) and (PLACEHOLDER in seed) == (PLACEHOLDER in text) and len(text) <= 3 * len(seed) + 200


def _ask(seed: str, weather_state: str) -> str | None:
    client = anthropic.Anthropic(
        api_key=settings.anthropic_api_key, timeout=settings.narrator_timeout_seconds, max_retries=0
    )
    try:
        response = client.beta.messages.create(
            model=settings.narrator_model,
            max_tokens=4000,
            system=SYSTEM,
            messages=[{"role": "user", "content": f"Weather: {weather_state}\n\nRoom description:\n{seed}"}],
            output_config={"effort": "low"},  # a short rewrite; deep thinking adds latency, not quality
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # if the model declines, the API retries on a fallback model
        )
    except anthropic.APIConnectionError as e:  # includes timeouts
        log.warning("narrator unreachable", extra={"fields": {"error": type(e).__name__}})
        return None
    except anthropic.APIStatusError as e:
        log.warning(
            "narrator error",
            extra={"fields": {"status": e.status_code, "request_id": e.response.headers.get("request-id")}},
        )
        return None
    if response.stop_reason != "end_turn":  # refusal, max_tokens, ...
        log.warning("narrator stopped", extra={"fields": {"stop_reason": response.stop_reason}})
        return None
    return "".join(b.text for b in response.content if b.type == "text").strip() or None
