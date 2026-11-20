"""Pure game logic: no I/O. Rule resolution follows brief section 6 exactly."""

import random
from dataclasses import dataclass, replace

from app.content import Choice, Content, Room


class ChoiceNotVisible(Exception):
    """The choice does not exist in this room under this weather (API: 422)."""


class RunFinished(Exception):
    """The run is already won (API: 409)."""


@dataclass(frozen=True)
class RunState:
    current_room: int
    weather_state: str
    tremor: bool = False
    moves: int = 0
    deaths: int = 0
    status: str = "active"
    visited_rooms: tuple[int, ...] = ()


@dataclass(frozen=True)
class ResolvedRoom:
    room: Room
    description: str
    choices: list[Choice]


@dataclass(frozen=True)
class ChoiceResult:
    outcome: str
    message: str | None
    ending: str | None
    run: RunState


def roll_tremor(seed: str, chance: float) -> bool:
    """Per-run seeded roll so the same run id always gives the same answer."""
    return random.Random(seed).random() < chance


def new_run(content: Content, weather_state: str, tremor: bool) -> RunState:
    return RunState(content.start_room, weather_state, tremor, visited_rooms=(content.start_room,))


def resolve(room: Room, weather_state: str, tremor: bool, location: str | None = None) -> ResolvedRoom:
    choices = {c.id: c for c in room.choices}
    appends, disabled = [], set()
    for rule in room.weather_rules:
        if weather_state not in rule.when and not (tremor and "tremor" in rule.when):
            continue
        if rule.append:
            appends.append(rule.append)
        for c in rule.add:
            choices[c.id] = c
        for cid, patch in rule.override.items():
            merged = choices[cid].model_copy(update=patch.model_dump(exclude_none=True))
            # A patched outcome must not carry the old outcome's destination or ending.
            choices[cid] = merged.model_copy(
                update={
                    "to": merged.to if merged.outcome == "move" else None,
                    "ending": merged.ending if merged.outcome == "win" else None,
                }
            )
        disabled |= set(rule.disable)
    description = " ".join([room.description, *appends]).replace("{location}", location or "your area")
    return ResolvedRoom(room, description, [c for cid, c in choices.items() if cid not in disabled])


def choose(content: Content, run: RunState, choice_id: str) -> ChoiceResult:
    if run.status != "active":
        raise RunFinished
    visible = resolve(content.rooms[run.current_room], run.weather_state, run.tremor).choices
    choice = next((c for c in visible if c.id == choice_id), None)
    if choice is None:
        raise ChoiceNotVisible(choice_id)

    moved = replace(run, moves=run.moves + 1)
    match choice.outcome:
        case "move":
            moved = _enter(moved, choice.to)
        case "death":
            moved = _enter(replace(moved, deaths=moved.deaths + 1), content.start_room)
        case "restart":
            moved = _enter(moved, content.start_room)
        case "win":
            moved = replace(moved, status="won")
    return ChoiceResult(choice.outcome, choice.message, choice.ending, moved)


def _enter(run: RunState, room_id: int) -> RunState:
    visited = run.visited_rooms if room_id in run.visited_rooms else (*run.visited_rooms, room_id)
    return replace(run, current_room=room_id, visited_rooms=visited)
