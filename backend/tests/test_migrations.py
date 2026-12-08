"""The Alembic migration must build exactly the schema the models describe."""

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.operations import Operations

import app.models  # noqa: F401 - register models
from app.db.base import Base

MIGRATION = Path(__file__).resolve().parents[1] / "migrations" / "versions" / "001_initial_schema.py"


def test_migration_matches_models():
    spec = importlib.util.spec_from_file_location("initial_schema", MIGRATION)
    migration = importlib.util.module_from_spec(spec)

    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            spec.loader.exec_module(migration)  # binds `op` to this context
            migration.upgrade()
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)

    assert diff == []
