"""Tests for the settings loader."""

import pytest

from app.config import load_settings

TEST_VALUES = {
    "APP_ENV": "test",
    "LOG_LEVEL": "DEBUG",
    "DB_HOST": "test-host",
    "DB_PORT": "6000",
    "DB_NAME": "test_db",
    "DB_USER": "test_user",
    "DB_PASSWORD": "dummy-password",
}


@pytest.fixture(autouse=True)
def test_environment(monkeypatch):
    """Use test values instead of the real .env values."""
    for name, value in TEST_VALUES.items():
        monkeypatch.setenv(name, value)


def test_settings_are_loaded():
    settings = load_settings()

    assert settings.db_host == "test-host"
    assert settings.db_port == 6000


def test_missing_setting_gives_clear_error(monkeypatch):
    monkeypatch.delenv("DB_NAME")

    with pytest.raises(RuntimeError, match="DB_NAME"):
        load_settings()


def test_password_is_hidden_when_printed():
    assert "dummy-password" not in repr(load_settings())


def test_github_token_is_hidden_and_optional(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy-token")
    assert load_settings().github_token == "dummy-token"
    assert "dummy-token" not in repr(load_settings())

    monkeypatch.delenv("GITHUB_TOKEN")
    assert load_settings().github_token is None
