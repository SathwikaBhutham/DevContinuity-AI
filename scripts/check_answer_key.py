"""Compare the Gold tables with the demo project's answer key."""

import json

from app.processing.spark import create_spark
from app.processing.tables import DATA, register_views

DEMO = DATA / "sample" / "customer-analytics"


def main() -> int:
    key = json.loads((DEMO / "answer_key.json").read_text(encoding="utf-8"))
    numbers = json.loads((DEMO / "github_numbers.json").read_text(encoding="utf-8"))
    pulls = numbers["pull_requests"]
    spark = create_spark("check-answer-key")
    try:
        register_views(spark, "customer-analytics")
        requirements = spark.table("gold_requirements").collect()
        activity = spark.table("gold_developer_activity").collect()
    finally:
        spark.stop()

    people = {row.developer_id: row for row in activity}
    correct = 0
    for row in sorted(requirements, key=lambda item: item.requirement_id):
        expected = key["requirements"][row.requirement_id]["status"]
        # Only a person can confirm completion, so Gold reports the evidence.
        expected = "evidence_complete" if expected == "completed" else expected
        if row.status == expected:
            correct += 1
        else:
            print(f"{row.requirement_id}: expected {expected}, found {row.status}")
    print(f"Requirement statuses: {correct} of {len(key['requirements'])} correct")

    wrong = correct != len(key["requirements"])
    for developer, expected in key["handover"].items():
        row = people[developer]
        checks = {
            "merged pull requests": row.merged_pull_requests
            == sorted(pulls[slug] for slug in expected["merged_pull_requests"]),
            "open pull requests": row.open_pull_requests
            == sorted(pulls[slug] for slug in expected["open_pull_requests"]),
            "unfinished tasks": row.unfinished_tasks == expected["unfinished_tasks"],
            "files": row.file_paths == sorted(expected["files"]),
        }
        for name, matches in checks.items():
            print(f"{row.name}, {name}: {'correct' if matches else 'WRONG'}")
            wrong = wrong or not matches
    return int(wrong)


if __name__ == "__main__":
    raise SystemExit(main())
