"""Top navigation bar component."""

import streamlit as st
from datetime import datetime
from app.ui.utils.state_management import (
    get_selected_project,
    set_selected_project,
    get_api_client,
)
from app.ui.utils.formatters import format_relative_time
from app.ui.styles import colors


def render_top_nav(available_projects: list) -> None:
    """Render the top navigation bar."""
    col1, col2, col3, col4 = st.columns([2, 2, 1, 1])

    with col1:
        st.markdown("### DevContinuity AI")

    with col2:
        # Global search (placeholder for now)
        search = st.text_input(
            "Search",
            placeholder="Search requirements, commits...",
            label_visibility="collapsed",
            key="global_search",
        )

    with col3:
        # Notifications (placeholder)
        if st.button("🔔 Sync Status", help="View synchronization status"):
            st.info("✅ Last synced: a few moments ago")

    with col4:
        # User profile (placeholder)
        if st.button("👤 User"):
            st.info("Logged in as: Developer")

    st.divider()


def render_project_context(project_info: dict) -> None:
    """Render current project context under top nav."""
    col1, col2, col3 = st.columns([3, 1, 1])

    with col1:
        if project_info:
            st.caption(
                f"**Project:** {project_info.get('name', 'Unknown')} "
                f"(*{project_info.get('project_id', 'N/A')}*)"
            )

    with col2:
        last_sync = project_info.get("last_sync")
        if last_sync:
            st.caption(f"Last synced: {format_relative_time(last_sync)}")

    with col3:
        if st.button("🔄 Refresh", key="refresh_project_data"):
            st.rerun()
