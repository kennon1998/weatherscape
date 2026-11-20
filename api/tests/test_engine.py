import pytest

from app.content import CONTENT
from app.engine import ChoiceNotVisible, RunFinished, RunState, choose, new_run, resolve, roll_tremor

START = CONTENT.start_room
RULES = [(room, i, rule) for room in CONTENT.rooms.values() for i, rule in enumerate(room.weather_rules)]


def active_weather(when: list[str]) -> tuple[str, bool]:
    """A weather (and tremor flag) under which a rule with this `when` is active."""
    real = [w for w in when if w != "tremor"]
    return (real[0], False) if real else ("clear", True)


def assert_choice_resolves(room_id, weather, tremor, choice_id, expected):
    run = RunState(room_id, weather, tremor)
    result = choose(CONTENT, run, choice_id)
    assert result.outcome == expected["outcome"]
    assert result.message == expected.get("message")
    assert result.ending == (expected.get("ending") if expected["outcome"] == "win" else None)
    room_after = {"move": expected.get("to"), "death": START, "restart": START}.get(
        expected["outcome"], room_id
    )
    assert result.run.current_room == room_after
    assert result.run.status == ("won" if expected["outcome"] == "win" else "active")
    assert result.run.deaths == (1 if expected["outcome"] == "death" else 0)
    assert result.run.moves == 1


@pytest.mark.parametrize("room, index, rule", RULES, ids=[f"room{r.id}-rule{i}" for r, i, _ in RULES])
def test_weather_rule(room, index, rule):
    weather, tremor = active_weather(rule.when)
    resolved = resolve(room, weather, tremor)
    visible = {c.id: c for c in resolved.choices}

    if rule.append:
        assert rule.append in resolved.description
        inactive = next(w for w in CONTENT.weather_states if w not in rule.when and w != "tremor")
        assert rule.append not in resolve(room, inactive, False).description

    for added in rule.add:
        assert visible[added.id].text == added.text
        assert_choice_resolves(room.id, weather, tremor, added.id, added.model_dump())

    for cid, patch in rule.override.items():
        base = next(c for c in [*room.choices, *rule.add] if c.id == cid).model_dump()
        expected = {**base, **patch.model_dump(exclude_none=True)}
        assert visible[cid].text == expected["text"]
        assert_choice_resolves(room.id, weather, tremor, cid, expected)

    for cid in rule.disable:
        assert cid not in visible
        with pytest.raises(ChoiceNotVisible):
            choose(CONTENT, RunState(room.id, weather, tremor), cid)


@pytest.mark.parametrize("room", CONTENT.rooms.values(), ids=lambda r: f"room{r.id}")
def test_base_choices_without_weather(room):
    # Pick a weather none of this room's rules mention, so only base choices apply.
    mentioned = {w for rule in room.weather_rules for w in rule.when}
    weather = next((w for w in CONTENT.weather_states if w not in mentioned and w != "tremor"), None)
    if weather is None:
        pytest.skip("every weather has a rule here")
    assert [c.id for c in resolve(room, weather, False).choices] == [c.id for c in room.choices]
    for c in room.choices:
        assert_choice_resolves(room.id, weather, False, c.id, c.model_dump())


def test_location_is_filled_in():
    room = CONTENT.rooms[START]
    assert "Lafayette" in resolve(room, "clear", False, "Lafayette").description
    assert "your area" in resolve(room, "clear", False).description
    assert "{location}" not in resolve(room, "clear", False).description


def test_new_run_starts_in_room_one():
    run = new_run(CONTENT, "rain", tremor=True)
    assert (run.current_room, run.weather_state, run.tremor, run.visited_rooms) == (
        START,
        "rain",
        True,
        (START,),
    )


def test_death_counts_and_returns_to_start():
    run = new_run(CONTENT, "rain", False)
    run = choose(CONTENT, run, "left").run  # to the lake
    result = choose(CONTENT, run, "boat")  # sinks in the rain
    assert result.outcome == "death"
    assert (result.run.current_room, result.run.deaths, result.run.moves) == (START, 1, 2)
    assert result.run.visited_rooms == (START, 2)


def test_finished_run_rejects_choices():
    with pytest.raises(RunFinished):
        choose(CONTENT, RunState(START, "clear", status="won"), "left")


def test_unknown_choice_is_not_visible():
    with pytest.raises(ChoiceNotVisible):
        choose(CONTENT, new_run(CONTENT, "clear", False), "teleport")


def test_tremor_roll_is_deterministic_per_seed():
    rolls = [roll_tremor(f"run-{i}", 0.03) for i in range(2000)]
    assert rolls == [roll_tremor(f"run-{i}", 0.03) for i in range(2000)]
    assert 20 < sum(rolls) < 100  # about 3%
    assert not roll_tremor("x", 0.0) and roll_tremor("x", 1.0)
