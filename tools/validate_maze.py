"""Checks api/app/data/rooms_seed.json for broken or unwinnable paths.

Run: python tools/validate_maze.py
Exits non zero if any check fails. The same rules should become pytest tests later.
"""
import json
import sys
from collections import deque
from pathlib import Path

SEED = Path(__file__).resolve().parents[1] / "api" / "app" / "data" / "rooms_seed.json"
WEATHERS = ["clear", "cloudy", "rain", "snow", "thunderstorm", "wind", "fog", "extreme_heat"]


def resolve(room, weather, tremor):
    """Return the visible choices for a room, applying weather rules in file order."""
    active = {weather} | ({"tremor"} if tremor else set())
    choices = {c["id"]: dict(c) for c in room["choices"]}
    disabled = set()
    for r in room["weather_rules"]:
        if not active & set(r["when"]):
            continue
        for c in r.get("add", []):
            choices[c["id"]] = dict(c)
        for cid, patch in r.get("override", {}).items():
            choices[cid].update(patch)
            if patch.get("outcome") not in (None, "move"):
                choices[cid].pop("to", None) if "to" not in patch else None
        disabled |= set(r.get("disable", []))
    return [c for cid, c in choices.items() if cid not in disabled]


def explore(rooms, start, weather, tremor):
    seen, prev, endings, first_win = {start}, {start: None}, {}, None
    q = deque([start])
    while q:
        rid = q.popleft()
        for c in resolve(rooms[rid], weather, tremor):
            if c["outcome"] == "win":
                endings.setdefault(c["ending"], (rid, c["id"]))
                if first_win is None:
                    first_win = (rid, c["id"])
            if c["outcome"] == "move" and c["to"] not in seen:
                seen.add(c["to"])
                prev[c["to"]] = (rid, c["id"])
                q.append(c["to"])
    return seen, prev, endings, first_win


def path_to(prev, rid):
    out = []
    while prev[rid] is not None:
        out.append(prev[rid])
        rid = prev[rid][0]
    return list(reversed(out))


def main():
    data = json.loads(SEED.read_text(encoding="utf-8"))
    rooms = {r["id"]: r for r in data["rooms"]}
    errors = []

    for r in rooms.values():
        ids = [c["id"] for c in r["choices"]]
        if len(ids) != len(set(ids)):
            errors.append(f"room {r['id']} has duplicate choice ids")
        all_choices = r["choices"] + [c for w in r["weather_rules"] for c in w.get("add", [])]
        for c in all_choices:
            if c["outcome"] == "move" and c.get("to") not in rooms:
                errors.append(f"room {r['id']} choice {c['id']} points to missing room {c.get('to')}")
            if c["outcome"] == "win" and c.get("ending") not in data["endings"]:
                errors.append(f"room {r['id']} choice {c['id']} has unknown ending")
        for w in r["weather_rules"]:
            for cid, patch in w.get("override", {}).items():
                if cid not in {c["id"] for c in all_choices}:
                    errors.append(f"room {r['id']} overrides unknown choice {cid}")
                if patch.get("outcome") == "move" and patch.get("to") not in rooms:
                    errors.append(f"room {r['id']} override {cid} moves nowhere")
                if patch.get("outcome") == "win" and patch.get("ending") not in data["endings"]:
                    errors.append(f"room {r['id']} override {cid} wins with unknown ending")

    ever_reached, ever_ended = set(), set()
    print(f"{'weather':<22}{'rooms':>6}  endings reachable / shortest win")
    for weather in WEATHERS:
        for tremor in (False, True):
            label = weather + (" + tremor" if tremor else "")
            seen, prev, endings, first_win = explore(rooms, data["start_room"], weather, tremor)
            ever_reached |= seen
            ever_ended |= set(endings)
            if not endings:
                errors.append(f"{label}: no ending is reachable")
            for rid in seen:
                outs = {c["outcome"] for c in resolve(rooms[rid], weather, tremor)}
                if not outs & {"move", "win", "death", "restart"}:
                    errors.append(f"{label}: player gets stuck in room {rid} {rooms[rid]['name']}")
            if first_win:
                steps = path_to(prev, first_win[0]) + [first_win]
                route = " > ".join(rooms[r]["name"] for r, _ in steps)
                print(f"{label:<22}{len(seen):>6}  {', '.join(sorted(endings))}")
                print(f"{'':<28}shortest: {route} ({len(steps)} choices)")

    for rid, r in rooms.items():
        if rid not in ever_reached:
            errors.append(f"room {rid} {r['name']} is never reachable in any weather")
    for e in data["endings"]:
        if e not in ever_ended:
            errors.append(f"ending {e} can never be reached")

    print(f"\n{len(rooms)} rooms, {len(data['endings'])} endings, "
          f"{sum(len(r['choices']) for r in rooms.values())} base choices, "
          f"{sum(len(r['weather_rules']) for r in rooms.values())} weather rules")
    if errors:
        print("\nFAILED:")
        for e in errors:
            print("  " + e)
        sys.exit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
