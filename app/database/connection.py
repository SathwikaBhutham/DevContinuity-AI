"""Database engine and transaction management."""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.orm import Session

from app.config import load_settings


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create the connection pool once and reuse it."""
    settings = load_settings()
    url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    )
    return create_engine(
        url,
        pool_size=5,
        max_overflow=5,
        pool_pre_ping=True,
        connect_args={
            "connect_timeout": 5,
            "application_name": "devcontinuity",
        },
    )


@contextmanager
def session_scope() -> Iterator[Session]:
    """Commit if the block succeeds, roll back if it fails."""
    with Session(get_engine()) as session, session.begin():
        yield session


def check_connection() -> dict[str, str]:
    """Return basic facts about the current database connection."""
    query = text(
        "SELECT current_user AS account, "
        "current_database() AS database, "
        "current_schema() AS schema, "
        "current_setting('TimeZone') AS timezone"
    )
    with session_scope() as session:
        return dict(session.execute(query).mappings().one())
