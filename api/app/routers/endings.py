from fastapi import APIRouter
from sqlmodel import select

from app.content import CONTENT
from app.models import EndingFound, EndingOut
from app.routers.devices import DB, Device

router = APIRouter(tags=["endings"])


@router.get("/endings")
def endings(device: Device, session: DB) -> list[EndingOut]:
    found = {
        e.ending_key: e.found_at
        for e in session.exec(select(EndingFound).where(EndingFound.device_id == device))
    }
    return [EndingOut(key=k, name=name, found_at=found.get(k)) for k, name in CONTENT.endings.items()]
