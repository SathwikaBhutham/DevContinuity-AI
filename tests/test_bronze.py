"""Unit tests for Bronze storage. Files go to a temporary folder."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.ingestion.bronze import BronzeStore, WriteResult
from app.ingestion.records import RawRecord, SourceType


def record(source_id, text="original"):
    return RawRecord.create(
        project_id="demo",
        source_type=SourceType.ISSUE,
        source_id=source_id,
        run_id=uuid4(),
        payload={"text": text},
    )


def files(root):
    return sorted(root.rglob("*.*"))


def test_repeated_sync_creates_no_duplicates(tmp_path):
    records = [record("1"), record("2")]

    assert BronzeStore(tmp_path).write(records) == WriteResult(2, 0)
    assert BronzeStore(tmp_path).write(records) == WriteResult(0, 2)
    assert len(files(tmp_path)) == 1


def test_changed_item_is_added_as_a_new_version(tmp_path):
    store = BronzeStore(tmp_path)
    store.write([record("1")])
    [original] = files(tmp_path)
    before = original.read_bytes()
    edited = record("1", "edited")

    assert store.write([edited]) == WriteResult(1, 0)
    assert store.versions("demo", SourceType.ISSUE) == {"1": edited.content_hash}
    assert original.read_bytes() == before


def test_non_english_text_is_preserved(tmp_path):
    text = "\u0928\u092e\u0938\u094d\u0924\u0947"
    BronzeStore(tmp_path).write([record("1", text)])
    [path] = files(tmp_path)

    loaded = RawRecord.model_validate_json(path.read_text(encoding="utf-8"))
    assert loaded.payload["text"] == text


def test_failed_run_keeps_finished_batches_only(tmp_path):
    def interrupted():
        yield record("1")
        yield record("2")
        yield record("3")
        raise ConnectionError("network lost")

    store = BronzeStore(tmp_path)
    with pytest.raises(ConnectionError):
        store.write(interrupted(), batch_size=2)

    assert set(store.versions("demo", SourceType.ISSUE)) == {"1", "2"}
    assert [path.suffix for path in files(tmp_path)] == [".jsonl"]


def test_damaged_file_is_detected(tmp_path):
    store = BronzeStore(tmp_path)
    store.write([record("1")])
    [path] = files(tmp_path)
    path.write_text(path.read_text().replace("original", "altered"))

    with pytest.raises(ValidationError, match="content_hash"):
        store.versions("demo", SourceType.ISSUE)
