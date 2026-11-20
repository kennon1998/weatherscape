"""Port of tools/validate_maze.py: the maze must stay winnable and trap free in every weather."""

import json
from collections import deque

import pytest

from app.content import CONTENT, SEED, Content
from app.engine import resolve

WEATHERS = [w for w in CONTENT.weather_states if w != "tremor"]
CASES = [(w, t) for w in WEATHERS for t in (False, True)]


def explore(weather: str, tremor: bool):
    """BFS over move choices. Returns reachable rooms and {ending: choices needed to reach it}."""
    depth = {CONTENT.start_room: 0}
    endings: dict[str, int] = {}
    q = deque([CONTENT.start_room])
    while q:
        rid = q.popleft()
        for c in resolve(CONTENT.rooms[rid], weather, tremor).choices:
            if c.outcome == "win":
                endings.setdefault(c.ending, depth[rid] + 1)
            if c.outcome == "move" and c.to not in depth:
                depth[c.to] = depth[rid] + 1
                q.append(c.to)
    return set(depth), endings


def test_seed_counts():
    assert len(CONTENT.rooms) == 46
    assert len(CONTENT.endings) == 7
    assert sum(len(r.choices) for r in CONTENT.rooms.values()) == 134
    assert sum(len(r.weather_rules) for r in CONTENT.rooms.values()) == 55


@pytest.mark.parametrize(
    "mutate, error",
    [
        (lambda d: d["rooms"][0]["choices"][0].update(to=999), "missing room 999"),
        (lambda d: d["rooms"][0]["choices"].append(dict(d["rooms"][0]["choices"][0])), "duplicate"),
        (lambda d: d["rooms"][1]["weather_rules"][0]["override"].update(nope={}), "unknown choice nope"),
        (lambda d: d["rooms"][1]["weather_rules"][0]["when"].append("hail"), "unknown weather hail"),
        (lambda d: d["endings"].pop("troll"), "unknown ending troll"),
    ],
)
def test_broken_seed_is_rejected(mutate, error):
    data = json.loads(SEED.read_text(encoding="utf-8"))
    mutate(data)
    with pytest.raises(ValueError, match=error):
        Content.model_validate(data)


def test_every_room_reachable_in_some_weather():
    reached = set().union(*(explore(w, t)[0] for w, t in CASES))
    assert reached == set(CONTENT.rooms)


def test_every_ending_reachable_in_some_weather():
    found = set().union(*(explore(w, t)[1] for w, t in CASES))
    assert found == set(CONTENT.endings)


@pytest.mark.parametrize("weather, tremor", CASES)
def test_weather_has_reachable_ending(weather, tremor):
    assert explore(weather, tremor)[1]


@pytest.mark.parametrize("weather, tremor", CASES)
def test_fastest_win_takes_four_choices(weather, tremor):
    assert min(explore(weather, tremor)[1].values()) >= 4


@pytest.mark.parametrize("weather, tremor", CASES)
def test_every_resolved_choice_is_playable(weather, tremor):
    # Catches rules the static check in content.py can't: a to-only patch, or a patch on a choice
    # that is only added in another weather (resolve() would raise KeyError).
    for room in CONTENT.rooms.values():
        for c in resolve(room, weather, tremor).choices:
            assert c.outcome != "move" or c.to in CONTENT.rooms, f"room {room.id} {c.id}"
            assert c.outcome != "win" or c.ending in CONTENT.endings, f"room {room.id} {c.id}"


@pytest.mark.parametrize("weather, tremor", CASES)
def test_no_trap_rooms(weather, tremor):
    for rid in explore(weather, tremor)[0]:
        outcomes = {c.outcome for c in resolve(CONTENT.rooms[rid], weather, tremor).choices}
        assert outcomes & {"move", "win", "death", "restart"}, f"stuck in room {rid}"
