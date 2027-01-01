"""Main DevContinuity AI Streamlit application with professional layout."""

import streamlit as st
from app.ui.components.sidebar import render_sidebar
from app.ui.components.top_nav import render_top_nav, render_project_context
from app.ui.components.project_selector import (
    render_project_selector,
    fetch_available_projects,
)
from app.ui.utils.state_management import (
    init_session_state,
    get_selected_project,
    get_api_client,
)
from app.ui.components.error_states import render_connection_error


# Page configuration
st.set_page_config(
    page_title="DevContinuity AI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state
init_session_state()


def main() -> None:
    """Main application entry point."""

    # Sidebar navigation
    current_page = render_sidebar()

    # Top navigation
    render_top_nav([])

    # Project selector and context
    available_projects = fetch_available_projects()
    selected_project = render_project_selector(available_projects)

    # Get current API client and project info
    try:
        api = get_api_client()

        # Check API connection
        if not api.health_check():
            render_connection_error()
            return

        # Get project info
        try:
            project_info = api.get_project_info()
            render_project_context(project_info)
        except:
            st.warning("Could not load project information")
            project_info = None

    except Exception as e:
        render_connection_error()
        return

    st.divider()

    # Route to appropriate page based on selected page
    if current_page == "overview":
        _show_overview_page()
    elif current_page == "requirement_traceability":
        _show_requirement_traceability_page()
    elif current_page == "code_change":
        _show_code_change_page()
    elif current_page == "duplicate_work":
        _show_duplicate_work_page()
    elif current_page == "knowledge_continuity":
        _show_knowledge_continuity_page()
    elif current_page == "ai_assistant":
        _show_ai_assistant_page()
    elif current_page == "documents":
        _show_documents_page()
    elif current_page == "activity":
        _show_activity_page()
    elif current_page == "settings":
        _show_settings_page()
    else:
        _show_overview_page()


def _show_overview_page() -> None:
    """Show Overview Dashboard (placeholder)."""
    st.title("📈 Overview Dashboard")
    st.info(
        "The Overview Dashboard will show project-level metrics, "
        "requirement coverage, test coverage, knowledge gaps, "
        "unresolved issues and recent engineering activities. "
        "Coming in Phase 2."
    )


def _show_requirement_traceability_page() -> None:
    """Show Requirement Traceability Navigator (coming next)."""
    st.title("🔗 Requirement Traceability Navigator")
    st.info(
        "The Requirement Traceability Navigator will show requirement discovery, "
        "implementation evidence, test evidence, acceptance criteria, "
        "technical decisions, missing evidence and requirement history. "
        "This page is being redesigned with professional SaaS UI. "
        "Coming in Phase 2."
    )


def _show_code_change_page() -> None:
    """Show Code Change Intelligence (placeholder)."""
    st.title("📝 Code Change Intelligence")
    st.info(
        "The Code Change Intelligence module will show commits, PRs, "
        "changed files, requirement relationships, technical decisions "
        "and change explanations. Coming in Module 6."
    )


def _show_duplicate_work_page() -> None:
    """Show Duplicate Work Intelligence (placeholder)."""
    st.title("🔄 Duplicate Work Intelligence")
    st.info(
        "The Duplicate Work Intelligence module will provide search, "
        "historical solutions, similar bugs, related commits and "
        "relevant documents. Coming in Module 7."
    )


def _show_knowledge_continuity_page() -> None:
    """Show Knowledge Continuity (placeholder)."""
    st.title("📚 Knowledge Continuity")
    st.info(
        "The Knowledge Continuity module will show developer contributions, "
        "project modules, unresolved issues, technical decisions, "
        "pending tasks and documentation gaps. Coming in Module 8."
    )


def _show_ai_assistant_page() -> None:
    """Show AI Project Assistant (placeholder)."""
    st.title("🤖 AI Project Assistant")
    st.info(
        "The AI Project Assistant will provide project-aware conversations, "
        "suggested questions, evidence citations and grounded answers. "
        "Coming in Module 9."
    )


def _show_documents_page() -> None:
    """Show Documents & Knowledge (placeholder)."""
    st.title("📄 Documents & Knowledge")
    st.info(
        "The Documents & Knowledge section will support document upload, "
        "categorization, metadata, search and knowledge retrieval."
    )


def _show_activity_page() -> None:
    """Show Activity & Sync History (placeholder)."""
    st.title("⏱️ Activity & Sync History")
    st.info(
        "The Activity & Sync History will show ingestion history, "
        "GitHub sync status, processing status, failures and API health."
    )


def _show_settings_page() -> None:
    """Show Settings (placeholder)."""
    st.title("⚙️ Settings")
    st.info(
        "The Settings page will provide project configuration, "
        "repository connections and account settings."
    )


if __name__ == "__main__":
    main()
