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
from app.processing.requirements import (
    DOCUMENT_PAYLOAD,
    clean_documents,
    clean_requirements,
    find_mentions,
)
from app.processing.spark import create_spark
from app.processing.tables import read_latest, write_table


def build_silver(
    spark: SparkSession, project_id: str, developers_file: Path
) -> None:
    """Clean every source and save the results."""

    def read(source_type: SourceType, payload: str) -> DataFrame:
        return read_latest(spark, project_id, source_type, payload).cache()

    def save(name: str, table: DataFrame) -> DataFrame:
        table = table.cache()
        changes = write_table(table, "silver", name, project_id)
        print(f"silver {name:<22} {table.count():>4} rows   {changes}")
        return table

    rows = spark.read.csv(str(developers_file), header=True)
    developers = save("developers", clean_developers(rows, project_id))

    records = read(SourceType.TASK, TASK_PAYLOAD)
    tasks, bad_tasks = split_valid(clean_tasks(records), "task", "task_id")
    tasks = save("tasks", tasks)

    records = read(SourceType.DOCUMENT, DOCUMENT_PAYLOAD)
    documents = save("documents", clean_documents(records))
    requirements, bad_requirements = split_valid(
        clean_requirements(documents), "requirement", "requirement_id"
    )
    requirements = save("requirements", requirements)
    rejected = bad_tasks.unionByName(bad_requirements)
    save("quarantine", rejected.dropDuplicates(["source_type", "source_id", "original"]))

    records = read(SourceType.COMMIT, github.COMMIT_PAYLOAD)
    commits = save("commits", github.clean_commits(records, developers))
    commit_files = save("commit_files", github.clean_commit_files(records))

    records = read(SourceType.PULL_REQUEST, github.PULL_REQUEST_PAYLOAD)
    pull_requests = save("pull_requests", github.clean_pull_requests(records))
    pull_request_commits = save(
        "pull_request_commits",
        github.clean_pull_request_commits(records, developers),
    )

    records = read(SourceType.ISSUE, github.ISSUE_PAYLOAD)
    issues = save("issues", github.clean_issues(records))

    save(
        "requirement_mentions",
        find_mentions(
            tasks=tasks,
            commits=commits,
            commit_files=commit_files,
            pull_requests=pull_requests,
            pull_request_commits=pull_request_commits,
            issues=issues,
            documents=documents,
            requirements=requirements,
        ),
    )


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
