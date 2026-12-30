"""Unit tests for the standard raw record."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.ingestion.records import RawRecord, SourceType, hash_payload


def make_record(**changes):
    values = {
        "project_id": "customer-analytics",
        "source_type": SourceType.COMMIT,
        "source_id": "abc123",
        "run_id": uuid4(),
        "payload": {"message": "Fix revenue bug for REQ-024"},
    }
    return RawRecord.create(**(values | changes))


def test_times_are_converted_to_utc():
    record = make_record(source_updated_at="2026-12-30T10:00:00+05:30")

    assert record.source_updated_at == datetime(2026, 12, 30, 4, 30, tzinfo=UTC)
    assert record.source_updated_at.tzinfo is UTC


def test_time_without_timezone_is_rejected():
    with pytest.raises(ValidationError, match="timezone"):
        make_record(source_updated_at="2026-12-30T10:00:00")


@pytest.mark.parametrize("project_id", ["", "Customer Analytics", "../secrets"])
def test_unsafe_project_id_is_rejected(project_id):
    with pytest.raises(ValidationError, match="project_id"):
        make_record(project_id=project_id)


def test_hash_ignores_key_order_but_detects_changes():
    assert hash_payload({"a": 1, "b": 2}) == hash_payload({"b": 2, "a": 1})
    assert hash_payload({"a": 1}) != hash_payload({"a": 2})


def test_new_version_keeps_key_but_changes_hash():
    first = make_record()
    second = make_record(payload={"message": "Edited"})

    assert first.key == second.key
    assert first.content_hash != second.content_hash


def test_record_survives_saving_and_loading():
    record = make_record()

    assert RawRecord.model_validate_json(record.model_dump_json()) == record


def test_altered_payload_is_detected():
    data = make_record().model_dump()
    data["payload"] = {"message": "Tampered"}

    with pytest.raises(ValidationError, match="content_hash"):
        RawRecord.model_validate(data)
