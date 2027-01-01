"""Empty state components."""

import streamlit as st


def render_empty_state(
    title: str = "No data available",
    description: str = "There is nothing to display here.",
    icon: str = "📭",
    suggestion: str = "",
) -> None:
    """Render an empty state message.

    Args:
        title: Empty state title
        description: Explanation message
        icon: Emoji icon
        suggestion: Suggested action
    """
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown(f"# {icon}")
        st.markdown(f"**{title}**")
        st.write(description)

        if suggestion:
            st.info(suggestion)


def render_no_results(search_term: str = "") -> None:
    """Render no search results state."""
    render_empty_state(
        title="No results found",
        description=f"No items match {f'"{search_term}"' if search_term else 'your search criteria'}.",
        icon="🔍",
        suggestion="Try adjusting your search or filters.",
    )


def render_no_data(item_type: str = "data") -> None:
    """Render no data available state."""
    render_empty_state(
        title=f"No {item_type} yet",
        description=f"There is no {item_type} to display.",
        icon="📭",
    )
