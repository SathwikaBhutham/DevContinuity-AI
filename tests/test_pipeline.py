"""Tests for saving only changes and for skipping unchanged projects."""

import pytest

pytest.importorskip("pyspark")
pytest.importorskip("delta")

from app.processing import pipeline, tables

COLUMNS = "project_id STRING, task_id STRING, status STRING, tags ARRAY<STRING>"


def test_only_changed_rows_are_written(delta_spark, tmp_path, monkeypatch):
    monkeypatch.setattr(tables, "DATA", tmp_path)

    def save(project_id, *rows):
        data = [(project_id, *row) for row in rows]
        table = delta_spark.createDataFrame(data, COLUMNS)
        return tables.write_table(table, "silver", "tasks", project_id)

    first = [("T1", "open", ["a"]), ("T2", None, []), ("T3", "done", None)]
    assert save("one", *first) == "created"
    assert save("two", ("T1", "open", None)) == "1 added, 0 updated, 0 removed"
    assert save("one", *first) == "unchanged"

    changed = [("T1", "done", ["a"]), ("T2", None, []), ("T4", "open", None)]
    assert save("one", *changed) == "1 added, 1 updated, 1 removed"

    path = str(tmp_path / "silver" / "tasks")
    rows = delta_spark.read.format("delta").load(path).collect()
    assert sorted((row.project_id, row.task_id, row.status) for row in rows) == [
        ("one", "T1", "done"),
        ("one", "T2", None),
        ("one", "T4", "open"),
        ("two", "T1", "open"),
    ]


def test_fingerprint_follows_data_people_and_project(tmp_path):
    people = tmp_path / "developers.csv"
    people.write_text("developer_id\n")
    folder = tmp_path / "bronze" / "task" / "demo"
    folder.mkdir(parents=True)

    def current():
        return pipeline.fingerprint("demo", people, tmp_path)

    start = current()
    assert current() == start

    other = tmp_path / "bronze" / "task" / "other"
    other.mkdir()
    (other / "1.jsonl").write_text("{}")
    assert current() == start

    (folder / "1.jsonl").write_text("{}")
    with_data = current()
    assert with_data != start

    people.write_text("developer_id\ndev_01\n")
    assert current() != with_data


def test_unchanged_project_does_not_start_spark(tmp_path, monkeypatch):
    people = tmp_path / "developers.csv"
    people.write_text("developer_id\n")
    calls = []

    class FakeSpark:
        def stop(self):
            calls.append("stop")

    def step(name, result=None):
        return lambda *_: (calls.append(name), result)[1]

    monkeypatch.setattr(pipeline, "DATA", tmp_path)
    monkeypatch.setattr(pipeline, "create_spark", lambda _: FakeSpark())
    monkeypatch.setattr(pipeline, "build_silver", step("silver"))
    monkeypatch.setattr(pipeline, "register_views", step("views"))
    monkeypatch.setattr(pipeline, "build_gold", step("gold"))

    monkeypatch.setattr(pipeline, "check_silver", step("check", 1))
    assert pipeline.run_pipeline("demo", people) == 1
    assert calls == ["silver", "check", "stop"]

    calls.clear()
    monkeypatch.setattr(pipeline, "check_silver", step("check", 0))
    assert pipeline.run_pipeline("demo", people) == 0
    assert calls == ["silver", "check", "views", "gold", "stop"]

    calls.clear()
    assert pipeline.run_pipeline("demo", people) == 0
    assert calls == []
    assert pipeline.run_pipeline("demo", people, force=True) == 0
    assert "gold" in calls
