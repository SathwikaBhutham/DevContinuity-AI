"""Read Bronze records and write Delta tables."""

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from app.config import PROJECT_ROOT
from app.ingestion.records import SourceType

DATA = PROJECT_ROOT / "data"

# The columns that identify one row of each table inside a project.
KEYS = {
    "silver": {
        "developers": ["developer_id"],
        "tasks": ["task_id"],
        "requirements": ["requirement_id"],
        "documents": ["file_path", "section_number"],
        "commits": ["commit_id"],
        "commit_files": ["commit_id", "file_path"],
        "pull_requests": ["pull_request"],
        "pull_request_commits": ["pull_request", "commit_id"],
        "issues": ["issue"],
        "requirement_mentions": [
            "requirement_id", "source_type", "source_id", "place", "excerpt",
        ],
        "quarantine": ["source_type", "source_id", "original"],
        "quality_results": ["check_name"],
    },
    "gold": {
        "code_changes": ["commit_id", "file_path"],
        "requirements": ["requirement_id"],
        "decisions": ["file_path"],
        "open_issues": ["issue"],
        "developer_activity": ["developer_id"],
        "knowledge_gaps": ["gap", "item", "detail", "developer_id"],
    },
}


def read_latest(
    spark: SparkSession, project_id: str, source_type: SourceType, payload: str
) -> DataFrame:
    """Return the newest version of every Bronze item of one type."""
    schema = (
        "project_id STRING, source_id STRING, source_url STRING, "
        f"source_updated_at TIMESTAMP, ingested_at TIMESTAMP, payload {payload}"
    )
    folder = DATA / "bronze" / source_type.value / project_id
    newest_first = Window.partitionBy("project_id", "source_id").orderBy(
        F.desc("ingested_at")
    )
    return (
        spark.read.schema(schema)
        .json(str(folder))
        .withColumn("rank", F.row_number().over(newest_first))
        .filter("rank = 1")
        .drop("rank")
    )


def write_table(table: DataFrame, layer: str, name: str, project_id: str) -> str:
    """Save only the rows that changed, and describe what happened."""
    path = str(DATA / layer / name)
    if not DeltaTable.isDeltaTable(table.sparkSession, path):
        table.write.format("delta").save(path)
        return "created"

    keys = ["project_id", *KEYS[layer][name]]
    values = [column for column in table.columns if column not in keys]
    same_row = " AND ".join(f"old.`{key}` <=> new.`{key}`" for key in keys)
    changed = " OR ".join(f"NOT (old.`{v}` <=> new.`{v}`)" for v in values)
    target = DeltaTable.forPath(table.sparkSession, path)
    version_before = target.history(1).first().version
    merge = target.alias("old").merge(table.alias("new"), same_row)
    if values:
        merge = merge.whenMatchedUpdateAll(condition=changed)
    (
        merge.whenNotMatchedInsertAll()
        .whenNotMatchedBySourceDelete(condition=f"old.project_id = '{project_id}'")
        .execute()
    )
    latest = target.history(1).first()
    counts = [
        int(latest.operationMetrics.get(f"numTargetRows{action}", 0))
        for action in ("Inserted", "Updated", "Deleted")
    ]
    if latest.version == version_before or not any(counts):
        return "unchanged"
    return "{} added, {} updated, {} removed".format(*counts)


def register_views(spark: SparkSession, project_id: str | None = None) -> None:
    """Make every Delta table available to SQL, e.g. as silver_tasks."""
    for log in sorted(DATA.glob("*/*/_delta_log")):
        folder = log.parent
        table = spark.read.format("delta").load(str(folder))
        if project_id:
            table = table.filter(F.col("project_id") == project_id)
        table.createOrReplaceTempView(f"{folder.parent.name}_{folder.name}")
