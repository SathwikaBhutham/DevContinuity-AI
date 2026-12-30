"""Integration tests for the database connection."""

import pytest
from psycopg.errors import InsufficientPrivilege
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.database.connection import check_connection, get_engine, session_scope

pytestmark = pytest.mark.integration


def test_connection_uses_expected_context():
    info = check_connection()

    assert info["account"] == "devcontinuity_app"
    assert info["schema"] == "core"
    assert info["timezone"] == "UTC"


def test_engine_is_reused():
    assert get_engine() is get_engine()


@pytest.mark.parametrize("schema", ["core", "public"])
def test_app_account_cannot_create_tables(schema):
    statement = text(f"CREATE TABLE {schema}.should_not_exist (id integer)")

    with pytest.raises(ProgrammingError) as error:
        with session_scope() as session:
            session.execute(statement)

    assert isinstance(error.value.orig, InsufficientPrivilege)
