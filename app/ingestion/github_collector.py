"""Collect GitHub data as standard raw records."""

import re
from collections.abc import Container, Iterator
from datetime import UTC, datetime
from uuid import UUID

from app.ingestion.github_client import GitHubClient
from app.ingestion.records import Payload, RawRecord, SourceType

REPOSITORY_NAME = re.compile(r"[\w.-]+/[\w.-]+")


class GitHubCollector:
    """Turn one repository's GitHub data into raw records."""

    def __init__(
        self,
        client: GitHubClient,
        *,
        project_id: str,
        repository: str,
        run_id: UUID,
    ) -> None:
        if not REPOSITORY_NAME.fullmatch(repository):
            raise ValueError("Repository must look like 'owner/name'.")
        self._client = client
        self._project_id = project_id
        self._base = f"/repos/{repository}"
        self._run_id = run_id

    def repository(self) -> RawRecord:
        """Collect the repository's own details."""
        data = self._client.get(self._base).json()
        data.pop("temp_clone_token", None)  # A credential: never store it.
        return self._record(
            SourceType.REPOSITORY,
            source_id=str(data["id"]),
            source_url=data["html_url"],
            updated_at=data["updated_at"],
            payload=data,
        )

    def commits(self, known: Container[str] = ()) -> Iterator[RawRecord]:
        """Collect default-branch commits that are not already known."""
        for item in self._client.paginate(f"{self._base}/commits"):
            sha = item["sha"]
            if sha in known:
                continue
            data = self._commit_with_files(sha)
            yield self._record(
                SourceType.COMMIT,
                source_id=sha,
                source_url=data["html_url"],
                updated_at=data["commit"]["committer"]["date"],
                payload=data,
            )

    def issues_and_pull_requests(
        self, since: datetime | None = None
    ) -> Iterator[RawRecord]:
        """Collect issues and pull requests changed since a given time."""
        params = {"state": "all", "sort": "created", "direction": "asc"}
        if since:
            params["since"] = since.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        for item in self._client.paginate(f"{self._base}/issues", params):
            if "pull_request" in item:
                yield self._pull_request(item)
            else:
                yield self._issue(item)

    def _issue(self, item: Payload) -> RawRecord:
        return self._record(
            SourceType.ISSUE,
            source_id=str(item["number"]),
            source_url=item["html_url"],
            updated_at=item["updated_at"],
            payload={"issue": item, "comments": self._comments(item)},
        )

    def _pull_request(self, item: Payload) -> RawRecord:
        url = f"{self._base}/pulls/{item['number']}"
        details = self._client.get(url).json()
        return self._record(
            SourceType.PULL_REQUEST,
            source_id=str(item["number"]),
            source_url=details["html_url"],
            updated_at=details["updated_at"],
            payload={
                "pull_request": details,
                "comments": self._comments(item),
                "reviews": self._list(f"{url}/reviews"),
                "review_comments": self._list(f"{url}/comments"),
                "commits": self._list(f"{url}/commits"),
                "files": self._list(f"{url}/files"),
            },
        )

    def _comments(self, item: Payload) -> list[Payload]:
        """Return the conversation, skipping the request if there is none."""
        if not item["comments"]:
            return []
        return self._list(f"{self._base}/issues/{item['number']}/comments")

    def _list(self, path: str) -> list[Payload]:
        return list(self._client.paginate(path))

    def _commit_with_files(self, sha: str) -> Payload:
        """Return one commit with every page of its changed files."""
        response = self._client.get(f"{self._base}/commits/{sha}")
        data = response.json()
        while next_page := response.links.get("next"):
            response = self._client.get(next_page["url"])
            data["files"].extend(response.json()["files"])
        return data

    def _record(
        self,
        source_type: SourceType,
        *,
        source_id: str,
        source_url: str,
        updated_at: str,
        payload: Payload,
    ) -> RawRecord:
        return RawRecord.create(
            project_id=self._project_id,
            source_type=source_type,
            source_id=source_id,
            source_url=source_url,
            source_updated_at=updated_at,
            run_id=self._run_id,
            payload=payload,
        )
