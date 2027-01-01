"""Status badge components."""

from app.ui.styles import colors
from app.ui.utils.formatters import format_status_badge


def render_status_badge(status: str) -> str:
    """Get styled status badge text.

    Args:
        status: Status value (found, missing, verified, etc.)

    Returns:
        Formatted badge string with emoji
    """
    return format_status_badge(status)


def get_status_indicator(status: str) -> str:
    """Get a simple status indicator emoji.

    Args:
        status: Status value

    Returns:
        Emoji indicator
    """
    indicators = {
        "found": "✅",
        "verified": "✅",
        "complete": "✅",
        "met": "✅",
        "passed": "✅",

        "incomplete": "⚠️",
        "warning": "⚠️",
        "needs_review": "⚠️",

        "missing": "❌",
        "failed": "❌",
        "rejected": "❌",
        "not_met": "❌",

        "unverified": "⏳",
        "pending": "⏳",
        "not_started": "⏳",

        "info": "ℹ️",
        "suggested": "💡",
    }
    return indicators.get(status.lower(), "•")
