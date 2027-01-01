"""Integration tests for the history of data loads."""

from contextlib import contextmanager

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("deltalake")

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

from app.api import main
from app.api.dependencies import get_session
from app.database.connection import get_engine
from app.database.repositories.imports import Changes
from app.database.repositories.runs import RunRepository
from app.processing import publish as module

pytestmark = pytest.mark.integration
PROJECT = "runs-test"
URL = f"/api/projects/{PROJECT}/runs"


@pytest.fixture
def session():
    """Use one transaction for the test and the API, then undo it."""
    with Session(get_engine()) as session:
        main.app.dependency_overrides[get_session] = lambda: session
        yield session
        main.app.dependency_overrides.clear()
        session.rollback()


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def transaction(session):
    """Behave like session_scope, but inside the test's transaction."""

    @contextmanager
    def scope():
        with session.begin_nested():
            yield session

    return scope


def test_successful_load_is_recorded(client, transaction, monkeypatch):
    monkeypatch.setattr(module, "publish", lambda *_: {"tasks": Changes(added=2)})
    module.publish_and_record(PROJECT, "Test", transaction)
    (run,) = client.get(URL).json()

    assert (run["status"], run["error"]) == ("succeeded", None)
    assert run["changes"] == {"tasks": {"added": 2, "updated": 0, "removed": 0}}
    assert run["seconds"] >= 0


def test_failed_load_is_recorded_and_still_fails(client, transaction, monkeypatch):
    def broken(*_):
        raise FileNotFoundError("No Delta table\nmore details")

    monkeypatch.setattr(module, "publish", broken)
    with pytest.raises(FileNotFoundError):
        module.publish_and_record(PROJECT, "Test", transaction)
    (run,) = client.get(URL).json()

    assert (run["status"], run["changes"]) == ("failed", None)
    assert run["error"] == "FileNotFoundError: No Delta table"


def test_newest_runs_come_first(session, client):
    numbers = [RunRepository(session).start(PROJECT) for _ in range(3)]
    runs = client.get(URL, params={"limit": 2}).json()

    assert [run["run_id"] for run in runs] == [numbers[2], numbers[1]]
    assert (runs[0]["status"], runs[0]["seconds"]) == ("running", None)
    assert client.get(URL, params={"limit": 0}).status_code == 422


@pytest.mark.parametrize(
    ("statement", "error"),
    [
        ("DELETE FROM core.import_runs", ProgrammingError),
        ("UPDATE core.import_runs SET status = 'succeeded'", IntegrityError),
    ],
)
def test_history_is_protected(session, statement, error):
    RunRepository(session).start(PROJECT)

    with pytest.raises(error):
        session.execute(text(statement))
