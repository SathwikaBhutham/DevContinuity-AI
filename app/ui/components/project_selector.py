"""Project selector component."""

import streamlit as st
from typing import Optional
from app.ui.utils.state_management import (
    get_selected_project,
    set_selected_project,
    get_api_client,
)


def render_project_selector(available_projects: list) -> Optional[str]:
    """Render project selector dropdown.

    Args:
        available_projects: List of available project dicts with 'project_id' and 'name'

    Returns:
        Selected project_id
    """
    current = get_selected_project()

    # Format options
    if available_projects:
        options = {
            p.get("project_id", p) or p: f"{p.get('name', p.get('project_id', 'Unknown'))} ({p.get('project_id', 'N/A')})"
            for p in available_projects
        }

        selected = st.selectbox(
            "Select Project",
            options=list(options.keys()),
            format_func=lambda x: options[x],
            index=list(options.keys()).index(current) if current in options else 0,
            key="project_selector",
        )
    else:
        # Fallback to text input if no projects available
        selected = st.text_input(
            "Project ID",
            value=current,
            key="project_selector_fallback",
        )

    # Update session state when selection changes
    if selected != current:
        set_selected_project(selected)
        st.rerun()

    return selected


def fetch_available_projects() -> list:
    """Fetch list of available projects from API.

    Returns:
        List of project dicts, or empty list if API fails
    """
    try:
        # Use a temporary API client to fetch projects (project_id doesn't matter for this call)
        api = get_api_client()
        projects = api.get_projects()
        return projects if isinstance(projects, list) else []
    except Exception as e:
        st.warning(f"Could not load projects: {str(e)}")
        return []
