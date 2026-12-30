"""HTTP client for the GitHub REST API."""

import logging
import random
import time
from collections.abc import Callable, Iterator, Mapping
from typing import Any, Self

import requests

logger = logging.getLogger(__name__)

API_URL = "https://api.github.com"
TIMEOUT = (5, 30)
TEMPORARY_ERRORS = frozenset({500, 502, 503, 504})


class GitHubError(RuntimeError):
    """A GitHub request could not be completed."""


class GitHubAuthError(GitHubError):
    """The token is missing, invalid or lacks permission."""


class GitHubNotFoundError(GitHubError):
    """The resource does not exist, or the token cannot see it."""


class GitHubRateLimitError(GitHubError):
    """The required wait is longer than allowed."""


class GitHubClient:
    """Read-only client with pagination, retries and rate-limit handling."""

    def __init__(
        self,
        token: str | None,
        *,
        max_attempts: int = 5,
        max_wait: float = 900,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not token:
            raise GitHubAuthError("GITHUB_TOKEN is missing. Add it to your .env file.")
        self._max_attempts = max_attempts
        self._max_wait = max_wait
        self._sleep = sleep
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "devcontinuity-ai",
            }
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._session.close()

    def get(
        self, path: str, params: Mapping[str, Any] | None = None
    ) -> requests.Response:
        """Send one GET request, retrying temporary failures."""
        url = path if path.startswith("https://") else f"{API_URL}{path}"
        if not url.startswith(f"{API_URL}/"):
            raise GitHubError("Refusing to send the token to another server.")

        reason = ""
        for attempt in range(1, self._max_attempts + 1):
            try:
                response = self._session.get(url, params=params, timeout=TIMEOUT)
            except (requests.ConnectionError, requests.Timeout) as error:
                reason = type(error).__name__
                delay = _backoff(attempt)
            else:
                if response.ok:
                    return response
                delay = self._delay_or_raise(response, attempt)
                reason = f"HTTP {response.status_code}"

            if attempt < self._max_attempts:
                logger.warning(
                    "GitHub request failed (%s), attempt %d of %d, waiting %.1f s",
                    reason, attempt, self._max_attempts, delay,
                )
                self._sleep(delay)

        raise GitHubError(f"Gave up after {self._max_attempts} attempts: {reason}")

    def paginate(
        self, path: str, params: Mapping[str, Any] | None = None
    ) -> Iterator[dict[str, Any]]:
        """Yield every item from every page of a list endpoint."""
        url: str | None = path
        query: dict[str, Any] | None = {"per_page": 100, **(params or {})}
        while url:
            response = self.get(url, query)
            items = response.json()
            if not isinstance(items, list):
                raise GitHubError("Expected a list from this endpoint.")
            yield from items
            url = response.links.get("next", {}).get("url")
            query = None

    def _delay_or_raise(self, response: requests.Response, attempt: int) -> float:
        """Return seconds to wait, or raise if retrying cannot help."""
        status = response.status_code
        if status == 401:
            raise GitHubAuthError("GitHub rejected the token (HTTP 401).")
        if status == 404:
            raise GitHubNotFoundError("Not found, or the token has no access.")
        if status in (403, 429):
            delay = _rate_limit_delay(response, attempt)
            if delay is None:
                raise GitHubAuthError("The token lacks permission (HTTP 403).")
            if delay > self._max_wait:
                raise GitHubRateLimitError(f"Rate limited for {delay:.0f} seconds.")
            return delay
        if status in TEMPORARY_ERRORS:
            return _backoff(attempt)
        raise GitHubError(f"Unexpected response from GitHub (HTTP {status}).")


def _backoff(attempt: int) -> float:
    """Return a random wait whose upper limit doubles each attempt."""
    return random.uniform(0.5, min(60, 2**attempt))


def _rate_limit_delay(response: requests.Response, attempt: int) -> float | None:
    """Return the wait GitHub asks for, or None if this is not a rate limit."""
    headers = response.headers
    if headers.get("Retry-After", "").isdigit():
        return float(headers["Retry-After"])
    if headers.get("X-RateLimit-Remaining") == "0":
        reset_at = int(headers.get("X-RateLimit-Reset", "0"))
        return max(reset_at - time.time(), 0) + 1
    if response.status_code == 429 or "rate limit" in response.text.lower():
        return 60.0 * 2 ** (attempt - 1)
    return None
