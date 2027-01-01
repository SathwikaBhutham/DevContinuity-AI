"""Formatting utilities for DevContinuity AI UI."""

from datetime import datetime, date
from typing import Union


def format_date(d: Union[str, date]) -> str:
    """Format a date as a readable string."""
    if isinstance(d, str):
        try:
            d = datetime.fromisoformat(d).date()
        except (ValueError, TypeError):
            return str(d)

    if isinstance(d, date):
        return d.strftime("%Y-%m-%d")
    return str(d)


def format_datetime(dt: Union[str, datetime]) -> str:
    """Format a datetime as a readable string."""
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            return str(dt)

    if isinstance(dt, datetime):
        return dt.strftime("%Y-%m-%d %H:%M")
    return str(dt)


def format_relative_time(dt: Union[str, datetime]) -> str:
    """Format a datetime as relative time (e.g., '2 hours ago')."""
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            return str(dt)

    if not isinstance(dt, datetime):
        return str(dt)

    now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()
    diff = now - dt

    seconds = int(diff.total_seconds())

    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes}m ago"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours}h ago"
    elif seconds < 604800:
        days = seconds // 86400
        return f"{days}d ago"
    else:
        weeks = seconds // 604800
        return f"{weeks}w ago"


def format_number(n: Union[int, float]) -> str:
    """Format a number with thousands separators."""
    if isinstance(n, float):
        return f"{n:.1f}"
    return f"{n:,}"


def format_percentage(value: float, decimals: int = 0) -> str:
    """Format a number as a percentage."""
    return f"{value:.{decimals}f}%"


def format_status_badge(status: str) -> str:
    """Format a status as a badge text (with emoji)."""
    badges = {
        "found": "✅ Found",
        "incomplete": "⚠️ Incomplete",
        "missing": "❌ Missing",
        "verified": "✓ Verified",
        "unverified": "⏳ Unverified",
        "rejected": "✗ Rejected",
        "met": "✅ Met",
        "not_met": "❌ Not Met",
        "completed": "✅ Completed",
        "not_completed": "⏳ Pending",
        "in_progress": "🔄 In Progress",
        "not_started": "⏸️ Not Started",
    }
    return badges.get(status.lower(), status)


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text to a maximum length with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."
