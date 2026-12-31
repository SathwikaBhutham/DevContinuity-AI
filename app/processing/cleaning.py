"""Cleaning rules that turn Bronze records into Silver rows."""

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

TASK_PAYLOAD = (
    "STRUCT<file_name: STRING, row: STRUCT<task_id: STRING, description: STRING, "
    "assigned_to: STRING, priority: STRING, status: STRING, "
    "requirement_id: STRING, due_date: STRING>>"
)
TASK_STATUSES = {
    "open": "open",
    "to do": "open",
    "in progress": "in_progress",
    "done": "done",
    "completed": "done",
    "closed": "done",
}
PRIORITIES = ("low", "medium", "high")


def strip(value: Column) -> Column:
    """Remove spaces, tabs and line breaks from both ends."""
    return F.regexp_replace(value, r"^\s+|\s+$", "")


def text(name: str) -> Column:
    """Clean a text column and turn blanks into NULL."""
    return F.nullif(strip(F.col(name)), F.lit(""))


def standardize(value: Column, accepted: dict[str, str]) -> Column:
    """Translate known spellings. Anything else becomes NULL."""
    spelling = F.regexp_replace(F.lower(value), r"[\s_-]+", " ")
    pairs = [F.lit(item) for pair in accepted.items() for item in pair]
    return F.try_element_at(F.create_map(*pairs), spelling)


def problem(condition: Column, message: str, value: Column) -> Column:
    """Describe a problem when the condition is true, otherwise NULL."""
    shown = F.coalesce(value, F.lit("(empty)"))
    return F.when(condition, F.concat(F.lit(f"{message}: "), shown))


def clean_tasks(records: DataFrame) -> DataFrame:
    """Clean tasks and list every problem found in each row."""
    status, priority = text("payload.row.status"), text("payload.row.priority")
    due = text("payload.row.due_date")
    requirement = F.upper(text("payload.row.requirement_id"))
    clean_status = standardize(status, TASK_STATUSES)
    clean_priority = standardize(priority, {name: name for name in PRIORITIES})
    due_on = due.try_cast("date")
    return records.select(
        "project_id",
        F.col("source_id").alias("task_id"),
        text("payload.row.description").alias("description"),
        text("payload.row.assigned_to").alias("developer_id"),
        clean_priority.alias("priority"),
        clean_status.alias("status"),
        requirement.alias("requirement_id"),
        due_on.alias("due_on"),
        "ingested_at",
        F.to_json("payload").alias("original"),
        F.array_compact(
            F.array(
                problem(clean_status.isNull(), "Unknown status", status),
                problem(clean_priority.isNull(), "Unknown priority", priority),
                problem(due.isNotNull() & due_on.isNull(), "Invalid due date", due),
                problem(
                    ~requirement.rlike(r"^REQ-\d+$"),
                    "Invalid requirement ID",
                    requirement,
                ),
            )
        ).alias("problems"),
    )


def split_valid(
    table: DataFrame, source_type: str, id_column: str
) -> tuple[DataFrame, DataFrame]:
    """Separate valid rows from rows that must be quarantined."""
    valid = table.filter(F.size("problems") == 0).drop("problems", "original")
    rejected = table.filter(F.size("problems") > 0).select(
        "project_id",
        F.lit(source_type).alias("source_type"),
        F.col(id_column).alias("source_id"),
        "problems",
        "original",
        "ingested_at",
    )
    return valid, rejected


def clean_developers(rows: DataFrame, project_id: str) -> DataFrame:
    """Return one row per developer, with all known email addresses."""
    emails = F.transform(F.split(F.lower("emails"), ";"), lambda email: strip(email))
    return rows.select(
        F.lit(project_id).alias("project_id"),
        text("developer_id").alias("developer_id"),
        text("name").alias("name"),
        text("role").alias("role"),
        text("joined").cast("date").alias("joined_on"),
        text("left").cast("date").alias("left_on"),
        emails.alias("emails"),
    )
