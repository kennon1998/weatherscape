import logging
import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import Session

from app import engine
from app.config import settings
from app.content import CONTENT
from app.models import (
    ChoiceOut,
    ChooseIn,
    ChooseOut,
    EndingFound,
    RoomOut,
    Run,
    RunCreate,
    RunEvent,
    RunOut,
    RunWithRoom,
)
from app.routers.devices import DB, Device
from app.services import narrator
from app.weather import current_weather

log = logging.getLogger(__name__)
router = APIRouter(prefix="/runs", tags=["runs"])


def room_out(run: Run, session: Session | None = None) -> RoomOut:
    """The room as the app shows it. Pass a session to use the AI narrator (stretch)."""
    room = CONTENT.rooms[run.current_room]
    resolved = engine.resolve(room, run.weather_state, run.tremor, narrator.PLACEHOLDER)
    description = resolved.description
    if session is not None and not run.tremor:  # tremor text varies per run, so it isn't cached
        description = narrator.narrate(session, room.id, run.weather_state, description)
    description = description.replace(narrator.PLACEHOLDER, run.location_name or "your area")
    return RoomOut(
        id=room.id,
        name=room.name,
        region=room.region,
        region_name=CONTENT.regions[room.region],
        description=description,
        choices=[ChoiceOut(id=c.id, text=c.text) for c in resolved.choices],  # never outcome/to/message
        weather_state=run.weather_state,
    )


def with_room(run: Run, session: Session | None = None) -> RunWithRoom:
    return RunWithRoom(run=RunOut.model_validate(run, from_attributes=True), room=room_out(run, session))


def load_run(session: Session, run_id: uuid.UUID, device: uuid.UUID, lock: bool = False) -> Run:
    # Row lock so two taps on the same run can't both read the old state and lose a move.
    run = session.get(Run, run_id, with_for_update=lock)
    if run is None:
        raise HTTPException(404, "Run not found")
    if run.device_id != device:
        raise HTTPException(403, "This run belongs to another device")
    return run


def save_state(run: Run, state: engine.RunState) -> None:
    run.current_room, run.moves, run.deaths = state.current_room, state.moves, state.deaths
    run.status, run.visited_rooms = state.status, list(state.visited_rooms)


@router.post("", status_code=201)
def create_run(body: RunCreate, device: Device, session: DB) -> RunWithRoom:
    run_id = uuid.uuid4()
    if body.weather is not None:
        weather = current_weather(0, 0, practice=body.weather)
        tremor = body.tremor
    else:
        weather = current_weather(body.lat, body.lon)
        tremor = None
    if tremor is None:
        tremor = engine.roll_tremor(str(run_id), settings.tremor_chance)
    state = engine.new_run(CONTENT, weather.state, tremor)
    run = Run(
        id=run_id,
        device_id=device,
        location_name=body.location_name,
        lat=None if body.lat is None else round(body.lat, 2),
        lon=None if body.lon is None else round(body.lon, 2),
        weather_state=weather.state,
        weather_source=weather.source,
        tremor=tremor,
        current_room=state.current_room,
        visited_rooms=list(state.visited_rooms),
    )
    session.add(run)
    session.commit()
    fields = {"run_id": run.id, "weather": weather.state, "source": weather.source, "tremor": tremor}
    log.info("run started", extra={"fields": fields})
    return with_room(run)


@router.get("/{run_id}")
def get_run(run_id: uuid.UUID, device: Device, session: DB, narrate: bool = False) -> RunWithRoom:
    """Resume a run. `narrate=true` asks the optional AI narrator to retell the room."""
    return with_room(load_run(session, run_id, device), session if narrate else None)


@router.post("/{run_id}/choose")
def choose(run_id: uuid.UUID, body: ChooseIn, device: Device, session: DB) -> ChooseOut:
    run = load_run(session, run_id, device, lock=True)
    state = engine.RunState(
        run.current_room, run.weather_state, run.tremor, run.moves, run.deaths, run.status,
        tuple(run.visited_rooms),
    )  # fmt: skip
    try:
        result = engine.choose(CONTENT, state, body.choice_id)
    except engine.RunFinished:
        raise HTTPException(409, "This run is already over") from None
    except engine.ChoiceNotVisible:
        raise HTTPException(422, "That choice isn't available here") from None

    session.add(
        RunEvent(
            run_id=run.id,
            room_id=run.current_room,
            choice_id=body.choice_id,
            outcome=result.outcome,
            weather_state=run.weather_state,
        )
    )
    save_state(run, result.run)
    if result.outcome == "win":
        session.exec(
            insert(EndingFound)
            .values(device_id=device, ending_key=result.ending, run_id=run.id)
            .on_conflict_do_nothing()  # first find of each ending wins
        )
    session.commit()
    return ChooseOut(
        outcome=result.outcome, message=result.message, ending=result.ending, **with_room(run).__dict__
    )


@router.post("/{run_id}/restart")
def restart(run_id: uuid.UUID, device: Device, session: DB) -> RunWithRoom:
    """Back to room 1 with fresh counters; weather, tremor and location stay."""
    run = load_run(session, run_id, device, lock=True)
    save_state(run, engine.new_run(CONTENT, run.weather_state, run.tremor))
    session.commit()
    return with_room(run)
