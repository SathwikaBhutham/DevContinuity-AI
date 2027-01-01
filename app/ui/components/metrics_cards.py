"""Metric card components."""

import streamlit as st
from app.ui.styles import colors
from app.ui.utils.formatters import format_number


def render_metric_card(
    label: str,
    value: int | str,
    description: str = "",
    icon: str = "📊",
    status: str = "info",
) -> None:
    """Render a single metric card.

    Args:
        label: Card title
        value: Main metric value
        description: Supporting text
        icon: Emoji icon
        status: Status (found, incomplete, missing, info, pending)
    """
    # Get color based on status
    status_color = colors.get_status_color(status)

    with st.container(border=True):
        col1, col2 = st.columns([1, 3])

        with col1:
            st.markdown(f"# {icon}")

        with col2:
            st.markdown(f"**{label}**")
            if isinstance(value, int):
                st.markdown(f"# {format_number(value)}")
            else:
                st.markdown(f"# {value}")

        if description:
            st.caption(description)


def render_metrics_row(metrics: list[dict], cols: int = 5) -> None:
    """Render multiple metric cards in a row.

    Args:
        metrics: List of metric dicts with keys: label, value, description, icon, status
        cols: Number of columns
    """
    columns = st.columns(cols)

    for i, metric in enumerate(metrics):
        with columns[i % cols]:
            render_metric_card(
                label=metric.get("label", "Metric"),
                value=metric.get("value", 0),
                description=metric.get("description", ""),
                icon=metric.get("icon", "📊"),
                status=metric.get("status", "info"),
            )
