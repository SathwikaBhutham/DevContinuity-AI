"""Session state management for DevContinuity AI UI."""

import streamlit as st
from app.ui.utils.api_client import DevContinuityAPI


def init_session_state() -> None:
    """Initialize session state variables."""
    if "selected_project_id" not in st.session_state:
        st.session_state.selected_project_id = "customer-analytics"

    if "api_base_url" not in st.session_state:
        st.session_state.api_base_url = "http://localhost:8000"

    if "current_page" not in st.session_state:
        st.session_state.current_page = "overview"

    if "available_projects" not in st.session_state:
        st.session_state.available_projects = []

    if "api_client" not in st.session_state:
        st.session_state.api_client = None


def get_selected_project() -> str:
    """Get the currently selected project ID."""
    init_session_state()
    return st.session_state.selected_project_id


def set_selected_project(project_id: str) -> None:
    """Set the selected project ID."""
    init_session_state()
    st.session_state.selected_project_id = project_id
    # Reset API client when project changes
    st.session_state.api_client = None


def get_api_client() -> DevContinuityAPI:
    """Get or create the API client for the current project."""
    init_session_state()

    # Create new client if needed or if project changed
    if (
        st.session_state.api_client is None
        or st.session_state.api_client.project_id != st.session_state.selected_project_id
    ):
        st.session_state.api_client = DevContinuityAPI(
            st.session_state.api_base_url,
            st.session_state.selected_project_id,
        )

    return st.session_state.api_client


def get_api_base_url() -> str:
    """Get the API base URL."""
    init_session_state()
    return st.session_state.api_base_url


def set_api_base_url(url: str) -> None:
    """Set the API base URL."""
    init_session_state()
    st.session_state.api_base_url = url
    # Reset API client when URL changes
    st.session_state.api_client = None


def get_available_projects() -> list:
    """Get the list of available projects."""
    init_session_state()
    return st.session_state.available_projects


def set_available_projects(projects: list) -> None:
    """Set the list of available projects."""
    init_session_state()
    st.session_state.available_projects = projects
