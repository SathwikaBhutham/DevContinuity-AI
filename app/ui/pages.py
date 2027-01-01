"""Shared UI components for the Streamlit app."""

import streamlit as st
from typing import Any


def metric_card(label: str, value: str | int, description: str = "") -> None:
    """Display a metric card."""
    col1, col2 = st.columns([2, 3])
    with col1:
        st.metric(label, value)
    if description:
        with col2:
            st.caption(description)


def status_badge(status: str) -> str:
    """Return an emoji badge for a status."""
    badges = {
        "found": "✅",
        "incomplete": "⚠️",
        "missing": "❌",
        "verified": "✓ Verified",
        "unverified": "⏳ Unverified",
        "rejected": "✗ Rejected",
        "met": "✅ Met",
        "not_met": "❌ Not Met",
        "completed": "✅ Complete",
        "not_completed": "⏳ Incomplete",
    }
    return badges.get(status, status)


def coverage_icon(indicator_status: str) -> str:
    """Icon for a coverage indicator."""
    if indicator_status == "found":
        return "✅"
    elif indicator_status == "incomplete":
        return "⚠️"
    else:
        return "❌"
