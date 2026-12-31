"""Build the Silver tables for one project."""

import argparse
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession

from app.ingestion.records import SourceType
from app.processing import github_tables as github
from app.processing.cleaning import (
    TASK_PAYLOAD,
    clean_developers,
    clean_tasks,
    split_valid,
)
from app.processing.spark import create_spark
from app.processing.tables import read_latest, write_table


def build_silver(
    spark: SparkSession, project_id: str, developers_file: Path
) -> None:
    """Clean every source and save the results."""

    def read(source_type: SourceType, payload: str) -> DataFrame:
        return read_latest(spark, project_id, source_type, payload).cache()

    def save(name: str, table: DataFrame) -> None:
        table = table.cache()
        write_table(table, "silver", name, project_id)
        print(f"{name:<22} {table.count():>4} rows")

    rows = spark.read.csv(str(developers_file), header=True)
    developers = clean_developers(rows, project_id).cache()
    save("developers", developers)

    records = read(SourceType.TASK, TASK_PAYLOAD)
    tasks, rejected = split_valid(clean_tasks(records), "task", "task_id")
    save("tasks", tasks)
    save("quarantine", rejected)

    commits = read(SourceType.COMMIT, github.COMMIT_PAYLOAD)
    save("commits", github.clean_commits(commits, developers))
    save("commit_files", github.clean_commit_files(commits))

    pulls = read(SourceType.PULL_REQUEST, github.PULL_REQUEST_PAYLOAD)
    save("pull_requests", github.clean_pull_requests(pulls))
    save(
        "pull_request_commits",
        github.clean_pull_request_commits(pulls, developers),
    )

    issues = read(SourceType.ISSUE, github.ISSUE_PAYLOAD)
    save("issues", github.clean_issues(issues))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--developers", required=True, type=Path)
    args = parser.parse_args()
    spark = create_spark("silver")
    try:
        build_silver(spark, args.project, args.developers)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
