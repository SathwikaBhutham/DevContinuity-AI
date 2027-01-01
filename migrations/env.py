"""Run migrations as the owner account, which the application never uses."""

import os
from getpass import getpass

from alembic import context
from sqlalchemy import URL, create_engine, pool

from app.config import load_settings
from app.database.models import SCHEMA, Base

OWNER = "devcontinuity_owner"


def owner_url() -> URL:
    """Build the owner's address. The password is asked for, never saved."""
    settings = load_settings()
    password = os.getenv("DB_OWNER_PASSWORD") or getpass(f"Password for {OWNER}: ")
    return URL.create(
        drivername="postgresql+psycopg",
        username=OWNER,
        password=password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    )


def only_our_schema(name: str | None, kind: str, _parents: dict) -> bool:
    return name == SCHEMA if kind == "schema" else True


if context.is_offline_mode():
    raise SystemExit("Migrations need a database connection.")

engine = create_engine(
    owner_url(),
    poolclass=pool.NullPool,
    connect_args={"options": "-c search_path=public", "connect_timeout": 5},
)
with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        version_table_schema=SCHEMA,
        include_schemas=True,
        include_name=only_our_schema,
    )
    with context.begin_transaction():
        context.run_migrations()
