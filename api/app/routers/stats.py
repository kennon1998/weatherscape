from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.config import settings
from app.content import CONTENT
from app.models import EndingCount, EndingFound, RoomDeaths, Run, RunEvent, Stats
from app.routers.devices import DB

router = APIRouter(tags=["stats"])


@router.get("/stats")
def stats(session: DB) -> Stats:
    """Aggregates across all players. No device data leaves this endpoint."""
    if not settings.stats_enabled:
        raise HTTPException(404, "Stats are not enabled on this server")
    deaths = session.exec(
        select(RunEvent.room_id, RunEvent.weather_state, func.count())
        .where(RunEvent.outcome == "death")
        .group_by(RunEvent.room_id, RunEvent.weather_state)
        .order_by(func.count().desc(), RunEvent.room_id)
    ).all()
    top = session.exec(
        select(EndingFound.ending_key, func.count())
        .group_by(EndingFound.ending_key)
        .order_by(func.count().desc(), EndingFound.ending_key)
        .limit(1)
    ).first()
    avg_moves = session.exec(select(func.avg(Run.moves)).where(Run.status == "won")).one()
    return Stats(
        deaths=[
            RoomDeaths(room_id=r, room_name=CONTENT.rooms[r].name, weather_state=w, deaths=n)
            for r, w, n in deaths
        ],
        most_found_ending=top and EndingCount(key=top[0], name=CONTENT.endings[top[0]], count=top[1]),
        average_moves_to_win=None if avg_moves is None else round(float(avg_moves), 1),
    )
