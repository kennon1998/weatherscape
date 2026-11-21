import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlmodel import Session, delete

from app.config import settings
from app.db import get_session
from app.models import Device as DeviceRow
from app.models import DeviceIn, EndingFound, Run


def device_id(x_device_id: Annotated[str | None, Header()] = None) -> uuid.UUID:
    """The install's random id. No accounts: runs and endings hang off this."""
    try:
        return uuid.UUID(x_device_id)
    except (TypeError, ValueError):
        raise HTTPException(400, "X-Device-Id header must be a UUID") from None


Device = Annotated[uuid.UUID, Depends(device_id)]
DB = Annotated[Session, Depends(get_session)]

router = APIRouter(prefix="/devices", tags=["devices"])


@router.delete("/me", status_code=204)
def delete_my_data(device: Device, session: DB) -> Response:
    """Delete every run, run event, ending and push token for this device."""
    session.exec(delete(DeviceRow).where(DeviceRow.device_id == device))
    session.exec(delete(EndingFound).where(EndingFound.device_id == device))
    session.exec(delete(Run).where(Run.device_id == device))  # run_events go with it (ON DELETE CASCADE)
    session.commit()
    return Response(status_code=204)


@router.post("", status_code=204)
def register(body: DeviceIn, device: Device, session: DB) -> Response:
    """Stretch: turn weather alerts on (push token, rounded location, timezone) or off."""
    if not settings.notifications_enabled:
        raise HTTPException(404, "Weather alerts are not enabled on this server")
    row = session.get(DeviceRow, device) or DeviceRow(device_id=device)
    row.notify = body.notify
    if body.notify:
        row.expo_push_token, row.timezone = body.expo_push_token, body.timezone
        row.lat, row.lon = round(body.lat, 2), round(body.lon, 2)
    session.add(row)
    session.commit()
    return Response(status_code=204)
