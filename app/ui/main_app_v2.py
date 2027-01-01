"""DevContinuity AI: Full SaaS Application UI - Module 10

Professional SaaS platform matching design specifications:
- Color scheme: Midnight navy, Deep indigo, Electric indigo, Cloud white
- Typography: Space Grotesk (logo), Inter (content)
- Layout: Sidebar navigation + Top bar + Main content
- 11 pages with professional components
"""

import streamlit as st
from datetime import datetime, timedelta
import json

# ============================================================================
# PAGE CONFIG
# ============================================================================
st.set_page_config(
    page_title="DevContinuity AI",
    page_icon="🔷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================================
# DESIGN SYSTEM - COLORS (from PDF)
# ============================================================================
COLORS = {
    "midnight_navy": "#111827",      # Sidebar
    "deep_indigo": "#1E1B4B",        # Feature panels
    "indigo": "#4F46E5",             # Main actions
    "electric_indigo": "#6366F1",    # Highlights
    "cloud_white": "#F7F8FC",        # Background
    "slate": "#64748B",              # Supporting text
    "success": "#16A34A",            # Confirmed/succeeded
    "warning": "#D97706",            # Needs attention
    "error": "#DC2626",              # Failed/rejected
}

FONTS = {
    "logo": "Space Grotesk",
    "content": "Inter",
}

# ============================================================================
# CUSTOM CSS/THEME
# ============================================================================
st.markdown(f"""
<style>
    * {{
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }}

    body {{
        background-color: {COLORS['cloud_white']};
        color: #1f2937;
        font-family: '{FONTS['content']}',-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }}

    /* Sidebar Styling */
    [data-testid="stSidebar"] {{
        background-color: {COLORS['midnight_navy']};
        color: white;
    }}

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
        color: white;
    }}

    /* Main Content */
    [data-testid="stMain"] {{
        background-color: {COLORS['cloud_white']};
    }}

    /* Buttons */
    .stButton > button {{
        background-color: {COLORS['indigo']};
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 500;
        font-size: 14px;
        cursor: pointer;
        transition: all 0.3s ease;
    }}

    .stButton > button:hover {{
        background-color: {COLORS['electric_indigo']};
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
    }}

    /* Cards */
    .metric-card {{
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 20px;
        margin: 10px 0;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        transition: all 0.3s ease;
    }}

    .metric-card:hover {{
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
        border-color: {COLORS['indigo']};
    }}

    /* Status Badges */
    .badge-success {{
        background-color: rgba(22, 163, 74, 0.1);
        color: {COLORS['success']};
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 500;
        display: inline-block;
    }}

    .badge-warning {{
        background-color: rgba(217, 119, 6, 0.1);
        color: {COLORS['warning']};
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 500;
        display: inline-block;
    }}

    .badge-error {{
        background-color: rgba(220, 38, 38, 0.1);
        color: {COLORS['error']};
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 500;
        display: inline-block;
    }}

    /* Input Fields */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > select {{
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 10px 12px;
        font-size: 14px;
        background-color: white;
    }}

    .stTextInput > div > div > input:focus {{
        border-color: {COLORS['indigo']};
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
    }}

    /* Headers */
    h1 {{
        font-size: 28px;
        font-weight: 700;
        color: #111827;
        margin-bottom: 12px;
    }}

    h2 {{
        font-size: 18px;
        font-weight: 600;
        color: #111827;
        margin-top: 24px;
        margin-bottom: 12px;
    }}

    h3 {{
        font-size: 16px;
        font-weight: 600;
        color: #111827;
        margin-top: 16px;
        margin-bottom: 8px;
    }}

    /* Tables */
    .stDataFrame {{
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        overflow: hidden;
    }}

    .stDataFrame > div > div > table {{
        background-color: white;
    }}

    .stDataFrame > div > div > table > thead {{
        background-color: {COLORS['cloud_white']};
        border-bottom: 2px solid #e5e7eb;
    }}

    .stDataFrame > div > div > table > tbody > tr:hover {{
        background-color: rgba(79, 70, 229, 0.05);
    }}
</style>
""", unsafe_allow_html=True)

# ============================================================================
# SESSION STATE INITIALIZATION
# ============================================================================
if "page" not in st.session_state:
    st.session_state.page = "Overview"

if "project_id" not in st.session_state:
    st.session_state.project_id = "customer-analytics"

# ============================================================================
# SIDEBAR NAVIGATION
# ============================================================================
def render_sidebar():
    """Render the sidebar with navigation menu"""
    with st.sidebar:
        # Logo
        st.markdown(f"""
        <div style='text-align: center; margin-bottom: 32px;'>
            <h1 style='color: white; font-size: 24px; font-family: {FONTS['logo']}; margin: 0;'>
                🔷 DevContinuity AI
            </h1>
            <p style='color: #9ca3af; font-size: 12px; margin: 4px 0 0 0;'>
                Engineering Intelligence Platform
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # Workspace Section
        st.markdown("<p style='color: #9ca3af; text-transform: uppercase; font-size: 12px; font-weight: 600; margin-bottom: 12px;'>Workspace</p>", unsafe_allow_html=True)

        pages = {
            "Overview": "📊",
            "Projects": "📁",
        }

        for page, icon in pages.items():
            if st.button(f"{icon} {page}", key=f"nav_{page}", use_container_width=True):
                st.session_state.page = page

        st.markdown("---")

        # Project Intelligence Section
        st.markdown("<p style='color: #9ca3af; text-transform: uppercase; font-size: 12px; font-weight: 600; margin-bottom: 12px;'>Project Intelligence</p>", unsafe_allow_html=True)

        intelligence_pages = {
            "Traceability": "🔗",
            "Code changes": "💻",
            "Duplicate work": "🔄",
            "Knowledge continuity": "🎯",
        }

        for page, icon in intelligence_pages.items():
            if st.button(f"{icon} {page}", key=f"nav_{page}", use_container_width=True):
                st.session_state.page = page

        st.markdown("---")

        # AI and Knowledge Section
        st.markdown("<p style='color: #9ca3af; text-transform: uppercase; font-size: 12px; font-weight: 600; margin-bottom: 12px;'>AI and Knowledge</p>", unsafe_allow_html=True)

        ai_pages = {
            "AI project assistant": "✨",
            "Documents": "📄",
        }

        for page, icon in ai_pages.items():
            if st.button(f"{icon} {page}", key=f"nav_{page}", use_container_width=True):
                st.session_state.page = page

        st.markdown("---")

        # Management Section
        st.markdown("<p style='color: #9ca3af; text-transform: uppercase; font-size: 12px; font-weight: 600; margin-bottom: 12px;'>Management</p>", unsafe_allow_html=True)

        mgmt_pages = {
            "Activity and sync": "🔄",
            "Settings": "⚙️",
        }

        for page, icon in mgmt_pages.items():
            if st.button(f"{icon} {page}", key=f"nav_{page}", use_container_width=True):
                st.session_state.page = page

        st.markdown("---")

        # User Profile
        st.markdown("""
        <div style='margin-top: 32px; padding-top: 16px; border-top: 1px solid #374151;'>
            <div style='display: flex; align-items: center; gap: 12px;'>
                <div style='width: 40px; height: 40px; background: linear-gradient(135deg, #6366f1, #4f46e5); border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: 600; font-size: 18px;'>S</div>
                <div>
                    <p style='color: white; font-weight: 600; margin: 0; font-size: 14px;'>Sathwika</p>
                    <p style='color: #9ca3af; margin: 0; font-size: 12px;'>Project owner</p>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ============================================================================
# TOP BAR
# ============================================================================
def render_top_bar():
    """Render the top navigation bar"""
    col1, col2, col3 = st.columns([3, 1, 1])

    with col1:
        st.markdown(f"""
        <div style='padding: 16px 0;'>
            <h1 style='margin: 0; font-size: 28px; color: #111827;'>{st.session_state.page}</h1>
            <p style='margin: 4px 0 0 0; font-size: 14px; color: {COLORS['slate']};'>
                Last loaded {datetime.now().strftime('%d %b %Y, %H:%M')}
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        col_notif, col_profile = st.columns(2)
        with col_notif:
            st.button("🔔", help="Notifications", key="notif_btn")
        with col_profile:
            st.button("👤", help="Profile", key="profile_btn")

# ============================================================================
# PAGES
# ============================================================================
def page_overview():
    """Overview page with metrics and insights"""
    render_top_bar()
    st.divider()

    # Key Metrics
    st.markdown("### Development activity, knowledge coverage and what needs attention")

    col1, col2, col3, col4, col5 = st.columns(5)

    metrics = [
        ("20", "Defined", "📋"),
        ("18", "Planned as a task", "✅"),
        ("10", "Have merged code", "💻"),
        ("7", "Have a test", "🧪"),
        ("0", "Confirmed by a person", "👤"),
    ]

    for col, (value, label, icon) in zip([col1, col2, col3, col4, col5], metrics):
        with col:
            st.markdown(f"""
            <div class='metric-card'>
                <div style='text-align: center;'>
                    <h2 style='margin: 0; font-size: 32px; color: {COLORS['indigo']};'>{value}</h2>
                    <p style='margin: 8px 0 0 0; font-size: 12px; color: {COLORS['slate']};'>{label}</p>
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("### Needs attention")

    # Attention items
    attention_items = [
        ("3 requirements need review", "REQ-025 changed on 20 Nov, after its last code change."),
        ("3 have code but no test", "REQ-012, REQ-014 and REQ-024. TASK-021 is still open."),
        ("3 items left in a handover", "Arjun Mehta left two tasks and pull request 21 unfinished."),
        ("1 change has no reason", '"Update payments" gives no explanation anywhere.'),
        ("2 requirements have no task", "REQ-020 and REQ-026 are not planned yet."),
        ("Duplicate work not checked", "Search past solutions before starting a new fix."),
    ]

    for title, desc in attention_items:
        st.markdown(f"""
        <div class='metric-card'>
            <h3 style='margin: 0; font-size: 14px;'>⚠️ {title}</h3>
            <p style='margin: 8px 0 0 0; font-size: 13px; color: {COLORS['slate']};'>{desc}</p>
        </div>
        """, unsafe_allow_html=True)

def page_projects():
    """Projects page"""
    render_top_bar()
    st.divider()

    col1, col2 = st.columns([3, 1])
    with col2:
        st.button("Create project", type="primary", use_container_width=True)

    st.markdown("### Customer Analytics")
    st.markdown(f"""
    <div class='metric-card'>
        <h3 style='margin: 0;'>🔷 Customer Analytics</h3>
        <p style='margin: 8px 0 0 0; color: {COLORS['slate']};'>Loads customers, orders and payments, and reports revenue.</p>

        <div style='display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 16px;'>
            <div><p style='margin: 0; font-size: 12px; color: {COLORS['slate']};'>Requirements</p><h3 style='margin: 4px 0 0 0;'>20</h3></div>
            <div><p style='margin: 0; font-size: 12px; color: {COLORS['slate']};'>Developers</p><h3 style='margin: 4px 0 0 0;'>3</h3></div>
            <div><p style='margin: 0; font-size: 12px; color: {COLORS['slate']};'>Commits</p><h3 style='margin: 4px 0 0 0;'>34</h3></div>
            <div><p style='margin: 0; font-size: 12px; color: {COLORS['slate']};'>Need attention</p><h3 style='margin: 4px 0 0 0;'>6</h3></div>
        </div>

        <div style='display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 16px;'>
            <button style='background: {COLORS['indigo']}; color: white; border: none; padding: 8px; border-radius: 6px; cursor: pointer;'>Open project</button>
            <button style='background: white; color: {COLORS['indigo']}; border: 1px solid {COLORS['indigo']}; padding: 8px; border-radius: 6px; cursor: pointer;'>Sync</button>
            <button style='background: white; color: {COLORS['indigo']}; border: 1px solid {COLORS['indigo']}; padding: 8px; border-radius: 6px; cursor: pointer;'>Edit</button>
            <button style='background: white; color: {COLORS['indigo']}; border: 1px solid {COLORS['indigo']}; padding: 8px; border-radius: 6px; cursor: pointer;'>Archive</button>
        </div>
    </div>
    """, unsafe_allow_html=True)

def page_traceability():
    """Requirement Traceability page"""
    render_top_bar()
    st.divider()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.button("Import", use_container_width=True)
    with col2:
        st.button("Export report", use_container_width=True)
    with col3:
        st.button("Add requirement", type="primary", use_container_width=True)

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Requirements", "20")
    with col2:
        st.metric("Have merged code", "10")
    with col3:
        st.metric("Have a test", "7")
    with col4:
        st.metric("Confirmed by a person", "0")
    with col5:
        st.metric("Need attention", "6")

    st.markdown("### Requirements")
    st.write("Requirement traceability data would be loaded from the API here.")

def page_code_changes():
    """Code Changes page"""
    render_top_bar()
    st.divider()

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Commits", "34")
    with col2:
        st.metric("Pull requests", "13")
    with col3:
        st.metric("File changes", "26")
    with col4:
        st.metric("With documented reason", "25")
    with col5:
        st.metric("Without a reason", "1")

    st.markdown("### Code changes with documentation")
    st.write("Code change intelligence would be displayed here.")

def page_duplicate_work():
    """Duplicate Work page"""
    render_top_bar()
    st.divider()

    st.markdown("### Find out whether someone has already solved this")
    st.write("Duplicate work detection would be displayed here.")

def page_knowledge_continuity():
    """Knowledge Continuity page"""
    render_top_bar()
    st.divider()

    st.markdown("### Keep what people know when they change teams or leave")
    st.write("Knowledge continuity and handover information would be displayed here.")

def page_ai_assistant():
    """AI Project Assistant page"""
    render_top_bar()
    st.divider()

    st.markdown("### Ask about code, requirements, decisions and history")

    st.text_area("Ask a question about this project", height=100, placeholder="e.g., Why are cancelled orders not counted in revenue?")

    st.button("Ask", type="primary", use_container_width=True)

    st.markdown("### AI Assistant Example")
    st.info("""
    **Q: Why are cancelled orders not counted in revenue?**

    Finance defines customer revenue as the total of completed orders, so a cancelled order is never revenue [1].
    The team recorded this as decision TDR-001 [2]. The change was merged in pull request 8 [3].

    Sources: [1] Requirement REQ-024, [2] Decision TDR-001, [3] Pull Request #8
    """)

def page_documents():
    """Documents page"""
    render_top_bar()
    st.divider()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Documents", "9")
    with col2:
        st.metric("Read successfully", "9")
    with col3:
        st.metric("Ready for AI search", "0")
    with col4:
        st.metric("Failed", "0")

    st.markdown("### Documents")
    st.write("Document management and knowledge base would be displayed here.")

def page_activity_sync():
    """Activity and Sync page"""
    render_top_bar()
    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        st.button("Refresh", use_container_width=True)
    with col2:
        st.button("Sync now", type="primary", use_container_width=True)

    st.markdown("### From GitHub to your screen")
    st.write("Activity and sync information would be displayed here.")

def page_settings():
    """Settings page"""
    render_top_bar()
    st.divider()

    st.markdown("### General Settings")

    col1, col2 = st.columns(2)
    with col1:
        st.text_input("Workspace name", value="DevContinuity AI")
        st.selectbox("Project to open first", ["Customer Analytics", "Other Project"])

    with col2:
        st.selectbox("Time zone", ["India (UTC+05:30)", "UTC", "US Eastern"])
        st.selectbox("Date format", ["1 Jan 2027", "01/01/2027", "2027-01-01"])

    st.button("Save changes", type="primary", use_container_width=True)

# ============================================================================
# PAGE ROUTER
# ============================================================================
render_sidebar()

page_map = {
    "Overview": page_overview,
    "Projects": page_projects,
    "Traceability": page_traceability,
    "Code changes": page_code_changes,
    "Duplicate work": page_duplicate_work,
    "Knowledge continuity": page_knowledge_continuity,
    "AI project assistant": page_ai_assistant,
    "Documents": page_documents,
    "Activity and sync": page_activity_sync,
    "Settings": page_settings,
}

if st.session_state.page in page_map:
    page_map[st.session_state.page]()
else:
    st.error("Page not found")
