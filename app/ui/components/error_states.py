"""Error state components."""

import streamlit as st


def render_error_state(
    title: str = "Something went wrong",
    message: str = "An error occurred while loading data.",
    suggestion: str = "",
) -> None:
    """Render an error state.

    Args:
        title: Error title
        message: Error message
        suggestion: Suggested action
    """
    st.error(f"**{title}**\n\n{message}")

    if suggestion:
        st.info(f"**Suggestion:** {suggestion}")


def render_connection_error() -> None:
    """Render API connection error."""
    render_error_state(
        title="Cannot connect to API",
        message="The application cannot reach the backend API. "
                "Make sure the server is running.",
        suggestion="Start the API with:\n"
                  "`uvicorn app.api.main:app --reload`",
    )


def render_project_not_found(project_id: str) -> None:
    """Render project not found error."""
    render_error_state(
        title="Project not found",
        message=f"The project '{project_id}' was not found in the database.",
        suggestion="Select a different project or check the project ID.",
    )


def render_data_error(resource: str = "data") -> None:
    """Render generic data loading error."""
    render_error_state(
        title=f"Could not load {resource}",
        message=f"An error occurred while fetching {resource}.",
        suggestion="Try refreshing the page or selecting a different project.",
    )
