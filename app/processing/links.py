"""Find the documented links between project items."""

import re
from collections import defaultdict
from collections.abc import Iterable
from typing import Any, NamedTuple

Row = dict[str, Any]

LINK_TYPES = {
    "task": "has_task",
    "pull_request": "implemented_by",
    "commit": "implemented_by",
    "code_file": "implemented_by",
    "test_file": "tested_by",
    "issue": "discussed_in",
    "document": "described_in",
}
FIXES = re.compile(r"\b(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?):?\s+#(\d+)", re.I)
DECISION = re.compile(r"\bTDR-\d+\b", re.I)


class Link(NamedTuple):
    """One direction, such as requirement REQ-024 implemented_by pull_request 8."""

    from_type: str
    from_id: str
    relationship_type: str
    to_type: str
    to_id: str


class Evidence(NamedTuple):
    """The text that proves a link, and where it was found."""

    place: str
    excerpt: str


Links = dict[Link, set[Evidence]]


def find_links(
    mentions: Iterable[Row],
    pull_requests: Iterable[Row],
    pull_request_commits: Iterable[Row],
    issues: Iterable[Row],
    decisions: Iterable[Row],
) -> Links:
    """Return every documented link with all of its evidence."""
    links: Links = defaultdict(set)
    decision_files = {row["file_path"]: row["decision_id"] for row in decisions}
    decision_ids = set(decision_files.values())
    issue_numbers = {row["issue"] for row in issues}

    for row in mentions:
        if not row["is_known"]:
            continue
        kind, item = row["source_type"], row["source_id"]
        link_type = LINK_TYPES[kind]
        if kind == "pull_request" and row["place"] == "comment":
            link_type = "discussed_in"
        if item in decision_files:
            kind, item, link_type = "decision", decision_files[item], "decided_in"
        link = Link("requirement", row["requirement_id"], link_type, kind, item)
        links[link].add(Evidence(row["place"], row["excerpt"]))

    for row in pull_request_commits:
        link = Link(
            "pull_request", str(row["pull_request"]), "contains", "commit",
            row["commit_id"],
        )
        links[link].add(Evidence("commit list", row["title"]))

    for row in pull_requests:
        number = str(row["pull_request"])
        for line in (row["description"] or "").splitlines():
            evidence = Evidence("description", line.strip()[:300])
            for issue in FIXES.findall(line):
                if int(issue) in issue_numbers:
                    link = Link("issue", issue, "fixed_by", "pull_request", number)
                    links[link].add(evidence)
            for decision in DECISION.findall(line.upper()):
                if decision in decision_ids:
                    link = Link(
                        "pull_request", number, "explained_by", "decision", decision
                    )
                    links[link].add(evidence)
    return dict(links)
