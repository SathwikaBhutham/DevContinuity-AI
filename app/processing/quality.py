"""Check the Silver tables before anything is built on them."""

import argparse
from dataclasses import dataclass

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from app.ingestion.records import SourceType
from app.processing.spark import create_spark
from app.processing.tables import read_latest, register_views, write_table

ERROR, WARNING = "error", "warning"

KEYS = {
    "developers": ["developer_id"],
    "tasks": ["task_id"],
    "requirements": ["requirement_id"],
    "documents": ["file_path", "section_number"],
    "commits": ["commit_id"],
    "commit_files": ["commit_id", "file_path"],
    "pull_requests": ["pull_request"],
    "pull_request_commits": ["pull_request", "commit_id"],
    "issues": ["issue"],
}
SOURCES = {
    SourceType.TASK: ("tasks", "task_id"),
    SourceType.DOCUMENT: ("documents", "file_path"),
    SourceType.COMMIT: ("commits", "commit_id"),
    SourceType.PULL_REQUEST: ("pull_requests", "pull_request"),
    SourceType.ISSUE: ("issues", "issue"),
}


@dataclass(frozen=True)
class Check:
    """A query that returns one 'item' for every row breaking a rule."""

    name: str
    severity: str
    sql: str


def key_check(table: str, keys: list[str]) -> Check:
    """Keys must be present and must not repeat."""
    names = ", ".join(keys)
    missing = " OR ".join(f"{key} IS NULL" for key in keys)
    return Check(
        f"{table}: key is unique and present",
        ERROR,
        f"SELECT concat_ws('/', {names}) AS item FROM silver_{table} "
        f"GROUP BY {names} HAVING count(*) > 1 OR {missing}",
    )


def completeness_check(source: str, table: str, key: str) -> Check:
    """Every Bronze item must reach Silver or the quarantine."""
    return Check(
        f"{table}: nothing lost from Bronze",
        ERROR,
        f"SELECT source_id AS item FROM bronze_{source} "
        f"EXCEPT SELECT CAST({key} AS STRING) FROM silver_{table} "
        "EXCEPT SELECT source_id FROM silver_quarantine "
        f"WHERE source_type = '{source}'",
    )


CHECKS = [
    *(key_check(table, keys) for table, keys in KEYS.items()),
    *(completeness_check(s.value, table, key) for s, (table, key) in SOURCES.items()),
    Check(
        "developers: an email belongs to one person",
        ERROR,
        "SELECT email AS item FROM (SELECT developer_id, explode(emails) AS email "
        "FROM silver_developers) GROUP BY email "
        "HAVING count(DISTINCT developer_id) > 1",
    ),
    Check(
        "commit_files: commit exists",
        ERROR,
        "SELECT commit_id AS item FROM silver_commit_files "
        "LEFT ANTI JOIN silver_commits USING (commit_id)",
    ),
    Check(
        "tasks: developer is known",
        WARNING,
        "SELECT task_id AS item FROM silver_tasks "
        "LEFT ANTI JOIN silver_developers USING (developer_id) "
        "WHERE developer_id IS NOT NULL",
    ),
    Check(
        "commits: author is known",
        WARNING,
        "SELECT concat(substring(commit_id, 1, 7), ' ', author_name) AS item "
        "FROM silver_commits WHERE developer_id IS NULL",
    ),
    Check(
        "mentions: requirement exists",
        WARNING,
        "SELECT concat(requirement_id, ' in ', source_type, ' ', source_id) AS item "
        "FROM silver_requirement_mentions WHERE NOT is_known",
    ),
    Check(
        "quarantine: is empty",
        WARNING,
        "SELECT concat(source_type, ' ', source_id) AS item FROM silver_quarantine",
    ),
]


def run_checks(spark: SparkSession, project_id: str) -> DataFrame:
    """Run every check on the registered views and return the results."""
    rows = []
    for check in CHECKS:
        items = sorted(row.item or "(empty)" for row in spark.sql(check.sql).collect())
        rows.append((project_id, check.name, check.severity, len(items), items[:5]))
    return spark.createDataFrame(
        rows,
        "project_id STRING, check_name STRING, severity STRING, failures INT, "
        "examples ARRAY<STRING>",
    ).withColumn("checked_at", F.current_timestamp())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    project_id = parser.parse_args().project
    spark = create_spark("quality")
    try:
        register_views(spark, project_id)
        for source in SOURCES:
            records = read_latest(spark, project_id, source, "STRING")
            records.createOrReplaceTempView(f"bronze_{source.value}")
        results = run_checks(spark, project_id).cache()
        write_table(results, "silver", "quality_results", project_id)
        failed = results.filter("failures > 0").orderBy("severity", "check_name")
        for row in failed.collect():
            label = f"{row.severity.upper()} {row.check_name}"
            print(f"{label}: {row.failures} ({', '.join(row.examples)})")
        errors = failed.filter(F.col("severity") == ERROR).count()
        warnings = failed.count() - errors
        print(f"{results.count()} checks: {errors} errors, {warnings} warnings")
        return 1 if errors else 0
    finally:
        spark.stop()


if __name__ == "__main__":
    raise SystemExit(main())
