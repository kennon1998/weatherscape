from fastapi import FastAPI

from app.content import CONTENT

app = FastAPI(title="WeatherScape API", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "content_version": CONTENT.version}
