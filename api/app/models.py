"""Database tables (SQLModel) and API request/response schemas (Pydantic)."""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, StringConstraints, model_validator
from sqlalchemy import Column, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from app.content import Outcome
from app.weather import Source, State


def _now() -> datetime:
    return datetime.now(UTC)


def _timestamp():
    return Field(default_factory=_now, sa_type=DateTime(timezone=True))


def _run_fk() -> Column:
    return Column(ForeignKey("runs.id", ondelete="CASCADE"), nullable=False, index=True)


# ---------- tables ----------


class Run(SQLModel, table=True):
    __tablename__ = "runs"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    device_id: uuid.UUID = Field(index=True)
    created_at: datetime = _timestamp()
    location_name: str | None = Field(default=None, max_length=100)
    lat: float | None = None
    lon: float | None = None
    weather_state: str
    weather_source: str
    tremor: bool
    current_room: int
    moves: int = 0
    deaths: int = 0
    status: str = "active"
    visited_rooms: list[int] = Field(sa_column=Column(JSONB, nullable=False))


class RunEvent(SQLModel, table=True):
    __tablename__ = "run_events"
    id: int | None = Field(default=None, primary_key=True)
    run_id: uuid.UUID = Field(sa_column=_run_fk())
    at: datetime = _timestamp()
    room_id: int
    choice_id: str
    outcome: str
    weather_state: str


class EndingFound(SQLModel, table=True):
    __tablename__ = "endings_found"
    # The composite primary key is the brief's unique (device_id, ending_key).
    device_id: uuid.UUID = Field(primary_key=True)
    ending_key: str = Field(primary_key=True)
    run_id: uuid.UUID = Field(sa_column=_run_fk())
    found_at: datetime = _timestamp()


class Device(SQLModel, table=True):
    """Stretch: weather alert subscriptions. Location is rounded to 2 decimals before it gets here."""

    __tablename__ = "devices"
    device_id: uuid.UUID = Field(primary_key=True)
    expo_push_token: str | None = Field(default=None, max_length=200)
    lat: float | None = None
    lon: float | None = None
    timezone: str | None = Field(default=None, max_length=64)
    notify: bool = False
    last_state: str | None = None
    last_notified_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))


class Narration(SQLModel, table=True):
    """Stretch: one AI rewrite per (room, weather), generated once and reused."""

    __tablename__ = "narrations"
    __table_args__ = (UniqueConstraint("room_id", "weather_state"),)
    id: int | None = Field(default=None, primary_key=True)
    room_id: int
    weather_state: str
    text: str
    created_at: datetime = _timestamp()


# ---------- API schemas ----------


class WeatherOut(BaseModel):
    state: State
    wmo_code: int | None
    temperature_c: float | None
    wind_kmh: float | None
    is_day: bool | None
    source: Source


class Place(BaseModel):
    name: str
    region: str | None
    country: str | None
    lat: float
    lon: float


class Features(BaseModel):
    stats: bool
    narrator: bool
    notifications: bool


class Meta(BaseModel):
    regions: dict[str, str]
    endings: dict[str, str]
    weather_states: list[State]
    features: Features


class ChoiceOut(BaseModel):
    id: str
    text: str


class RoomOut(BaseModel):
    id: int
    name: str
    region: str
    region_name: str
    description: str
    choices: list[ChoiceOut]
    weather_state: State


class RunOut(BaseModel):
    id: uuid.UUID
    status: Literal["active", "won"]
    current_room: int
    moves: int
    deaths: int
    weather_state: State
    weather_source: Source
    tremor: bool
    location_name: str | None
    visited_rooms: list[int]
    created_at: datetime


class RunCreate(BaseModel):
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    location_name: str | None = Field(default=None, max_length=100)
    weather: State | None = None  # practice mode
    tremor: bool | None = None  # practice mode only; otherwise rolled

    @model_validator(mode="after")
    def _live_or_practice(self) -> "RunCreate":
        if self.weather is None and (self.lat is None or self.lon is None):
            raise ValueError("send lat and lon, or weather for practice mode")
        if self.weather is None and self.tremor is not None:
            raise ValueError("tremor can only be chosen in practice mode")
        return self


class RunWithRoom(BaseModel):
    run: RunOut
    room: RoomOut


class ChooseIn(BaseModel):
    choice_id: str = Field(max_length=50)


class ChooseOut(RunWithRoom):
    outcome: Outcome
    message: str | None
    ending: str | None = None


class EndingOut(BaseModel):
    key: str
    name: str
    found_at: datetime | None


class RoomDeaths(BaseModel):
    room_id: int
    room_name: str
    weather_state: State
    deaths: int


class EndingCount(BaseModel):
    key: str
    name: str
    count: int


class Stats(BaseModel):
    deaths: list[RoomDeaths]
    most_found_ending: EndingCount | None
    average_moves_to_win: float | None


PushToken = Annotated[str, StringConstraints(pattern=r"^Expo(nent)?PushToken\[.+\]$", max_length=200)]


class DeviceIn(BaseModel):
    """Turn weather alerts on (token, rounded location and timezone required) or off."""

    notify: bool
    expo_push_token: PushToken | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    timezone: str | None = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def _complete_when_on(self) -> "DeviceIn":
        if self.notify and None in (self.expo_push_token, self.lat, self.lon, self.timezone):
            raise ValueError("expo_push_token, lat, lon and timezone are required to turn alerts on")
        if self.timezone is not None:
            try:
                ZoneInfo(self.timezone)
            except (ZoneInfoNotFoundError, ValueError):
                raise ValueError(f"unknown timezone {self.timezone}") from None
        return self
