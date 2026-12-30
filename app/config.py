"""Load application settings from environment variables."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """All settings the application needs."""

    app_env: str
    log_level: str
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str = field(repr=False)
    db_password: str = field(repr=False)
    github_token: str | None = field(default=None, repr=False)


def _require(name: str) -> str:
    """Return an environment variable, or fail with a clear message."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing setting: {name}. Add it to your .env file.")
    return value


def load_settings() -> Settings:
    """Read every setting and return them as one object."""
    return Settings(
        app_env=_require("APP_ENV"),
        log_level=_require("LOG_LEVEL"),
        db_host=_require("DB_HOST"),
        db_port=int(_require("DB_PORT")),
        db_name=_require("DB_NAME"),
        db_user=_require("DB_USER"),
        db_password=_require("DB_PASSWORD"),
        github_token=os.getenv("GITHUB_TOKEN") or None,
    )
