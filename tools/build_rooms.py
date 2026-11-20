"""Builds api/app/data/rooms_seed.json for the expanded WeatherScape maze.

Run: python tools/build_rooms.py
Rooms 1 to 16 keep their 2020 names and text. Rooms 17 to 46 are the 2026 expansion.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "api" / "app" / "data" / "rooms_seed.json"


def c(id_, text, to=None, outcome="move", message=None, ending=None):
    d = {"id": id_, "text": text, "outcome": outcome}
    if to is not None:
        d["to"] = to
    if message:
        d["message"] = message
    if ending:
        d["ending"] = ending
    return d


def death(id_, text, message):
    return c(id_, text, outcome="death", message=message)


def nothing(id_, text, message):
    return c(id_, text, outcome="nothing", message=message)


def room(id_, name, region, description, choices, rules=()):
    return {"id": id_, "name": name, "region": region, "description": description,
            "choices": list(choices), "weather_rules": list(rules)}


def rule(when, append=None, override=None, add=None, disable=None):
    r = {"when": when if isinstance(when, list) else [when]}
    if append:
        r["append"] = append
    if override:
        r["override"] = override
    if add:
        r["add"] = add
    if disable:
        r["disable"] = disable
    return r


REGIONS = {
    "hub": "The Entrance",
    "waterlands": "The Drowned Wing",
    "keep": "The Keep",
    "gallery": "The Gallery",
    "wilds": "The Wilds",
    "underworks": "The Underworks",
    "finale": "The Way Out",
}

ENDINGS = {
    "shrek": "Enlightened (Shrek)",
    "revenant": "Moral Victory (The Revenant)",
    "troll": "The Troll's Wish",
    "gods": "Favor of the Gods",
    "throne": "New Master of the Dungeon",
    "weather_machine": "Weather Controller",
    "true_exit": "The Way Out",
}

rooms = [
    # ---------------- HUB ----------------
    room(1, "Starting Room", "hub",
         "You are in an empty room. You see a note on the floor and decide to read it. \"Welcome to WeatherScape! I am the master of this dungeon and you are trespassing. Well, since you're here, might as well have some fun with it. Try to find your way out if you dare. Oh, and do watch out for the terrible weather conditions. They may be similar to the ones you're experiencing right now in {location}... Good luck. You'll need it.\"",
         [c("left", "There is a sign that says \"Exit\" on a door to your left (faint scent of fish)", 2),
          c("straight", "There is a sign that says \"Exit\" on a door straight ahead (faint scent of trouble)", 3),
          c("right", "There is a sign that says \"Exit\" on a door to your right (faint scent of pneumonia)", 4)]),

    # ---------------- WATERLANDS ----------------
    room(2, "Lake", "waterlands",
         "You come across a lake. The water is too dangerous to swim across.",
         [c("boat", "To your left you see a patchy boat that might be able to make it across", 16),
          c("well", "To your right you see a well along the shore of the lake", 11)],
         [rule(["rain", "thunderstorm"], "The rain has flooded the shore and the water is churning.",
               override={"boat": {"outcome": "death", "message": "The patchy boat fills with rainwater halfway across and sinks. So do you."}}),
          rule("snow", "The freezing temperatures have frozen the lake solid.",
               add=[c("ice", "Walk across the frozen lake", 20)]),
          rule("fog", "Through the fog you can make out the slow sweep of a lighthouse beam.",
               add=[c("beam", "Walk toward the lighthouse beam", 21)])]),

    room(11, "Well", "waterlands",
         "You come across a well. Inside you see a tunnel just above the water level, but a sign above the well says NO TRESPASSING. The rope on the bucket might hold your weight. To the right you can see a dark forest.",
         [c("well", "Enter the well", 10), c("forest", "Head to the nearby forest", 6)],
         [rule("extreme_heat", "The drought has dried the rope out.",
               override={"well": {"outcome": "death", "message": "The dry rope snaps and you fall all the way down, past the tunnel."}}),
          rule("rain", "The constant rain has flooded the well over the tunnel.", disable=["well"])]),

    room(16, "Dock", "waterlands",
         "You made it across the lake in the patchy boat. A rickety boathouse leans over the water.",
         [c("fountain", "To your right you see a fountain full of sauce. DO YOU HAVE THE SAUCE?", 9),
          c("prison", "To your left you see a prison. DO YOU HAVE SLIP RESISTANT SOAP?", 10),
          c("boathouse", "Check out the boathouse", 17)]),

    room(17, "Boathouse", "waterlands",
         "Old rowboats hang from the rafters. A tide chart on the wall has been annotated in red: \"DON'T.\"",
         [c("downstream", "Take a rowboat downstream (there's no paddling back)", 18),
          c("lighthouse", "Climb the path to the lighthouse", 21),
          c("back", "Head back to the dock", 16)],
         [rule(["rain", "thunderstorm"], "The river outside is roaring.",
               override={"downstream": {"outcome": "death", "message": "The current takes the rowboat, then the oars, then you."}})]),

    room(18, "Waterfall Ledge", "waterlands",
         "The river drops off a cliff into mist. A narrow ledge runs behind the falling water, and slick rocks lead down to the riverbed.",
         [c("behind", "Squeeze behind the waterfall", 19),
          c("down", "Climb down the slick rocks", 37)],
         [rule("wind", "Gusts whip spray across the rocks.",
               override={"down": {"outcome": "death", "message": "A gust peels you off the rocks. The riverbed is a long way down."}}),
          rule("snow", "The waterfall has frozen into a wall of blue ice.",
               add=[c("ice", "Climb the frozen waterfall", 20)]),
          rule("extreme_heat", "The heat has shrunk the waterfall to a trickle. The ledge is bone dry.")]),

    room(19, "Sunken Chapel", "waterlands",
         "A chapel sits half underwater. Pews poke out of the flooded nave, a pipe organ looms in the loft, and a bell rope dangles from the ceiling.",
         [nothing("organ", "Play the organ", "The only song it knows is All Star. You play it anyway. Nothing happens, but you feel better."),
          c("rope", "Climb the bell rope", 26),
          c("swim", "Swim through the flooded nave", 22)],
         [rule("rain", "Rainwater pours through the broken windows and the nave is rising.",
               override={"swim": {"outcome": "death", "message": "The nave fills faster than you can swim."}}),
          rule("snow", "The flooded nave has frozen over.",
               override={"swim": {"text": "Skate across the frozen nave", "outcome": "move", "to": 22}})]),

    room(20, "Ice Cave", "waterlands",
         "Everything is blue. Frozen fish stare at you from the walls. A tunnel winds deeper into the ice.",
         [c("tunnel", "Follow the frozen tunnel", 13),
          death("lick", "Lick the ice wall", "Your tongue sticks. You stay. Forever."),
          c("back", "Head back out onto the lake", 2)]),

    room(21, "Lighthouse", "waterlands",
         "A spiral staircase winds up to the lamp room. A brass banister corkscrews all the way down to a cellar door.",
         [nothing("lamp", "Climb to the lamp room", "You can see the whole coast. It is very nice. It is also not an exit."),
          c("banister", "Slide down the spiral banister (no climbing back up)", 22),
          c("coast", "Take the coastal path to the boathouse", 17)],
         [rule("clear", "On a day this clear you can see for miles.",
               add=[c("spotted", "From the lamp room you spotted a gate in the cliffs. Head for it", 45)]),
          rule("wind", "The wind howls around the tower.",
               override={"lamp": {"outcome": "death", "message": "The wind takes you right off the lamp room gallery."}}),
          rule("fog", "The lamp cuts a bright path through the fog.")]),

    room(22, "Flooded Cellar", "waterlands",
         "Knee deep water. Barrels float past like they have somewhere to be. One barrel is stenciled DO NOT OPEN. A coal chute leads up.",
         [c("barrels", "Follow the floating barrels", 39),
          c("chute", "Climb the coal chute", 29),
          death("barrel", "Open the barrel marked DO NOT OPEN", "It was bees. Why would anyone store bees in a barrel.")],
         [rule("rain", "The water is up to your chest and still rising.",
               override={"barrels": {"outcome": "death", "message": "The barrels make it out. You do not."}})]),

    # ---------------- KEEP ----------------
    room(3, "Armory", "keep",
         "You enter a room that's filled with weapons. You see crossbows, swords, spears, and other sorts of weaponry. There are three doors out.",
         [c("left", "The door to your left is guarded by a suit of armour", 7),
          c("straight", "The door straight ahead is guarded by a flying cheeto bat", 23),
          c("right", "The door to your right has a giant walrus sleeping in front of it", 9)],
         [rule("thunderstorm", override={"left": {"outcome": "death", "message": "A lightning strike hits a lance on the wall. It falls and electrocutes you."}}),
          rule("wind", override={"right": {"outcome": "death", "message": "A gust of wind knocks a sword down from above the door. It does not miss."}})]),

    room(7, "Sacrificial Chamber", "keep",
         "You enter a dimly lit chamber. A few figures in robes stand further in, mumbling around an altar. They are cultists. A tapestry hangs on the wall beside you and a door leads off to the right.",
         [c("sneak", "Sneak out the door on the right", 6),
          death("altar", "Get a closer look at the altar", "One cultist in an ornate mask turns and says, in a familiar voice, \"Oh no. You weren't supposed to see this. Oh well, this is more useful anyway. Get them!\" You are sacrificed to the Master of Dungeons."),
          c("tapestry", "Slip behind the tapestry", 24)]),

    room(8, "Bridge Over Pit", "keep",
         "You come to a rickety old rope bridge across a large pit with stalagmites at the bottom. The glow of a forge flickers on the far side.",
         [c("cross", "Try to cross the bridge", 28),
          nothing("wait", "Wait a moment before deciding", "Nothing happens. The bridge creaks."),
          c("back", "Head back to the fountain", 9)],
         [rule("wind", override={"cross": {"outcome": "death", "message": "The wind sways the bridge off course and the ropes snap. The stalagmites are sharp."}}),
          rule("thunderstorm", override={"cross": {"outcome": "blocked", "message": "Lightning hits the bridge and it collapses into the pit. You'll have to turn back."}}),
          rule("clear", override={"wait": {"outcome": "win", "ending": "troll", "message": "A troll pops up from under the bridge and grants you a wish. You wish to win."}})]),

    room(23, "Barracks", "keep",
         "Rows of bunks. On every bunk, a skeleton in armor, snoring. You decide not to ask how.",
         [nothing("lockers", "Search the footlockers", "You find socks. So many socks."),
          c("stairs", "Take the spiral stairs up", 26),
          c("mess", "Go through the mess hall door", 29)],
         [rule("tremor", "The ground shakes. The snoring stops.",
               override={"lockers": {"outcome": "death", "message": "The skeletons wake up. They are not morning people."}})]),

    room(24, "Secret Passage", "keep",
         "A dusty passage behind the tapestry. It forks, and a torch holder on the wall looks suspiciously loose.",
         [c("left", "Take the left fork", 27),
          c("right", "Take the right fork", 4),
          c("torch", "Lean on the torch holder (the floor tilts and you slide)", 39)]),

    room(25, "Ramparts", "keep",
         "You're on top of the castle wall. A moat glints below, ivy covers the outer wall, and the bell tower stands at the far end.",
         [c("walk", "Walk the rampart to the bell tower", 26),
          c("moat", "Jump into the moat", 2),
          c("ivy", "Climb down the ivy", 34)],
         [rule("wind", override={"walk": {"outcome": "death", "message": "The wind shoves you off the rampart."}}),
          rule("thunderstorm", override={"walk": {"outcome": "death", "message": "You are the tallest thing on the wall. Lightning noticed."}}),
          rule("fog", "The fog hides everything below the wall.",
               override={"moat": {"outcome": "death", "message": "That wasn't the moat. That was the rocks next to the moat."}})]),

    room(26, "Bell Tower", "keep",
         "A huge bronze bell hangs over a hole in the floor. A rope drops through the hole into darkness, and a door opens onto the ramparts.",
         [nothing("ring", "Ring the bell", "Every bat in the dungeon now knows exactly where you are."),
          c("rope", "Climb down the bell rope", 19),
          c("ramparts", "Step out onto the ramparts", 25)],
         [rule("thunderstorm", "Thunder rattles the bell on its own.",
               override={"ring": {"outcome": "death", "message": "Lightning hits the bell the moment you touch it."}})]),

    room(27, "Throne Room", "keep",
         "The Master's throne room. The throne is empty, a crown sits on a cushion, and a small servants' door hides in the corner.",
         [nothing("sit", "Sit on the throne", "The throne shoves you off. It doesn't do cheerful weather."),
          death("crown", "Take the crown", "The crown was the trap. Of course the crown was the trap."),
          c("servants", "Leave through the servants' door", 29)],
         [rule("cloudy", "Gray light makes the throne look extra moody.",
               override={"sit": {"outcome": "win", "ending": "throne", "message": "The throne accepts a gloomy ruler. You are the new Master of the Dungeon. The old one is furious."}})]),

    room(28, "Forge", "keep",
         "Anvils, hammers, and a roaring furnace. The heat comes from a doorway marked FURNACE ROOM.",
         [nothing("bellows", "Pump the bellows", "The fire roars. You feel very strong for no reason."),
          c("furnace", "Walk through the furnace room", 41),
          c("back", "Go back across the bridge", 8)],
         [rule("extreme_heat", "It is unbearably hot in here today.",
               override={"furnace": {"outcome": "death", "message": "The furnace room on a day like this is not survivable."}}),
          rule("snow", "After the snow outside, the forge feels like a hug.")]),

    # ---------------- GALLERY ----------------
    room(4, "Hallway", "gallery",
         "You enter a hallway. There are no lights anywhere and the walls are covered in paintings of the same figure: an old man with a long white beard and no hair. In one he is on a horse, in another he sits on a throne, in another he is building some sort of house. The floor is worn, as if a lot of people pass through here.",
         [c("door1", "The first door has the sound of Smash Mouth coming from inside", 33),
          c("door2", "The second door is extremely quiet", 30),
          c("door3", "The third door is the darkest of them all", 15)]),

    room(12, "Empty Room", "gallery",
         "You come upon a room. That's it. There's literally nothing in it. You ponder for a minute and hear a familiar voice from the heavens: \"Turn around.\"",
         [c("back", "Listen to the gods and head back the way you came", 4),
          nothing("pray", "Ask the gods for a way out", "The gods ignore you."),
          c("knock", "Knock on the walls until one sounds hollow", 30)],
         [rule("rain", override={"pray": {"outcome": "win", "ending": "gods", "message": "The gods are in a good mood today. They grant you a way out. You win."}})]),

    room(14, "Movie Theatre", "gallery",
         "You enter a theatre with three screens.",
         [c("screen1", "Screen 1: Shrek", outcome="win", message="You become enlightened. You win.", ending="shrek"),
          c("screen2", "Screen 2: The Notebook", outcome="restart", message="You cry for two hours and wake up back at the start."),
          c("screen3", "Screen 3: Bee Movie", outcome="restart", message="Ya like jazz? You wake up back at the start.")],
         [rule("rain", override={"screen1": {"text": "Screen 1: Bridge to Terabithia", "outcome": "restart", "message": "Your arms get chained to the chair and you're forced to watch the whole thing. You do not win."}}),
          rule("snow", override={"screen1": {"text": "Screen 1: The Revenant", "outcome": "win", "ending": "revenant", "message": "Leo should've gotten an Oscar sooner. You gain the moral victory."}})]),

    room(15, "Dark Room", "gallery",
         "You enter a room with no lights on. You hear a chain click and see chains, whips, and other very exciting things. A man stands behind you. \"You definitely were not supposed to see that.\" It's the Master of the Dungeon. \"Well... this will be fun.\"",
         [death("a", "Let it happen", "You close your eyes."),
          death("b", "Let it happen", "You close your eyes."),
          death("c", "Let it happen, with a smile", "You close your eyes, smiling.")]),

    room(29, "Kitchen", "gallery",
         "A huge kitchen. Something bubbles in a cauldron labeled STEW (PROBABLY). A dumbwaiter sits in the wall and swinging doors lead somewhere with music.",
         [death("stew", "Eat the mystery stew", "It was not stew."),
          c("dumbwaiter", "Ride the dumbwaiter down", 22),
          c("doors", "Go through the swinging doors", 33)]),

    room(30, "Library", "gallery",
         "Shelves to the ceiling and total silence. A rolling ladder leads up to a mezzanine, one red book sticks out a little too far, and a plain door sits in the back wall.",
         [nothing("read", "Read \"Weather for Dummies\"", "Chapter 1: Lightning is bad. Chapter 2: See chapter 1."),
          c("ladder", "Climb the rolling ladder", 31),
          c("book", "Pull the suspicious red book", 24),
          c("door", "Try the plain door in the back", 12)],
         [rule("tremor", "The shelves sway.",
               override={"ladder": {"outcome": "death", "message": "The ladder rolls. The shelf follows."}})]),

    room(31, "Observatory", "gallery",
         "A domed room with a giant brass telescope. A hatch in the dome opens onto the castle wall and a brass elevator waits in the corner.",
         [nothing("telescope", "Look through the telescope", "You see the inside of a cloud. Riveting."),
          c("hatch", "Open the dome hatch", 25),
          c("elevator", "Take the brass elevator down", 42)],
         [rule("clear", "The sky is perfectly clear.",
               override={"telescope": {"outcome": "move", "to": 45, "message": "Through the telescope you spot a gate in the cliffs and the star chart shows the way. You follow it."}}),
          rule("cloudy", "Clouds cover every star."),
          rule("thunderstorm", "The storm knocked the power out.", disable=["elevator"])]),

    room(32, "Mirror Hall", "gallery",
         "Mirrors on every wall. Thousands of you. One of your reflections is waving, and you are not.",
         [c("follow", "Follow the reflection that waves at you", 43),
          death("smash", "Smash a mirror", "Seven years bad luck, all at once."),
          c("back", "Head back to the ballroom", 33)]),

    room(33, "Ballroom", "gallery",
         "Ghosts waltz across a cracked marble floor to All Star by Smash Mouth, played by no one. A balcony overlooks a hedge maze.",
         [nothing("dance", "Join the dance", "You are very bad at dancing. The ghosts are polite about it."),
          c("mirrors", "Cross to the mirror hall", 32),
          c("balcony", "Drop down from the balcony (no climbing back up)", 38)]),

    # ---------------- WILDS ----------------
    room(5, "Cavern", "wilds",
         "You see a small rock outcropping with the entrance to a small cavern.",
         [death("creeper", "To your left you see a creeper", "It hisses. It explodes. You should have known."),
          c("crevice", "Straight ahead a gleam of light comes from a small crevice with crumbly rocks", 13),
          c("mine", "To your right you see an abandoned strip mine (strip mining is considered cheating in Minecraft)", 40)],
         [rule("rain", "The rain has flooded the cavern up to its mouth.", disable=["crevice"]),
          rule("thunderstorm", "Lightning cracks outside. You are glad to be under rock for a moment."),
          rule("tremor", "The ground starts to tremble.",
               override={"mine": {"outcome": "death", "message": "The strip mine collapses around you."}})]),

    room(6, "Forest", "wilds",
         "You find yourself in a large forest of aspen trees. It is far too dense to see any exit. Which way do you wander?",
         [c("rocks", "Toward a rocky outcropping", 5),
          c("scarecrows", "Toward a field of scarecrows", 34),
          c("lake", "Toward the sound of water", 2)],
         [rule("fog", "The fog is getting too heavy to see anything.",
               override={"rocks": {"outcome": "death", "message": "You wander in circles in the fog until you collapse."},
                         "lake": {"outcome": "death", "message": "You walk straight into the lake in the fog."}})]),

    room(9, "Fountain", "wilds",
         "You come upon a small area with a fountain to your right. It's extremely fanciful, with two baby angels spitting water from the top into a lower basin, which drains into the bottom basin.",
         [c("forest", "A dark, gloomy forest that looks very spooky, to your right", 6),
          c("bridge", "A bridge that looks like it could collapse at any moment over a big abyss, to your left", 8),
          c("garden", "A garden path lined with tall hedges", 38)],
         [rule("snow", "The constant snow has frozen the fountain over."),
          rule("extreme_heat", "The drought has dried the fountain out, revealing a stairwell in the bottom basin.",
               add=[c("stairs", "Climb down the stairwell in the dry basin", 13)])]),

    room(34, "Scarecrow Field", "wilds",
         "A cornfield full of scarecrows. Every time you look away, their heads have turned a little more toward you.",
         [nothing("ask", "Ask a scarecrow for directions", "It points in every direction at once."),
          c("corn", "Run through the corn", 36),
          c("windmill", "Climb the windmill", 35)],
         [rule("cloudy", "A murder of crows circles under the gray sky.",
               override={"ask": {"outcome": "move", "to": 37, "message": "A crow lands on the scarecrow's arm, caws, and leads you to a dry riverbed."}}),
          rule("fog", "You can barely see the corn in front of you.",
               override={"corn": {"outcome": "death", "message": "The corn goes on forever in the fog. So, eventually, do you."}})]),

    room(35, "Windmill", "wilds",
         "A creaky windmill. One sail hangs right next to the platform and a grain chute leads down the back.",
         [nothing("sail", "Grab hold of a windmill sail", "There's no wind. It doesn't move. You feel silly."),
          c("down", "Climb back down to the field", 34),
          c("chute", "Ride the grain chute (no climbing back up)", 37)],
         [rule("wind", "The sails are spinning hard.",
               override={"sail": {"outcome": "move", "to": 25, "message": "The sail whips you up and flings you over the castle wall. You land on the ramparts. Somehow fine."}})]),

    room(36, "Greenhouse", "wilds",
         "A steamy greenhouse. Vines everywhere, a flytrap the size of a car, and an irrigation pipe running into the ground.",
         [death("flytrap", "Pet the giant flytrap", "Good boy. Good, hungry boy."),
          c("pipe", "Follow the irrigation pipe underground", 39),
          nothing("flower", "Pick a glowing flower", "It glows. That's it. That's the flower.")],
         [rule("clear", "Sunlight pours through the glass and the roof hatch is propped open.",
               add=[c("roof", "Climb out the roof hatch", 31)]),
          rule("snow", "Snow piles on the glass, but inside it is warm.")]),

    room(37, "Dry Riverbed", "wilds",
         "Cracked mud and old bones. Someone painted a big X on a flat rock. A drainage tunnel gapes in the bank.",
         [c("upstream", "Follow the riverbed upstream", 18),
          nothing("dig", "Dig where the X is", "You find a coupon for Bee Movie. Expired."),
          c("tunnel", "Enter the drainage tunnel", 39)],
         [rule("rain", "You hear a roar upstream.",
               override={"upstream": {"outcome": "death", "message": "Flash flood. The riverbed is a river again."}})]),

    room(38, "Hedge Maze", "wilds",
         "A maze inside the maze. The Master thinks this is hilarious.",
         [c("left", "Go left", 9),
          c("right", "Go right", 43),
          nothing("straight", "Go straight", "Dead end. Hedges. More hedges.")],
         [rule("fog", "You can't see the end of your own arm.",
               override={"right": {"outcome": "nothing", "message": "You walk in a circle and end up where you started."}})]),

    # ---------------- UNDERWORKS ----------------
    room(10, "Prison", "underworks",
         "You come to a small building with prison cells full of people. They are talking indistinctly, but you swear you hear someone say they hate the soap shortage.",
         [c("rec", "To your left you see the rec room. They are showing movies", 14),
          c("cell", "To your right you see a silky jail cell room", 7),
          c("stairs", "Take the maintenance stairs down", 41)],
         [rule("thunderstorm", "A crack of thunder covers the sound of a prisoner hammering through the wall. It works. You wonder why he never just walked out.",
               add=[c("escape", "Follow the escaped prisoner", 16)])]),

    room(13, "Stairwell", "underworks",
         "You come upon a stairwell. You cannot see the top. As you climb you see pictures of all the rooms you've been to, with you pondering your choices in them. This Master of the Dungeon is weird. Halfway up are two portals.",
         [c("portal1", "Choose portal 1", 12),
          c("portal2", "Choose portal 2", 11),
          c("climb", "Ignore the portals and keep climbing", 31)]),

    room(39, "Sewer", "underworks",
         "A brick sewer tunnel. Rats scurry one way, a ladder climbs to a manhole, and far ahead there's a faint light.",
         [c("rats", "Follow the rats", 40),
          c("ladder", "Climb the ladder to the manhole", 6),
          c("light", "Wade toward the light", 45)],
         [rule("rain", "Storm water is surging through the tunnel.",
               override={"light": {"outcome": "death", "message": "The surge carries you past the light and keeps going."}})]),

    room(40, "Mine Cart Tracks", "underworks",
         "Rusty tracks disappear into the dark. A mine cart sits ready and a lever sticks out of the wall.",
         [c("ride", "Ride the mine cart (one way trip)", 41),
          c("walk", "Walk the tracks back toward daylight", 5),
          nothing("lever", "Pull the rusty lever", "Somewhere far away, something goes clunk.")],
         [rule("tremor", "The tracks are buckling.",
               override={"ride": {"outcome": "death", "message": "The cart leaves the tracks. The tracks leave the ground."}})]),

    room(41, "Boiler Room", "underworks",
         "Pipes hiss and groan. A big red valve, a vent big enough to crawl through, and maintenance stairs going up.",
         [nothing("valve", "Turn the big red valve", "Every pipe screams at once. Then they stop. You decide not to touch it again."),
          c("vent", "Crawl through the vent", 42),
          c("stairs", "Climb the maintenance stairs", 10)],
         [rule("extreme_heat", "The pipes are glowing.",
               override={"vent": {"outcome": "death", "message": "The vent is basically an oven today."}})]),

    room(42, "Generator Room", "underworks",
         "A dead generator the size of a truck. A sign on the giant lever reads WEATHER MACHINE: OUT OF ORDER.",
         [nothing("lever", "Pull the giant lever", "Nothing. It's out of order. The sign told you."),
          c("elevator", "Take the brass elevator up", 31),
          c("vent", "Squeeze back through the vent", 41)],
         [rule("thunderstorm", "Lightning strikes the rod on the roof and the generator roars to life.",
               override={"lever": {"outcome": "move", "to": 44, "message": "The lever slams down and a hidden door grinds open."}},
               disable=["elevator"])]),

    room(43, "Crypt", "underworks",
         "Stone coffins in rows. A skeleton in an adventurer's hat clutches a note. A cold draft comes from somewhere ahead.",
         [nothing("note", "Read the note", "It says: \"The gate is real. Follow the cold air.\" Then, smaller: \"Don't eat the stew.\""),
          death("coffin", "Open the biggest coffin", "A vampire. A very rude vampire who was sleeping."),
          c("draft", "Follow the cold draft", 45)],
         [rule("tremor", "Dust falls from the ceiling.", disable=["draft"])]),

    # ---------------- FINALE ----------------
    room(44, "Weather Machine", "finale",
         "The Master's secret: a humming machine with a big dial labeled SUNNY, RAIN, SNOW, STORM. It's set to whatever it's doing outside right now.",
         [c("sunny", "Set the dial to Sunny forever", outcome="win", ending="weather_machine",
            message="You control the weather now. The Master files a formal complaint."),
          death("smash", "Smash it with the nearest wrench", "The storm inside the machine gets out.")]),

    room(45, "Antechamber", "finale",
         "A tall chamber carved with suns, clouds, raindrops and lightning bolts. At the far end, a huge gate.",
         [c("gate", "Approach the gate", 46),
          nothing("read", "Read the inscription", "It reads: \"Only the brave, or the very lost, get this far.\""),
          c("back", "Lose your nerve and drop back into the sewer", 39)]),

    room(46, "The Exit", "finale",
         "The gate creaks open. Real daylight. Real air. Real weather.",
         [c("leave", "Step through the gate", outcome="win", ending="true_exit",
            message="You escape WeatherScape. Outside, the weather is exactly the same as where you live. Suspicious."),
          c("stay", "Stay in the maze", outcome="restart", message="Honestly? Fair. The Master was right. This was fun.")],
         [rule("fog", "You can't see past the gate, but you can feel fresh air.")]),
]

data = {
    "version": 2,
    "start_room": 1,
    "weather_states": ["clear", "cloudy", "rain", "snow", "thunderstorm", "wind", "fog", "extreme_heat", "tremor"],
    "outcomes": ["move", "death", "win", "restart", "blocked", "nothing"],
    "regions": REGIONS,
    "endings": ENDINGS,
    "rooms": sorted(rooms, key=lambda r: r["id"]),
}

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT} with {len(rooms)} rooms")
