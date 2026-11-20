import logging
import time
from collections import Counter

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.content import CONTENT
from app.routers import devices, endings, rooms, runs, stats, weather

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="WeatherScape API", version="0.1.0")
for module in (weather, rooms, runs, endings, stats, devices):
    app.include_router(module.router, prefix="/api/v1")

# shortcut: fixed one-minute window per process, so a burst across the boundary can reach 2x the limit;
# move to Postgres or Redis if the API runs on more than one instance.
_window = 0
_hits: Counter[str] = Counter()


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    global _window
    if request.url.path.startswith("/api/"):
        minute = int(time.time() // 60)
        if minute != _window:
            _window = minute
            _hits.clear()  # also keeps memory bounded to one minute of callers
        key = request.headers.get("x-device-id") or (request.client.host if request.client else "?")
        _hits[key] += 1
        if _hits[key] > settings.rate_limit_per_minute:
            return JSONResponse({"detail": "Too many requests. The Master needs a minute."}, status_code=429)
    return await call_next(request)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "content_version": CONTENT.version}
