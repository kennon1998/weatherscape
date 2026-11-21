import logging
import time
import uuid
from collections import Counter
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import log
from app.config import settings
from app.content import CONTENT
from app.routers import devices, endings, rooms, runs, stats, weather
from app.services import notifier

log.setup()
access = logging.getLogger("app.access")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # shortcut: the alert job runs inside the API process, so 2+ instances would send duplicates;
    # move it to a single scheduled job (cron) if the API ever scales out.
    scheduler = BackgroundScheduler()
    if settings.notifications_enabled:
        scheduler.add_job(notifier.run_once, "interval", minutes=settings.notify_every_minutes)
        scheduler.start()
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(title="WeatherScape API", version="0.1.0", lifespan=lifespan)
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


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    # shortcut: trusts Content-Length; a chunked body without it is not capped. The app never sends one.
    if int(request.headers.get("content-length") or 0) > settings.max_body_bytes:
        return JSONResponse({"detail": "Request body too large"}, status_code=413)
    return await call_next(request)


@app.middleware("http")
async def request_log(request: Request, call_next):
    """Outermost: tags the request with an id, echoes it back, and logs one JSON line per request."""
    rid = request.headers.get("x-request-id", "")[:64] or uuid.uuid4().hex
    token = log.request_id.set(rid)
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        access.exception("unhandled error", extra={"fields": {"path": request.url.path}})
        raise
    finally:
        log.request_id.reset(token)
    response.headers["X-Request-Id"] = rid
    fields = {
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "ms": round((time.perf_counter() - start) * 1000, 1),
        "request_id": rid,
    }
    access.info("request", extra={"fields": fields})
    return response


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "content_version": CONTENT.version}
