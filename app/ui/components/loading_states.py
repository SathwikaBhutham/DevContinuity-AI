"""Loading state components."""

import streamlit as st


def render_loading_spinner(message: str = "Loading...") -> None:
    """Render a loading spinner with message.

    Args:
        message: Loading message text
    """
    with st.spinner(message):
        st.empty()


def render_skeleton_cards(count: int = 3, cols: int = 3) -> None:
    """Render placeholder skeleton cards while loading.

    Args:
        count: Number of skeleton cards
        cols: Number of columns
    """
    columns = st.columns(cols)

    for i in range(count):
        with columns[i % cols]:
            with st.container(border=True):
                st.markdown("█" * 20)
                st.markdown("█" * 15)
                st.markdown("█" * 10)


def render_loading_table(rows: int = 5, cols: int = 5) -> None:
    """Render placeholder skeleton table while loading.

    Args:
        rows: Number of rows
        cols: Number of columns
    """
    # Header
    header_cols = st.columns(cols)
    for col in header_cols:
        with col:
            st.markdown("█" * 12)

    st.divider()

    # Rows
    for _ in range(rows):
        row_cols = st.columns(cols)
        for col in row_cols:
            with col:
                st.markdown("█" * 15)
