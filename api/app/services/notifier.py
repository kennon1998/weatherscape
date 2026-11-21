"""Stretch: weather alert push notifications through the Expo Push API.

Every `notify_every_minutes`, check the weather once per unique rounded location. When a device's
weather changes into one of ALERTS, send one notification, at most one per device per local day and
never between 22:00 and 08:00 local time.
"""

import logging
from collections import defaultdict
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import httpx
from sqlmodel import Session, select

from app.config import settings
from app.db import engine
from app.models import Device
from app.weather import current_weather

log = logging.getLogger(__name__)

ALERTS = {
    "thunderstorm": "A thunderstorm just rolled in. Something in the Underworks has power.",
    "snow": "It's snowing where you are. The lake in the Drowned Wing has frozen over.",
    "fog": "Fog has rolled in. Somewhere in the maze, a lighthouse beam is sweeping.",
    "clear": "The sky is perfectly clear. Something is happening on the bridge.",
}
QUIET_FROM, QUIET_UNTIL = 22, 8


def may_notify(device: Device, now: datetime) -> bool:
    local = now.astimezone(ZoneInfo(device.timezone))
    if local.hour >= QUIET_FROM or local.hour < QUIET_UNTIL:
        return False
    last = device.last_notified_at
    return last is None or last.astimezone(local.tzinfo).date() != local.date()


def check_weather(session: Session, now: datetime | None = None) -> list[dict]:
    """Update every subscribed device's weather and return the push messages to send."""
    now = now or datetime.now(UTC)
    by_place: dict[tuple[float, float], list[Device]] = defaultdict(list)
    for d in session.exec(select(Device).where(Device.notify)):
        by_place[(d.lat, d.lon)].append(d)

    messages = []
    for (lat, lon), devices in by_place.items():
        weather = current_weather(lat, lon)
        if weather.source != "live":
            continue  # never alert on fallback weather
        for d in devices:
            changed = d.last_state is not None and d.last_state != weather.state
            d.last_state = weather.state
            if changed and weather.state in ALERTS and may_notify(d, now):
                d.last_notified_at = now
                messages.append(
                    {"to": d.expo_push_token, "title": "WeatherScape", "body": ALERTS[weather.state]}
                )
    session.commit()
    return messages


def send(session: Session, messages: list[dict]) -> None:
    """Send in batches of 100 (Expo's limit). Tokens Expo reports as gone are switched off."""
    for i in range(0, len(messages), 100):
        batch = messages[i : i + 100]
        try:
            r = httpx.post(settings.expo_push_url, json=batch, timeout=10)
            r.raise_for_status()
            tickets = r.json()["data"]
        except (httpx.HTTPError, ValueError, KeyError) as e:
            log.warning(
                "push send failed", extra={"fields": {"error": type(e).__name__, "count": len(batch)}}
            )
            continue
        gone = [
            m["to"]
            for m, t in zip(batch, tickets, strict=False)
            if t.get("details", {}).get("error") == "DeviceNotRegistered"
        ]
        for d in session.exec(select(Device).where(Device.expo_push_token.in_(gone))):
            d.notify = False
        session.commit()
        log.info("push sent", extra={"fields": {"count": len(batch), "unregistered": len(gone)}})


def run_once() -> None:
    """The scheduled job."""
    with Session(engine) as session:
        send(session, check_weather(session))
