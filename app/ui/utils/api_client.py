"""API client for DevContinuity AI."""

import requests
from typing import Any, Optional


class DevContinuityAPI:
    """Client for calling DevContinuity AI API endpoints."""

    def __init__(self, base_url: str, project_id: str):
        """Initialize API client with base URL and project context.

        Args:
            base_url: Base URL for API (e.g., http://localhost:8000)
            project_id: Current project ID
        """
        self.base_url = base_url
        self.project_id = project_id
        self.timeout = 10

    def _get(self, endpoint: str, params: Optional[dict] = None) -> Any:
        """Make a GET request to the API."""
        url = f"{self.base_url}{endpoint}"
        try:
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            raise Exception("API request timed out")
        except requests.exceptions.ConnectionError:
            raise Exception("Cannot connect to API. Is the server running?")
        except requests.exceptions.HTTPError as e:
            raise Exception(f"API error: {response.status_code}")

    def _post(self, endpoint: str, data: Optional[dict] = None) -> Any:
        """Make a POST request to the API."""
        url = f"{self.base_url}{endpoint}"
        try:
            response = requests.post(url, json=data, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            raise Exception("API request timed out")
        except requests.exceptions.ConnectionError:
            raise Exception("Cannot connect to API")
        except requests.exceptions.HTTPError:
            raise Exception(f"API error: {response.status_code}")

    # Project endpoints
    def get_projects(self) -> list:
        """List all available projects."""
        return self._get("/api/projects")

    def get_project_info(self) -> dict:
        """Get current project details."""
        return self._get(f"/api/projects/{self.project_id}")

    def get_project_health(self) -> dict:
        """Get project health status."""
        return self._get(f"/api/projects/{self.project_id}/health")

    # Requirements endpoints
    def get_requirements(self, status: Optional[str] = None) -> list:
        """Get requirements for the project."""
        params = {"status": status} if status else None
        return self._get(
            f"/api/projects/{self.project_id}/requirements",
            params=params,
        )

    def get_requirement_trace(self, requirement_id: str) -> dict:
        """Get trace for a requirement (linked items and evidence)."""
        return self._get(
            f"/api/projects/{self.project_id}/requirements/{requirement_id}/trace"
        )

    def get_requirement_suggestions(self, requirement_id: str) -> list:
        """Get suggested links for a requirement."""
        return self._get(
            f"/api/projects/{self.project_id}/requirements/{requirement_id}/suggestions"
        )

    # Coverage endpoints
    def get_coverage(self) -> list:
        """Get coverage analysis for all requirements."""
        return self._get(f"/api/projects/{self.project_id}/coverage")

    # Review endpoints
    def post_review(self, requirement_id: str, decision: str, comment: Optional[str] = None) -> dict:
        """Record a review for a requirement."""
        return self._post(
            f"/api/projects/{self.project_id}/requirements/{requirement_id}/reviews",
            {
                "decision": decision,
                "comment": comment,
            },
        )

    # Link verification endpoints
    def put_link_verification(
        self, relationship_id: int, decision: str
    ) -> dict:
        """Verify or reject a link."""
        return self._post(
            f"/api/projects/{self.project_id}/links/{relationship_id}/verification",
            {"verification_status": decision},
        )

    # Run/Sync endpoints
    def get_runs(self) -> list:
        """Get import runs for the project."""
        return self._get(f"/api/projects/{self.project_id}/runs")

    # Health check
    def health_check(self) -> bool:
        """Check if API is available."""
        try:
            self._get("/health/ready")
            return True
        except:
            return False
