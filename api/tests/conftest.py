"""Test DB, client and frozen weather. Only API tests touch Postgres; the rest run without Docker."""

import os
from pathlib import Path

# Must happen before app.db is imported, so tests never touch the dev database.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://weatherscape:weatherscape@localhost:5432/weatherscape_test"
)

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, make_url, text  # noqa: E402

from app import main, weather  # noqa: E402
from app.db import engine  # noqa: E402

DEVICE = "6f1c2c0e-8f7a-4f53-9f0e-2d7a7f3b9a10"
OTHER_DEVICE = "0b9f4e9e-1c55-4a0c-b0a3-6f0c2b8e1d22"
FROZEN = weather.Weather("rain", "live", 61, 12.0, 10.0, True)


@pytest.fixture(scope="session")
def database():
    url = make_url(os.environ["DATABASE_URL"])
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}):
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()
    command.upgrade(Config(str(Path(__file__).parents[1] / "alembic.ini")), "head")


@pytest.fixture
def client(database, monkeypatch):
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE runs, run_events, endings_found"))
    main._hits.clear()
    weather._cache.clear()
    monkeypatch.setattr(weather, "_fetch", lambda lat, lon: FROZEN)
    return TestClient(main.app, headers={"X-Device-Id": DEVICE})
