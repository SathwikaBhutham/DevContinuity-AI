"""Read requirements and find every place that mentions them."""

from functools import reduce

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

from app.processing.cleaning import PRIORITIES, problem, standardize, strip

DOCUMENT_PAYLOAD = (
    "STRUCT<file_path: STRING, format: STRING, file_sha256: STRING, "
    "sections: ARRAY<STRUCT<location: STRING, text: STRING>>>"
)
REQUIREMENT_ID = r"\bREQ-\d+\b"
TEST_FILE = r"(^|/)tests?/|(^|/)test_[^/]*$|_test\.[^/.]+$"


def clean_documents(records: DataFrame) -> DataFrame:
    """Return one row per page or heading of every document."""
    return records.select(
        "project_id",
        F.col("payload.file_path").alias("file_path"),
        F.col("payload.format").alias("format"),
        F.col("payload.file_sha256").alias("file_sha256"),
        F.posexplode("payload.sections").alias("position", "section"),
        "source_updated_at",
        "ingested_at",
    ).select(
        "project_id",
        "file_path",
        (F.col("position") + 1).alias("section_number"),
        F.col("section.location").alias("location"),
        F.col("section.text").alias("text"),
        "format",
        "file_sha256",
        "source_updated_at",
        "ingested_at",
    )


def _field(name: str) -> Column:
    """Read the value written after 'Name:' on its own line."""
    found = F.regexp_extract("text", rf"(?m)^{name}:[ \t]*(.+)$", 1)
    return F.nullif(strip(found), F.lit(""))


def clean_requirements(documents: DataFrame) -> DataFrame:
    """Read each section whose heading looks like 'REQ-024: Title'."""
    heading = r"^(REQ-\d+):\s*(.+)$"
    requirement_id = F.regexp_extract("location", heading, 1)
    copies = Window.partitionBy("project_id", requirement_id)
    priority = _field("Priority")
    created, changed = _field("Created"), _field("Changed")
    clean_priority = standardize(priority, {name: name for name in PRIORITIES})
    created_on, changed_on = created.try_cast("date"), changed.try_cast("date")
    criteria = F.transform(
        F.regexp_extract_all("text", F.lit(r"(?m)^- (.+)$"), 1),
        lambda item: strip(item),
    )
    return documents.filter(F.col("location").rlike(heading)).select(
        "project_id",
        requirement_id.alias("requirement_id"),
        strip(F.regexp_extract("location", heading, 2)).alias("title"),
        _field("Description").alias("description"),
        criteria.alias("acceptance_criteria"),
        clean_priority.alias("priority"),
        _field("Owner").alias("owner"),
        created_on.alias("created_on"),
        changed_on.alias("changed_on"),
        "file_path",
        "ingested_at",
        F.col("text").alias("original"),
        F.array_compact(
            F.array(
                problem(F.count("*").over(copies) > 1, "Defined twice", requirement_id),
                problem(clean_priority.isNull(), "Unknown priority", priority),
                problem(created_on.isNull(), "Invalid created date", created),
                problem(
                    changed.isNotNull() & changed_on.isNull(),
                    "Invalid changed date",
                    changed,
                ),
                problem(
                    F.size(criteria) == 0, "No acceptance criteria", requirement_id
                ),
            )
        ).alias("problems"),
    )


def _mentions(
    table: DataFrame, source_type: str, source_id: str, place: Column, content: Column
) -> DataFrame:
    """Return one row per requirement ID and line of text."""
    return (
        table.select(
            "project_id",
            F.lit(source_type).alias("source_type"),
            F.col(source_id).cast("string").alias("source_id"),
            place.alias("place"),
            F.explode(F.split(content, "\n")).alias("line"),
        )
        .withColumn(
            "requirement_id",
            F.explode(F.regexp_extract_all(F.upper("line"), F.lit(REQUIREMENT_ID), 0)),
        )
        .withColumn("excerpt", F.substring(strip(F.col("line")), 1, 300))
        .drop("line")
    )


def find_mentions(
    tasks: DataFrame,
    commits: DataFrame,
    commit_files: DataFrame,
    pull_requests: DataFrame,
    pull_request_commits: DataFrame,
    issues: DataFrame,
    documents: DataFrame,
    requirements: DataFrame,
) -> DataFrame:
    """Collect every mention of a requirement, with the text as evidence."""
    found = [
        _mentions(
            tasks, "task", "task_id", F.lit("requirement_id"), F.col("requirement_id")
        )
    ]
    for table, source_type, source_id in (
        (commits, "commit", "commit_id"),
        (pull_requests, "pull_request", "pull_request"),
        (issues, "issue", "issue"),
    ):
        for column in ("title", "description"):
            found.append(
                _mentions(table, source_type, source_id, F.lit(column), F.col(column))
            )
    for table, source_type in ((pull_requests, "pull_request"), (issues, "issue")):
        comments = F.array_join("comments", "\n")
        found.append(
            _mentions(table, source_type, source_type, F.lit("comment"), comments)
        )
    commit_place = F.concat(F.lit("commit "), F.substring("commit_id", 1, 7))
    found.append(
        _mentions(
            pull_request_commits,
            "pull_request",
            "pull_request",
            commit_place,
            F.col("title"),
        )
    )

    added = F.regexp_replace(
        F.array_join(F.regexp_extract_all("patch", F.lit(r"(?m)^\+(.*)$"), 1), "\n"),
        r"\r",
        "",
    )
    is_test = F.col("file_path").rlike(TEST_FILE)
    for source_type, files in (
        ("test_file", commit_files.filter(is_test)),
        ("code_file", commit_files.filter(~is_test)),
    ):
        found.append(_mentions(files, source_type, "file_path", commit_place, added))

    sections = _mentions(
        documents, "document", "file_path", F.col("location"), F.col("text")
    )
    own_heading = F.concat(F.col("requirement_id"), F.lit(":"))
    defines_it = F.col("place").startswith(own_heading)
    found.append(sections.filter(~defines_it))

    known = requirements.select("project_id", "requirement_id").withColumn(
        "is_known", F.lit(True)
    )
    return (
        reduce(DataFrame.unionByName, found)
        .dropDuplicates()
        .join(known, ["project_id", "requirement_id"], "left")
        .fillna({"is_known": False})
    )
