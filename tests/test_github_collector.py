"""Unit tests for the GitHub collector. No network access is needed."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.ingestion.github_collector import GitHubCollector
from app.ingestion.records import SourceType


def commit(sha, *files):
    return {
        "sha": sha,
        "html_url": f"https://github.com/demo/repo/commit/{sha}",
        "commit": {"committer": {"date": "2026-12-01T09:00:00Z"}},
        "files": [{"filename": name} for name in files],
    }


def item(number, comments=0, **extra):
    return {
        "number": number,
        "comments": comments,
        "html_url": f"https://github.com/demo/repo/issues/{number}",
        "updated_at": "2026-12-02T09:00:00Z",
        **extra,
    }


class FakeClient:
    """Stand in for GitHubClient, using prepared replies."""

    def __init__(self, lists=None, replies=None):
        self.lists = lists or {}
        self.replies = replies or {}
        self.requested = []
        self.params = {}

    def paginate(self, path, params=None):
        self.requested.append(path)
        self.params[path] = params
        yield from self.lists[path]

    def get(self, url):
        self.requested.append(url)
        body, next_url = self.replies[url]
        links = {"next": {"url": next_url}} if next_url else {}
        return SimpleNamespace(json=lambda: body, links=links)


def make_collector(client, repository="demo/repo"):
    return GitHubCollector(
        client, project_id="demo", repository=repository, run_id=uuid4()
    )


def test_repository_becomes_a_record():
    body = {
        "id": 42,
        "html_url": "https://github.com/demo/repo",
        "updated_at": "2026-12-01T09:00:00Z",
    }
    client = FakeClient(replies={"/repos/demo/repo": (body, None)})
    record = make_collector(client).repository()

    assert record.key == ("demo", "github_repository", "42")
    assert record.payload == body


def test_commit_includes_every_page_of_files():
    client = FakeClient(
        lists={"/repos/demo/repo/commits": [{"sha": "aaa"}]},
        replies={
            "/repos/demo/repo/commits/aaa": (commit("aaa", "one.py"), "page-2"),
            "page-2": (commit("aaa", "two.py"), None),
        },
    )
    [record] = make_collector(client).commits()

    assert record.source_type is SourceType.COMMIT
    assert record.source_url.endswith("/commit/aaa")
    assert [f["filename"] for f in record.payload["files"]] == ["one.py", "two.py"]


def test_known_commits_are_not_downloaded_again():
    client = FakeClient(
        lists={"/repos/demo/repo/commits": [{"sha": "new"}, {"sha": "old"}]},
        replies={"/repos/demo/repo/commits/new": (commit("new"), None)},
    )
    records = list(make_collector(client).commits(known={"old"}))

    assert [record.source_id for record in records] == ["new"]
    assert "/repos/demo/repo/commits/old" not in client.requested


def test_issue_includes_its_comments():
    issue = item(7, comments=1)
    client = FakeClient(
        lists={
            "/repos/demo/repo/issues": [issue],
            "/repos/demo/repo/issues/7/comments": [{"body": "Seen on 3 orders"}],
        }
    )
    [record] = make_collector(client).issues_and_pull_requests()

    assert record.key == ("demo", "github_issue", "7")
    assert record.payload == {
        "issue": issue,
        "comments": [{"body": "Seen on 3 orders"}],
    }


def test_pull_request_includes_reviews_commits_and_files():
    pull = "/repos/demo/repo/pulls/8"
    client = FakeClient(
        lists={
            "/repos/demo/repo/issues": [item(8, pull_request={})],
            f"{pull}/reviews": [{"state": "APPROVED"}],
            f"{pull}/comments": [],
            f"{pull}/commits": [{"sha": "aaa"}],
            f"{pull}/files": [{"filename": "one.py"}],
        },
        replies={pull: (item(8, title="REQ-024"), None)},
    )
    [record] = make_collector(client).issues_and_pull_requests()

    assert record.key == ("demo", "github_pull_request", "8")
    assert record.payload["pull_request"]["title"] == "REQ-024"
    assert record.payload["reviews"] == [{"state": "APPROVED"}]
    assert record.payload["commits"] == [{"sha": "aaa"}]
    assert record.payload["comments"] == []


def test_since_is_sent_to_github_in_utc():
    path = "/repos/demo/repo/issues"
    client = FakeClient(lists={path: []})
    india = timezone(timedelta(hours=5, minutes=30))
    since = datetime(2026, 12, 30, 10, 0, tzinfo=india)

    assert list(make_collector(client).issues_and_pull_requests(since)) == []
    assert client.params[path]["since"] == "2026-12-30T04:30:00Z"
    assert client.params[path]["state"] == "all"


@pytest.mark.parametrize("name", ["repo", "demo/repo/extra", "demo/../repo", ""])
def test_invalid_repository_name_is_rejected(name):
    with pytest.raises(ValueError, match="owner/name"):
        make_collector(FakeClient(), repository=name)
