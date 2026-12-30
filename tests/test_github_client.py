"""Unit tests for the GitHub client. No network access is needed."""

import json
import time

import pytest
import requests

from app.ingestion.github_client import (
    API_URL,
    GitHubAuthError,
    GitHubClient,
    GitHubError,
    GitHubNotFoundError,
    GitHubRateLimitError,
)


def reply(status=200, body=None, **headers):
    """Build a fake GitHub response."""
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps([] if body is None else body).encode()
    response.headers.update({k.replace("_", "-"): v for k, v in headers.items()})
    return response


@pytest.fixture
def github(monkeypatch):
    """Return a function that builds a client with scripted replies."""

    def build(*replies, **options):
        waits, calls, queue = [], [], list(replies)

        def fake_get(url, params=None, timeout=None):
            calls.append((url, params))
            result = queue.pop(0)
            if isinstance(result, Exception):
                raise result
            return result

        client = GitHubClient("dummy-token", sleep=waits.append, **options)
        monkeypatch.setattr(client._session, "get", fake_get)
        return client, waits, calls

    return build


def test_missing_token_is_rejected():
    with pytest.raises(GitHubAuthError, match="GITHUB_TOKEN"):
        GitHubClient(None)


def test_paginate_follows_next_links(github):
    next_url = f"{API_URL}/items?page=2"
    client, _, calls = github(
        reply(body=[{"id": 1}], Link=f'<{next_url}>; rel="next"'),
        reply(body=[{"id": 2}]),
    )

    assert list(client.paginate("/items")) == [{"id": 1}, {"id": 2}]
    assert calls == [(f"{API_URL}/items", {"per_page": 100}), (next_url, None)]


@pytest.mark.parametrize(
    "failure", [reply(502), requests.ConnectionError(), requests.Timeout()]
)
def test_temporary_failures_are_retried(github, failure):
    client, waits, _ = github(failure, reply())

    assert client.get("/items").ok
    assert len(waits) == 1


def test_gives_up_after_max_attempts(github):
    client, waits, _ = github(*[reply(503)] * 3, max_attempts=3)

    with pytest.raises(GitHubError, match="3 attempts"):
        client.get("/items")
    assert len(waits) == 2


def test_waits_as_long_as_github_asks(github):
    client, waits, _ = github(reply(429, Retry_After="7"), reply())

    client.get("/items")
    assert waits == [7.0]


def test_waits_until_rate_limit_resets(github):
    reset_at = str(int(time.time()) + 30)
    limited = reply(403, X_RateLimit_Remaining="0", X_RateLimit_Reset=reset_at)
    client, waits, _ = github(limited, reply())

    client.get("/items")
    assert 28 <= waits[0] <= 32


def test_long_rate_limit_raises_instead_of_hanging(github):
    client, waits, _ = github(reply(429, Retry_After="3600"))

    with pytest.raises(GitHubRateLimitError):
        client.get("/items")
    assert waits == []


@pytest.mark.parametrize(
    ("status", "error"),
    [(401, GitHubAuthError), (403, GitHubAuthError), (404, GitHubNotFoundError)],
)
def test_permanent_errors_are_not_retried(github, status, error):
    client, waits, _ = github(reply(status))

    with pytest.raises(error):
        client.get("/items")
    assert waits == []


def test_token_is_never_sent_to_another_server(github):
    client, _, calls = github()

    with pytest.raises(GitHubError, match="another server"):
        client.get("https://example.com/items")
    assert calls == []
