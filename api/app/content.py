"""Loads and validates rooms_seed.json once at import time."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, model_validator

SEED = Path(__file__).parent / "data" / "rooms_seed.json"

Outcome = Literal["move", "death", "win", "restart", "blocked", "nothing"]


class Choice(BaseModel):
    id: str
    text: str
    outcome: Outcome
    to: int | None = None
    message: str | None = None
    ending: str | None = None


class ChoicePatch(BaseModel):
    text: str | None = None
    outcome: Outcome | None = None
    to: int | None = None
    message: str | None = None
    ending: str | None = None


class WeatherRule(BaseModel):
    when: list[str]
    append: str | None = None
    override: dict[str, ChoicePatch] = {}
    add: list[Choice] = []
    disable: list[str] = []


class Room(BaseModel):
    id: int
    name: str
    region: str
    description: str
    choices: list[Choice]
    weather_rules: list[WeatherRule]


class Content(BaseModel):
    version: int
    start_room: int
    weather_states: list[str]
    outcomes: list[str]
    regions: dict[str, str]
    endings: dict[str, str]
    rooms: dict[int, Room]

    @model_validator(mode="before")
    @classmethod
    def _rooms_by_id(cls, data: dict) -> dict:
        if isinstance(data.get("rooms"), list):
            data = {**data, "rooms": {r["id"]: r for r in data["rooms"]}}
        return data

    @model_validator(mode="after")
    def _check_references(self) -> "Content":
        errors = []
        if self.start_room not in self.rooms:
            errors.append(f"start_room {self.start_room} does not exist")
        for room in self.rooms.values():
            where = f"room {room.id}"
            if room.region not in self.regions:
                errors.append(f"{where}: unknown region {room.region}")
            base_ids = [c.id for c in room.choices]
            if len(base_ids) != len(set(base_ids)):
                errors.append(f"{where}: duplicate choice ids")
            known = set(base_ids) | {c.id for w in room.weather_rules for c in w.add}
            for w in room.weather_rules:
                for state in w.when:
                    if state not in self.weather_states:
                        errors.append(f"{where}: unknown weather {state}")
                for cid in [*w.override, *w.disable]:
                    if cid not in known:
                        errors.append(f"{where}: rule targets unknown choice {cid}")
            choices = room.choices + [c for w in room.weather_rules for c in w.add]
            patches = [p for w in room.weather_rules for p in w.override.values()]
            for c in [*choices, *patches]:
                if c.outcome == "move" and c.to not in self.rooms:
                    errors.append(f"{where}: move to missing room {c.to}")
                if c.outcome == "win" and c.ending not in self.endings:
                    errors.append(f"{where}: win with unknown ending {c.ending}")
        if errors:
            raise ValueError("invalid rooms_seed.json:\n" + "\n".join(errors))
        return self


def load(path: Path = SEED) -> Content:
    return Content.model_validate_json(path.read_text(encoding="utf-8"))


CONTENT = load()
