"""Sidebar navigation component."""

import streamlit as st
from app.ui.styles import colors, spacing


def render_sidebar() -> str:
    """Render the left sidebar navigation."""
    with st.sidebar:
        # Logo
        st.markdown("### 📊 DevContinuity AI")
        st.divider()

        # Current page selection (stores in session state)
        page = st.radio(
            "Navigation",
            options=[
                "overview",
                "requirement_traceability",
                "code_change",
                "duplicate_work",
                "knowledge_continuity",
                "ai_assistant",
                "documents",
                "activity",
                "settings",
            ],
            format_func=_format_page_name,
            key="current_page_radio",
        )

        st.session_state.current_page = page

        st.divider()

        # Footer
        st.caption("DevContinuity AI v0.5.0")
        st.caption(
            "Engineering Knowledge & Project Intelligence Platform"
        )

    return page


def _format_page_name(page: str) -> str:
    """Format page name for display."""
    page_names = {
        "overview": "📈 Overview Dashboard",
        "requirement_traceability": "🔗 Requirement Traceability",
        "code_change": "📝 Code Change Intelligence",
        "duplicate_work": "🔄 Duplicate Work Intelligence",
        "knowledge_continuity": "📚 Knowledge Continuity",
        "ai_assistant": "🤖 AI Project Assistant",
        "documents": "📄 Documents & Knowledge",
        "activity": "⏱️ Activity & Sync History",
        "settings": "⚙️ Settings",
    }
    return page_names.get(page, page.replace("_", " ").title())
