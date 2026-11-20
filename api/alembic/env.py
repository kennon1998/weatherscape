"""Alembic runs against the same engine (DATABASE_URL) and table metadata as the app."""

from alembic import context
from sqlmodel import SQLModel

import app.models  # noqa: F401  registers the tables on SQLModel.metadata
from app.db import engine

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=SQLModel.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
