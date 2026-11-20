"""The 7 reference routes from brief section 6, played through the engine."""

import pytest

from app.content import CONTENT
from app.engine import choose, new_run

ROUTES = {
    "troll": ("clear", "straight right bridge wait"),
    "shrek": ("cloudy", "left boat prison rec screen1"),
    "gods": ("rain", "right door2 door pray"),
    "revenant": ("snow", "left boat prison rec screen1"),
    "weather_machine": ("thunderstorm", "left well well stairs vent lever sunny"),
    "true_exit": ("clear", "left boat boathouse downstream behind swim barrels light gate leave"),
    "throne": ("cloudy", "straight left tapestry left sit"),
}


@pytest.mark.parametrize("ending", ROUTES)
def test_reference_route(ending):
    weather, route = ROUTES[ending]
    run = new_run(CONTENT, weather, tremor=False)
    *steps, last = route.split()
    for choice_id in steps:
        result = choose(CONTENT, run, choice_id)
        assert result.outcome == "move", f"{choice_id}: {result.message}"
        run = result.run
    result = choose(CONTENT, run, last)
    assert (result.outcome, result.ending, result.run.status) == ("win", ending, "won")
    assert result.run.moves == len(steps) + 1 and result.run.deaths == 0
