"""Cleaning rules for commits, pull requests and issues."""

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

from app.processing.cleaning import strip, text

AUTHOR = "author: STRUCT<name: STRING, email: STRING, date: TIMESTAMP>"
FILES = (
    "files: ARRAY<STRUCT<filename: STRING, previous_filename: STRING, "
    "status: STRING, additions: INT, deletions: INT, patch: STRING>>"
)
COMMENTS = "ARRAY<STRUCT<body: STRING>>"

COMMIT_PAYLOAD = (
    f"STRUCT<commit: STRUCT<message: STRING, {AUTHOR}>, "
    "parents: ARRAY<STRUCT<sha: STRING>>, "
    f"stats: STRUCT<additions: INT, deletions: INT>, {FILES}>"
)
PULL_REQUEST_PAYLOAD = (
    "STRUCT<pull_request: STRUCT<number: INT, title: STRING, body: STRING, "
    "state: STRING, created_at: TIMESTAMP, merged_at: TIMESTAMP, "
    "closed_at: TIMESTAMP, head: STRUCT<ref: STRING>>, "
    f"commits: ARRAY<STRUCT<sha: STRING, commit: STRUCT<message: STRING, {AUTHOR}>>>, "
    f"{FILES}, comments: {COMMENTS}, reviews: {COMMENTS}, "
    f"review_comments: {COMMENTS}>"
)
ISSUE_PAYLOAD = (
    "STRUCT<issue: STRUCT<number: INT, title: STRING, body: STRING, state: STRING, "
    "created_at: TIMESTAMP, closed_at: TIMESTAMP, "
    f"labels: ARRAY<STRUCT<name: STRING>>>, comments: {COMMENTS}>"
)


def title_of(message: str) -> Column:
    """Return the first line of a commit message."""
    return strip(F.split_part(F.col(message), F.lit("\n"), F.lit(1)))


def description_of(message: str) -> Column:
    """Return everything after the first line, or NULL."""
    rest = F.regexp_replace(F.col(message), r"^[^\n]*\n?", "")
    return F.nullif(strip(rest), F.lit(""))


def bodies(*columns: str) -> Column:
    """Combine comment lists into one list of non-empty texts."""
    lists = [F.coalesce(F.col(f"{name}.body"), F.array()) for name in columns]
    return F.filter(F.concat(*lists), lambda body: strip(body) != "")


def match_developers(table: DataFrame, developers: DataFrame) -> DataFrame:
    """Add the developer who owns each author email, or NULL if unknown."""
    owners = developers.select(
        "project_id", "developer_id", F.explode("emails").alias("author_email")
    )
    return table.join(owners, ["project_id", "author_email"], "left")


def clean_commits(records: DataFrame, developers: DataFrame) -> DataFrame:
    """Return one row per commit on the default branch."""
    commits = records.select(
        "project_id",
        F.col("source_id").alias("commit_id"),
        title_of("payload.commit.message").alias("title"),
        description_of("payload.commit.message").alias("description"),
        F.col("payload.commit.author.name").alias("author_name"),
        F.lower("payload.commit.author.email").alias("author_email"),
        F.col("payload.commit.author.date").alias("authored_at"),
        (F.size("payload.parents") > 1).alias("is_merge"),
        F.col("payload.stats.additions").alias("additions"),
        F.col("payload.stats.deletions").alias("deletions"),
        "source_url",
        "ingested_at",
    )
    return match_developers(commits, developers)


def clean_commit_files(records: DataFrame) -> DataFrame:
    """Return one row per file changed, leaving out merge commits."""
    return (
        records.filter(F.size("payload.parents") <= 1)
        .select(
            "project_id",
            F.col("source_id").alias("commit_id"),
            F.explode("payload.files").alias("file"),
        )
        .select(
            "project_id",
            "commit_id",
            F.col("file.filename").alias("file_path"),
            F.col("file.previous_filename").alias("previous_path"),
            F.col("file.status").alias("change_type"),
            F.col("file.additions").alias("additions"),
            F.col("file.deletions").alias("deletions"),
            F.col("file.patch").alias("patch"),
        )
    )


def clean_pull_requests(records: DataFrame) -> DataFrame:
    """Return one row per pull request."""
    pull = "payload.pull_request"
    return records.select(
        "project_id",
        F.col(f"{pull}.number").alias("pull_request"),
        text(f"{pull}.title").alias("title"),
        text(f"{pull}.body").alias("description"),
        F.when(F.col(f"{pull}.merged_at").isNotNull(), "merged")
        .otherwise(F.col(f"{pull}.state"))
        .alias("status"),
        F.col(f"{pull}.head.ref").alias("branch"),
        F.col("payload.files.filename").alias("file_paths"),
        bodies(
            "payload.comments", "payload.reviews", "payload.review_comments"
        ).alias("comments"),
        F.col(f"{pull}.created_at").alias("created_at"),
        F.col(f"{pull}.merged_at").alias("merged_at"),
        F.col(f"{pull}.closed_at").alias("closed_at"),
        "source_url",
        "ingested_at",
    )


def clean_pull_request_commits(
    records: DataFrame, developers: DataFrame
) -> DataFrame:
    """Return one row per commit in a pull request, merged or not."""
    commits = records.select(
        "project_id",
        F.col("payload.pull_request.number").alias("pull_request"),
        F.posexplode("payload.commits").alias("position", "item"),
    ).select(
        "project_id",
        "pull_request",
        (F.col("position") + 1).alias("position"),
        F.col("item.sha").alias("commit_id"),
        title_of("item.commit.message").alias("title"),
        F.lower("item.commit.author.email").alias("author_email"),
        F.col("item.commit.author.date").alias("authored_at"),
    )
    return match_developers(commits, developers)


def clean_issues(records: DataFrame) -> DataFrame:
    """Return one row per issue."""
    issue = "payload.issue"
    return records.select(
        "project_id",
        F.col(f"{issue}.number").alias("issue"),
        text(f"{issue}.title").alias("title"),
        text(f"{issue}.body").alias("description"),
        F.col(f"{issue}.state").alias("status"),
        F.col(f"{issue}.labels.name").alias("labels"),
        bodies("payload.comments").alias("comments"),
        F.col(f"{issue}.created_at").alias("created_at"),
        F.col(f"{issue}.closed_at").alias("closed_at"),
        "source_url",
        "ingested_at",
    )
