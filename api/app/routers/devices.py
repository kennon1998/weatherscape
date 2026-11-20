import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlmodel import Session, delete

from app.db import get_session
from app.models import EndingFound, Run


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
    """Delete every run, run event and ending for this device."""
    session.exec(delete(EndingFound).where(EndingFound.device_id == device))
    session.exec(delete(Run).where(Run.device_id == device))  # run_events go with it (ON DELETE CASCADE)
    session.commit()
    return Response(status_code=204)
