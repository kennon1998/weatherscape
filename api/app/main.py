import json
from pathlib import Path

from fastapi import FastAPI

SEED = Path(__file__).parent / "data" / "rooms_seed.json"
CONTENT_VERSION = json.loads(SEED.read_text(encoding="utf-8"))["version"]

app = FastAPI(title="WeatherScape API", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "content_version": CONTENT_VERSION}
