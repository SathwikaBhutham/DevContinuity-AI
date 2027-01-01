"""Input validation for DevContinuity AI UI."""

import re


def validate_project_id(project_id: str) -> bool:
    """Validate a project ID format."""
    if not project_id or not isinstance(project_id, str):
        return False
    # Project IDs should be lowercase alphanumeric with hyphens
    return bool(re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", project_id))


def validate_requirement_id(requirement_id: str) -> bool:
    """Validate a requirement ID format."""
    if not requirement_id or not isinstance(requirement_id, str):
        return False
    # Requirement IDs are typically REQ-### or similar
    return bool(re.match(r"^[A-Z]+-\d+$", requirement_id))


def sanitize_string(s: str, max_length: int = 1000) -> str:
    """Sanitize a string for safe display."""
    if not isinstance(s, str):
        return str(s)
    # Remove excessive whitespace and truncate
    return " ".join(s.split())[: max_length]


def is_valid_url(url: str) -> bool:
    """Check if a string is a valid URL."""
    url_pattern = re.compile(
        r"^https?://"  # http:// or https://
        r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"  # domain
        r"localhost|"  # localhost
        r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"  # IP
        r"(?::\d+)?"  # optional port
        r"(?:/?|[/?]\S+)$",
        re.IGNORECASE,
    )
    return bool(url_pattern.match(url))
