"""Professional theme and styling for DevContinuity AI."""

import streamlit as st


def apply_professional_theme() -> None:
    """Apply professional SaaS-style theme with custom CSS."""

    custom_css = """
    <style>
    /* Root variables */
    :root {
        --color-success: #10b981;
        --color-warning: #f59e0b;
        --color-error: #ef4444;
        --color-info: #3b82f6;
        --color-pending: #6b7280;
        --color-bg: #ffffff;
        --color-surface: #f3f4f6;
        --color-border: #e5e7eb;
        --color-text-primary: #1f2937;
        --color-text-secondary: #6b7280;
        --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        --radius-md: 8px;
    }

    /* Main background */
    .stApp {
        background-color: #ffffff !important;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #f9fafb !important;
        border-right: 1px solid #e5e7eb !important;
    }

    [data-testid="stSidebar"] > div > div {
        background-color: #f9fafb !important;
    }

    /* Main content area */
    .main {
        background-color: #ffffff !important;
    }

    /* Cards with borders */
    [data-testid="stContainer"] {
        background-color: #ffffff !important;
    }

    /* Professional cards */
    .stMetric {
        background-color: #ffffff !important;
        border: 1px solid #e5e7eb !important;
        border-radius: 8px !important;
        padding: 16px !important;
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05) !important;
    }

    /* Expander styling */
    .streamlit-expanderHeader {
        background-color: #f3f4f6 !important;
        border: 1px solid #e5e7eb !important;
        border-radius: 8px !important;
    }

    /* Tabs styling */
    [data-testid="stTabs"] button {
        color: #6b7280 !important;
        border-radius: 8px !important;
    }

    [data-testid="stTabs"] button[aria-selected="true"] {
        color: #10b981 !important;
        border-bottom: 2px solid #10b981 !important;
    }

    /* Input elements */
    input, textarea, select {
        background-color: #ffffff !important;
        border: 1px solid #e5e7eb !important;
        border-radius: 6px !important;
        color: #1f2937 !important;
    }

    input:focus, textarea:focus, select:focus {
        border-color: #10b981 !important;
        box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.1) !important;
    }

    /* Buttons */
    button {
        border-radius: 6px !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }

    button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1) !important;
    }

    /* Primary button (green) */
    .stButton > button {
        background-color: #10b981 !important;
        color: #ffffff !important;
        border: none !important;
    }

    .stButton > button:hover {
        background-color: #059669 !important;
    }

    /* Info boxes */
    .stInfo {
        background-color: #dbeafe !important;
        border: 1px solid #93c5fd !important;
        border-left: 4px solid #3b82f6 !important;
        border-radius: 6px !important;
    }

    /* Success boxes */
    .stSuccess {
        background-color: #d1fae5 !important;
        border: 1px solid #a7f3d0 !important;
        border-left: 4px solid #10b981 !important;
        border-radius: 6px !important;
    }

    /* Warning boxes */
    .stWarning {
        background-color: #fef3c7 !important;
        border: 1px solid #fde68a !important;
        border-left: 4px solid #f59e0b !important;
        border-radius: 6px !important;
    }

    /* Error boxes */
    .stError {
        background-color: #fee2e2 !important;
        border: 1px solid #fecaca !important;
        border-left: 4px solid #ef4444 !important;
        border-radius: 6px !important;
    }

    /* Header styling */
    h1 {
        color: #1f2937 !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em !important;
    }

    h2 {
        color: #1f2937 !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em !important;
    }

    h3 {
        color: #374151 !important;
        font-weight: 600 !important;
    }

    /* Text styling */
    p, span, label {
        color: #1f2937 !important;
        line-height: 1.5 !important;
    }

    /* Dataframe styling */
    [data-testid="stDataFrame"] {
        border: 1px solid #e5e7eb !important;
        border-radius: 8px !important;
        overflow: hidden !important;
    }

    /* Table header */
    [data-testid="stDataFrame"] thead {
        background-color: #f3f4f6 !important;
    }

    [data-testid="stDataFrame"] thead th {
        color: #1f2937 !important;
        font-weight: 600 !important;
        border-bottom: 1px solid #e5e7eb !important;
    }

    /* Table rows */
    [data-testid="stDataFrame"] tbody tr {
        border-bottom: 1px solid #e5e7eb !important;
    }

    [data-testid="stDataFrame"] tbody tr:hover {
        background-color: #f9fafb !important;
    }

    /* Divider */
    hr {
        border: none !important;
        border-top: 1px solid #e5e7eb !important;
        margin: 24px 0 !important;
    }

    /* Caption text */
    .stCaption {
        color: #6b7280 !important;
        font-size: 0.875rem !important;
    }

    /* Professional spacing */
    .stMarkdown {
        margin-bottom: 16px !important;
    }

    /* Scrollbar styling */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }

    ::-webkit-scrollbar-track {
        background: #f3f4f6;
    }

    ::-webkit-scrollbar-thumb {
        background: #d1d5db;
        border-radius: 4px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: #9ca3af;
    }

    /* Professional container */
    .professional-container {
        background-color: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 24px;
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        margin-bottom: 16px;
    }

    /* Professional card */
    .professional-card {
        background-color: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 16px;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
        transition: all 0.2s ease;
    }

    .professional-card:hover {
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        border-color: #d1d5db;
    }

    /* Metric card colors */
    .metric-success {
        border-left: 4px solid #10b981 !important;
    }

    .metric-warning {
        border-left: 4px solid #f59e0b !important;
    }

    .metric-error {
        border-left: 4px solid #ef4444 !important;
    }

    .metric-info {
        border-left: 4px solid #3b82f6 !important;
    }
    </style>
    """

    st.markdown(custom_css, unsafe_allow_html=True)


def render_professional_header(title: str, subtitle: str = "", icon: str = "📊") -> None:
    """Render a professional page header."""
    col1, col2 = st.columns([1, 5])

    with col1:
        st.markdown(f"# {icon}")

    with col2:
        st.markdown(f"# {title}")
        if subtitle:
            st.markdown(f"*{subtitle}*")


def render_professional_divider() -> None:
    """Render a professional divider."""
    st.divider()


def render_metric_with_status(label: str, value: str, status: str, col=None) -> None:
    """Render a metric with status color indicator."""
    target = col if col else st

    status_colors = {
        "success": "success",
        "warning": "warning",
        "error": "error",
        "info": "info",
    }

    color_class = status_colors.get(status, "info")

    target.markdown(f"""
    <div class="professional-card metric-{color_class}">
        <strong>{label}</strong><br/>
        <span style="font-size: 1.5em; color: #1f2937; font-weight: 600;">{value}</span>
    </div>
    """, unsafe_allow_html=True)
