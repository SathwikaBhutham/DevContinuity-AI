"""Build the Gold tables: one table for each question people ask."""

import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from app.processing.spark import create_spark
from app.processing.tables import register_views, write_table

CODE_CHANGES = """
SELECT
    f.commit_id,
    f.file_path,
    f.change_type,
    f.additions,
    f.deletions,
    c.title,
    c.developer_id,
    c.authored_at,
    p.pull_request,
    COALESCE(p.description, c.description) AS reason,
    c.source_url
FROM silver_commit_files f
JOIN silver_commits c USING (commit_id)
LEFT JOIN (
    SELECT commit_id, min(pull_request) AS pull_request
    FROM silver_pull_request_commits
    GROUP BY commit_id
) link USING (commit_id)
LEFT JOIN silver_pull_requests p USING (pull_request)
"""

REQUIREMENTS = """
WITH pull_work AS (
    SELECT
        m.requirement_id,
        p.pull_request,
        p.status,
        max(c.authored_at) AS last_commit_at
    FROM silver_requirement_mentions m
    JOIN silver_pull_requests p
        ON m.source_type = 'pull_request'
        AND m.source_id = CAST(p.pull_request AS STRING)
        AND m.place <> 'comment'
    LEFT JOIN silver_pull_request_commits c USING (pull_request)
    GROUP BY ALL
),
pulls AS (
    SELECT
        requirement_id,
        array_sort(collect_set(pull_request) FILTER (WHERE status = 'merged'))
            AS merged_pull_requests,
        array_sort(collect_set(pull_request) FILTER (WHERE status = 'open'))
            AS open_pull_requests,
        max(last_commit_at) FILTER (WHERE status = 'merged') AS last_merged_at
    FROM pull_work
    GROUP BY requirement_id
),
direct AS (
    SELECT m.requirement_id, max(c.authored_at) AS last_direct_at
    FROM silver_requirement_mentions m
    JOIN silver_commits c ON m.source_type = 'commit' AND m.source_id = c.commit_id
    WHERE NOT c.is_merge
    GROUP BY m.requirement_id
),
tests AS (
    SELECT requirement_id, array_sort(collect_set(source_id)) AS test_files
    FROM silver_requirement_mentions
    WHERE source_type = 'test_file'
    GROUP BY requirement_id
),
work AS (
    SELECT
        requirement_id,
        array_sort(collect_set(task_id)) AS task_ids,
        count_if(status = 'done') AS done_tasks,
        count_if(status = 'in_progress') AS active_tasks
    FROM silver_tasks
    WHERE requirement_id IS NOT NULL
    GROUP BY requirement_id
),
evidence AS (
    SELECT
        r.requirement_id,
        r.title,
        r.priority,
        r.owner,
        r.changed_on,
        COALESCE(w.task_ids, array()) AS task_ids,
        COALESCE(w.done_tasks, 0) AS done_tasks,
        COALESCE(w.active_tasks, 0) AS active_tasks,
        COALESCE(p.merged_pull_requests, array()) AS merged_pull_requests,
        COALESCE(p.open_pull_requests, array()) AS open_pull_requests,
        COALESCE(t.test_files, array()) AS test_files,
        greatest(p.last_merged_at, d.last_direct_at) AS last_code_at
    FROM silver_requirements r
    LEFT JOIN work w USING (requirement_id)
    LEFT JOIN pulls p USING (requirement_id)
    LEFT JOIN direct d USING (requirement_id)
    LEFT JOIN tests t USING (requirement_id)
),
reviewed AS (
    SELECT
        *,
        array_compact(array(
            CASE WHEN done_tasks > 0 AND last_code_at IS NULL
                    AND size(open_pull_requests) = 0
                THEN 'A task is marked done, but no linked code was found.' END,
            CASE WHEN changed_on > date(last_code_at)
                THEN concat('Changed on ', changed_on,
                    ', after the last code change on ', date(last_code_at), '.') END
        )) AS review_reasons
    FROM evidence
)
SELECT
    requirement_id,
    title,
    priority,
    owner,
    CASE
        WHEN size(review_reasons) > 0 THEN 'needs_review'
        WHEN last_code_at IS NOT NULL AND size(test_files) > 0 THEN 'evidence_complete'
        WHEN last_code_at IS NOT NULL THEN 'not_tested'
        WHEN size(open_pull_requests) > 0 OR active_tasks > 0 THEN 'in_progress'
        ELSE 'not_started'
    END AS status,
    review_reasons,
    task_ids,
    merged_pull_requests,
    open_pull_requests,
    test_files,
    last_code_at,
    changed_on
FROM reviewed
"""

DECISION_FIELDS = {
    "problem": "Problem",
    "decision": "Decision",
    "reason": "Reason",
    "alternative": "Alternative considered",
    "related_file": "Related file",
}


def _decision_field(label: str) -> str:
    """Return SQL that reads the paragraph after a bold label."""
    pattern = rf"\\*\\*{label}:\\*\\*\\s*([\\s\\S]*?)(\\r?\\n\\s*\\r?\\n|\\z)"
    found = f"regexp_extract(text, '{pattern}', 1)"
    return f"nullif(trim(regexp_replace({found}, '[\\\\s`]+', ' ')), '')"


DECISIONS = f"""
SELECT
    regexp_extract(text, '(TDR-\\\\d+)', 1) AS decision_id,
    trim(regexp_extract(text, 'TDR-\\\\d+:([^\\\\r\\\\n]*)', 1)) AS title,
    {", ".join(f"{_decision_field(v)} AS {k}" for k, v in DECISION_FIELDS.items())},
    file_path
FROM silver_documents
WHERE file_path LIKE 'decisions/%' AND section_number = 1
"""

