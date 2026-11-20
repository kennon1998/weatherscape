"""Draws docs/maze_map.svg and docs/maze_map.png from the room seed with Graphviz.

Run: python tools/draw_map.py   (needs the `dot` command installed)
Solid gray arrows exist in every weather. Dashed colored arrows only open in the weather named on them.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "api/app/data/rooms_seed.json").read_text(encoding="utf-8"))

REGION_COLORS = {
    "hub": "#f2d16b", "waterlands": "#9cc9f0", "keep": "#d9a3a3", "gallery": "#c7b8ea",
    "wilds": "#a8d8a0", "underworks": "#c9c2b8", "finale": "#f5c38a",
}
WEATHER_COLORS = {
    "clear": "#e0a800", "cloudy": "#7a8796", "rain": "#2f6fd6", "snow": "#48a6c9",
    "thunderstorm": "#7b3fbf", "wind": "#2e9e8f", "fog": "#8c8c8c", "extreme_heat": "#d4542b", "tremor": "#8a5a2b",
}

lines = [
    "digraph maze {",
    '  graph [rankdir=LR, bgcolor="white", fontname="Helvetica", fontsize=22, labelloc=t, '
    'label="WeatherScape maze (2026 expansion): 46 rooms, 7 endings", nodesep=0.35, ranksep=0.9, pad=0.4];',
    '  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, penwidth=1.2, color="#555555"];',
    '  edge [color="#9a9a9a", arrowsize=0.6, fontname="Helvetica", fontsize=9];',
]

ending_nodes = {}
for region, title in data["regions"].items():
    lines.append(f'  subgraph cluster_{region} {{ label="{title}"; style="rounded,filled"; '
                 f'fillcolor="{REGION_COLORS[region]}33"; color="{REGION_COLORS[region]}"; fontsize=16;')
    for r in data["rooms"]:
        if r["region"] != region:
            continue
        all_choices = r["choices"] + [c for w in r["weather_rules"] for c in w.get("add", [])]
        deaths = sum(1 for c in r["choices"] if c["outcome"] == "death") + sum(
            1 for w in r["weather_rules"] for p in w.get("override", {}).values() if p.get("outcome") == "death")
        tag = f"\\n{deaths} death{'s' if deaths != 1 else ''}" if deaths else ""
        lines.append(f'    r{r["id"]} [label="{r["id"]}. {r["name"]}{tag}", fillcolor="{REGION_COLORS[region]}"];')
    lines.append("  }")

for key, title in data["endings"].items():
    ending_nodes[key] = f"end_{key}"
    lines.append(f'  end_{key} [label="ENDING\\n{title}", shape=doubleoctagon, fillcolor="#ffe27a", fontsize=11];')

for r in data["rooms"]:
    src = f"r{r['id']}"
    for c in r["choices"]:
        if c["outcome"] == "move":
            lines.append(f"  {src} -> r{c['to']};")
        elif c["outcome"] == "win":
            lines.append(f'  {src} -> {ending_nodes[c["ending"]]} [color="#c9a000", penwidth=2];')
    for w in r["weather_rules"]:
        label = " / ".join(w["when"])
        color = WEATHER_COLORS[w["when"][0]]
        for c in w.get("add", []):
            lines.append(f'  {src} -> r{c["to"]} [style=dashed, color="{color}", fontcolor="{color}", label="{label}", penwidth=1.6];')
        for cid, p in w.get("override", {}).items():
            if p.get("outcome") == "move":
                lines.append(f'  {src} -> r{p["to"]} [style=dashed, color="{color}", fontcolor="{color}", label="{label}", penwidth=1.6];')
            if p.get("outcome") == "win":
                lines.append(f'  {src} -> {ending_nodes[p["ending"]]} [style=dashed, color="{color}", fontcolor="{color}", label="{label}", penwidth=2];')

lines.append("}")
dot = "\n".join(lines)
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/maze_map.dot").write_text(dot, encoding="utf-8", newline="\n")
for fmt in ("svg", "png"):
    args = ["dot", f"-T{fmt}", "-o", str(ROOT / f"docs/maze_map.{fmt}")]
    if fmt == "png":
        args.insert(1, "-Gdpi=110")
    subprocess.run(args, input=dot.encode(), check=True)
print("wrote docs/maze_map.svg, docs/maze_map.png")
