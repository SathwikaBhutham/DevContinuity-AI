"""Color palette for DevContinuity AI."""

# Primary Status Colors
COLOR_SUCCESS = "#10b981"  # Green - Verified, Complete, Passed
COLOR_WARNING = "#f59e0b"  # Amber - Needs Review, Incomplete, Warning
COLOR_ERROR = "#ef4444"    # Red - Missing, Failed, Blocked
COLOR_INFO = "#3b82f6"     # Blue - Informational, Suggested, Action
COLOR_PENDING = "#6b7280"  # Grey - Pending, Unavailable, Disabled

# Neutral Colors
COLOR_BACKGROUND = "#f3f4f6"  # Light grey background
COLOR_SURFACE = "#ffffff"     # White content surfaces
COLOR_BORDER = "#e5e7eb"      # Light grey borders
COLOR_TEXT_PRIMARY = "#1f2937"  # Dark grey text
COLOR_TEXT_SECONDARY = "#6b7280"  # Medium grey text
COLOR_TEXT_MUTED = "#9ca3af"   # Light grey text

# Semantic Colors
COLOR_VERIFIED = COLOR_SUCCESS
COLOR_UNVERIFIED = COLOR_PENDING
COLOR_REJECTED = COLOR_ERROR
COLOR_SUGGESTED = COLOR_INFO
COLOR_NOT_STARTED = COLOR_PENDING
COLOR_IN_PROGRESS = COLOR_INFO
COLOR_INCOMPLETE = COLOR_WARNING

# Shades (for hover states, etc.)
COLOR_SUCCESS_LIGHT = "#d1fae5"
COLOR_WARNING_LIGHT = "#fef3c7"
COLOR_ERROR_LIGHT = "#fee2e2"
COLOR_INFO_LIGHT = "#dbeafe"

COLOR_SUCCESS_DARK = "#059669"
COLOR_WARNING_DARK = "#d97706"
COLOR_ERROR_DARK = "#dc2626"
COLOR_INFO_DARK = "#1d4ed8"

# Functional Colors
COLOR_LINK = COLOR_INFO
COLOR_HOVER_BG = COLOR_BACKGROUND
COLOR_DISABLED = COLOR_PENDING
COLOR_FOCUS_RING = COLOR_INFO


def get_status_color(status: str) -> str:
    """Get color for a given status."""
    status_lower = status.lower()

    if status_lower in ["found", "verified", "complete", "completed", "met", "passed"]:
        return COLOR_SUCCESS
    elif status_lower in ["incomplete", "warning", "needs_review", "needs review"]:
        return COLOR_WARNING
    elif status_lower in ["missing", "failed", "rejected", "blocked", "not_met"]:
        return COLOR_ERROR
    elif status_lower in ["suggested", "info", "informational"]:
        return COLOR_INFO
    else:
        return COLOR_PENDING