OPEN_ISSUES = """
SELECT
    i.issue,
    i.title,
    array_sort(collect_set(m.requirement_id)) AS requirement_ids,
    i.created_at,
    i.source_url
FROM silver_issues i
LEFT JOIN silver_requirement_mentions m
    ON m.source_type = 'issue' AND m.source_id = CAST(i.issue AS STRING)
WHERE i.status = 'open'
GROUP BY ALL
"""

DEVELOPER_ACTIVITY = """
WITH commits AS (
    SELECT developer_id, count(*) AS commits,
        min(authored_at) AS first_commit_at, max(authored_at) AS last_commit_at
    FROM silver_commits
    WHERE NOT is_merge
    GROUP BY developer_id
),
pulls AS (
    SELECT
        c.developer_id,
        array_sort(collect_set(p.pull_request) FILTER (WHERE p.status = 'merged'))
            AS merged_pull_requests,
        array_sort(collect_set(p.pull_request) FILTER (WHERE p.status = 'open'))
            AS open_pull_requests
    FROM silver_pull_request_commits c
    JOIN silver_pull_requests p USING (pull_request)
    GROUP BY c.developer_id
),
touched AS (
    SELECT developer_id, file_path FROM gold_code_changes
    UNION
    SELECT c.developer_id, explode(p.file_paths) AS file_path
    FROM silver_pull_request_commits c
    JOIN silver_pull_requests p USING (pull_request)
    WHERE p.status = 'open'
),
files AS (
    SELECT developer_id, array_sort(collect_set(file_path)) AS file_paths
    FROM touched
    GROUP BY developer_id
),
work AS (
    SELECT
        developer_id,
        count_if(status = 'done') AS done_tasks,
        array_sort(collect_set(task_id) FILTER (WHERE status <> 'done'))
            AS unfinished_tasks
    FROM silver_tasks
    GROUP BY developer_id
)
SELECT
    d.developer_id,
    d.name,
    d.role,
    d.left_on,
    COALESCE(c.commits, 0) AS commits,
    c.first_commit_at,
    c.last_commit_at,
    COALESCE(p.merged_pull_requests, array()) AS merged_pull_requests,
    COALESCE(p.open_pull_requests, array()) AS open_pull_requests,
    COALESCE(w.done_tasks, 0) AS done_tasks,
    COALESCE(w.unfinished_tasks, array()) AS unfinished_tasks,
    COALESCE(f.file_paths, array()) AS file_paths
FROM silver_developers d
LEFT JOIN commits c USING (developer_id)
LEFT JOIN pulls p USING (developer_id)
LEFT JOIN files f USING (developer_id)
LEFT JOIN work w USING (developer_id)
"""

KNOWLEDGE_GAPS = """
SELECT 'requirement_without_task' AS gap, requirement_id AS item,
    title AS detail, CAST(NULL AS STRING) AS developer_id
FROM gold_requirements WHERE size(task_ids) = 0
UNION ALL
SELECT 'requirement_needs_review', requirement_id, array_join(review_reasons, ' '), NULL
FROM gold_requirements WHERE status = 'needs_review'
UNION ALL
SELECT 'code_without_test', requirement_id, title, NULL
FROM gold_requirements WHERE status = 'not_tested'
UNION ALL
SELECT 'change_without_reason', substring(commit_id, 1, 7),
    concat(title, ' (', file_path, ')'), developer_id
FROM gold_code_changes
WHERE reason IS NULL AND change_type = 'modified' AND file_path NOT LIKE '%.md'
UNION ALL
SELECT 'task_without_requirement', task_id, description, developer_id
FROM silver_tasks WHERE requirement_id IS NULL
UNION ALL
SELECT 'task_without_developer', task_id, description, NULL
FROM silver_tasks WHERE developer_id IS NULL AND status <> 'done'
UNION ALL
SELECT 'unfinished_task_of_former_developer', t.task_id, t.description, t.developer_id
FROM silver_tasks t JOIN silver_developers d USING (developer_id)
WHERE t.status <> 'done' AND d.left_on < current_date()
UNION ALL
SELECT DISTINCT 'open_pull_request_of_former_developer',
    CAST(p.pull_request AS STRING), p.title, c.developer_id
FROM silver_pull_requests p
JOIN silver_pull_request_commits c USING (pull_request)
JOIN silver_developers d USING (developer_id)
WHERE p.status = 'open' AND d.left_on < current_date()
"""

# Order matters: later tables read earlier ones.
TABLES = {
    "code_changes": CODE_CHANGES,
    "requirements": REQUIREMENTS,
    "decisions": DECISIONS,
    "open_issues": OPEN_ISSUES,
    "developer_activity": DEVELOPER_ACTIVITY,
    "knowledge_gaps": KNOWLEDGE_GAPS,
}


def build_gold(spark: SparkSession, project_id: str) -> None:
    """Run every query and save the results."""
    for name, sql in TABLES.items():
        table = spark.sql(sql).withColumn("project_id", F.lit(project_id)).cache()
        table.createOrReplaceTempView(f"gold_{name}")
        changes = write_table(table, "gold", name, project_id)
        print(f"gold   {name:<22} {table.count():>4} rows   {changes}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    project_id = parser.parse_args().project
    spark = create_spark("gold")
    try:
        register_views(spark, project_id)
        build_gold(spark, project_id)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
