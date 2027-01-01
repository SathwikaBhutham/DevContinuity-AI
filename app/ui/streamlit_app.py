"""Intelligent Requirement Traceability Navigator UI."""

import streamlit as st
import requests
from urllib.parse import urljoin

from app.ui.pages import metric_card, status_badge, coverage_icon

# Page configuration
st.set_page_config(
    page_title="DevContinuity AI - Requirement Traceability",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📋 Intelligent Requirement Traceability Navigator")

# Configuration
API_BASE_URL = "http://localhost:8000/api/projects"
DEFAULT_PROJECT = "customer-analytics"

# Sidebar: Project and Settings
with st.sidebar:
    st.header("Configuration")
    project_id = st.text_input(
        "Project ID",
        value=DEFAULT_PROJECT,
        help="The project to analyze (e.g., 'customer-analytics')",
    )

    if st.button("🔄 Refresh Data", use_container_width=True):
        st.rerun()

    st.divider()
    st.caption("**About this tool**")
    st.caption(
        "This navigator helps developers understand requirement completion by showing "
        "implementation coverage, test coverage, acceptance criteria verification, and "
        "evidence verification status."
    )

# Main tabs
tabs = st.tabs(["📊 Coverage Dashboard", "🔍 Requirement Navigator", "✅ Acceptance Criteria"])

# ============================================================================
# TAB 1: COVERAGE DASHBOARD
# ============================================================================
with tabs[0]:
    st.subheader("Project Coverage Summary")

    try:
        # Fetch coverage data
        response = requests.get(f"{API_BASE_URL}/{project_id}/coverage", timeout=10)
        if response.status_code == 404:
            st.error(f"Project '{project_id}' not found.")
        elif response.status_code != 200:
            st.error(f"API error: {response.status_code}")
        else:
            coverage_data = response.json()

            # Calculate metrics
            total = len(coverage_data)
            impl_found = sum(
                1 for c in coverage_data if c["implementation"]["status"] == "found"
            )
            tests_found = sum(
                1 for c in coverage_data if c["testing"]["status"] == "found"
            )
            criteria_found = sum(
                1 for c in coverage_data if c["criteria"]["status"] == "found"
            )
            needs_review = sum(
                1 for c in coverage_data if c["latest_review"] is None
            )

            # Display metrics
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("Total Requirements", total)
            with col2:
                st.metric("Implementation Linked", impl_found, f"{impl_found}/{total}")
            with col3:
                st.metric("Tests Verified", tests_found, f"{tests_found}/{total}")
            with col4:
                st.metric("Criteria Complete", criteria_found, f"{criteria_found}/{total}")
            with col5:
                st.metric("Need Review", needs_review, f"{needs_review}/{total}")

            st.divider()

            # Coverage table
            st.subheader("Requirements by Status")

            # Create table data
            table_data = []
            for c in coverage_data:
                table_data.append(
                    {
                        "ID": c["requirement_id"],
                        "Title": c["title"][:40],
                        "Priority": c["priority"],
                        "Implementation": f"{coverage_icon(c['implementation']['status'])} {c['implementation']['details'][:25]}",
                        "Tests": f"{coverage_icon(c['testing']['status'])} {c['testing']['details'][:20]}",
                        "Criteria": f"{coverage_icon(c['criteria']['status'])} {c['criteria']['details'][:20]}",
                        "Review": status_badge(c["latest_review"] or "pending"),
                        "Next Action": c["next_action"],
                    }
                )

            # Display as dataframe with sorting
            st.dataframe(table_data, use_container_width=True, hide_index=True)

            # Filter options
            st.subheader("Filter by Status")
            col1, col2, col3 = st.columns(3)
            with col1:
                filter_impl = st.selectbox(
                    "Implementation",
                    ["All", "Found", "Missing"],
                    key="impl_filter",
                )
            with col2:
                filter_tests = st.selectbox(
                    "Tests", ["All", "Found", "Missing"], key="tests_filter"
                )
            with col3:
                filter_review = st.selectbox(
                    "Review", ["All", "Completed", "Pending"], key="review_filter"
                )

            # Apply filters and recount
            filtered = coverage_data
            if filter_impl != "All":
                status = "found" if filter_impl == "Found" else "missing"
                filtered = [c for c in filtered if c["implementation"]["status"] == status]
            if filter_tests != "All":
                status = "found" if filter_tests == "Found" else "missing"
                filtered = [c for c in filtered if c["testing"]["status"] == status]
            if filter_review != "All":
                completed = filter_review == "Completed"
                filtered = [
                    c
                    for c in filtered
                    if (c["latest_review"] == "completed") == completed
                ]

            if filtered and len(filtered) < len(coverage_data):
                st.info(f"Showing {len(filtered)} of {len(coverage_data)} requirements")
                filtered_table = [
                    row
                    for row in table_data
                    if row["ID"] in [c["requirement_id"] for c in filtered]
                ]
                st.dataframe(filtered_table, use_container_width=True, hide_index=True)

    except requests.exceptions.ConnectionError:
        st.error(
            "Cannot connect to API. Start the server with:\n"
            "`uvicorn app.api.main:app --reload`"
        )
    except Exception as e:
        st.error(f"Error: {str(e)}")

# ============================================================================
# TAB 2: REQUIREMENT NAVIGATOR
# ============================================================================
with tabs[1]:
    st.subheader("Requirement Search & Traceability")

    col1, col2 = st.columns([3, 1])
    with col1:
        search_term = st.text_input(
            "Search requirement by ID or title",
            placeholder="e.g., REQ-001 or 'customer reporting'",
            label_visibility="collapsed",
        )
    with col2:
        search_button = st.button("🔍 Search", use_container_width=True)

    if search_term or search_button:
        try:
            # First get all requirements to search
            response = requests.get(f"{API_BASE_URL}/{project_id}/requirements", timeout=10)
            if response.status_code != 200:
                st.error(f"API error: {response.status_code}")
            else:
                requirements = response.json()

                # Filter by search term
                matches = [
                    r
                    for r in requirements
                    if search_term.lower() in r["requirement_id"].lower()
                    or search_term.lower() in r["title"].lower()
                ]

                if not matches:
                    st.info(f"No requirements found matching '{search_term}'")
                else:
                    # Select requirement
                    if len(matches) == 1:
                        selected_req = matches[0]
                    else:
                        selected_text = st.selectbox(
                            "Select requirement",
                            options=[
                                f"{r['requirement_id']}: {r['title'][:40]}"
                                for r in matches
                            ],
                        )
                        req_id = selected_text.split(":")[0]
                        selected_req = next(r for r in matches if r["requirement_id"] == req_id)

                    # Display requirement details
                    st.divider()
                    st.subheader(f"{selected_req['requirement_id']}: {selected_req['title']}")

                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.caption("Priority")
                        st.write(selected_req["priority"].upper())
                    with col2:
                        st.caption("Status")
                        st.write(selected_req["evidence_status"])
                    with col3:
                        st.caption("Owner")
                        st.write(selected_req["owner"] or "Unassigned")
                    with col4:
                        st.caption("Created")
                        st.write(selected_req["created_on"])

                    # Description
                    if selected_req.get("description"):
                        with st.expander("📝 Full Description"):
                            st.write(selected_req["description"])

                    # Fetch trace data
                    trace_response = requests.get(
                        f"{API_BASE_URL}/{project_id}/requirements/{selected_req['requirement_id']}/trace",
                        timeout=10,
                    )
                    if trace_response.status_code != 200:
                        st.error("Could not load traceability data")
                    else:
                        trace = trace_response.json()

                        # Coverage indicators
                        st.subheader("Coverage Status")
                        col1, col2, col3, col4 = st.columns(4)

                        with col1:
                            impl = trace["requirement"]["implementation"]
                            st.metric(
                                "Implementation",
                                coverage_icon(impl["status"]),
                                impl["details"],
                            )
                        with col2:
                            tests = trace["requirement"]["testing"]
                            st.metric(
                                "Testing",
                                coverage_icon(tests["status"]),
                                tests["details"],
                            )
                        with col3:
                            criteria = trace["requirement"]["criteria"]
                            st.metric(
                                "Criteria",
                                coverage_icon(criteria["status"]),
                                criteria["details"],
                            )
                        with col4:
                            verif = trace["requirement"]["verification"]
                            st.metric(
                                "Verification",
                                coverage_icon(verif["status"]),
                                verif["details"],
                            )

                        # Latest review
                        if trace["latest_review"]:
                            review_text = (
                                f"✅ **Latest Review:** {trace['latest_review']['decision']} "
                                f"by {trace['latest_review']['reviewed_by']} "
                                f"({trace['latest_review']['reviewed_at'][:10]})"
                            )
                            if trace["latest_review"]["comment"]:
                                review_text += f" - {trace['latest_review']['comment']}"
                            st.info(review_text)

                        # Linked items
                        if trace["items"]:
                            st.subheader("🔗 Linked Engineering Records")

                            # Group by type
                            by_type = {}
                            for item in trace["items"]:
                                if item["type"] not in by_type:
                                    by_type[item["type"]] = []
                                by_type[item["type"]].append(item)

                            for item_type in sorted(by_type.keys()):
                                with st.expander(
                                    f"{item_type.title()} ({len(by_type[item_type])})",
                                    expanded=True,
                                ):
                                    for item in by_type[item_type]:
                                        st.write(f"**{item['id']}**: {item['title'][:50]}")

                                        # Evidence for this item
                                        for link in item["links"]:
                                            evidence_text = " | ".join(
                                                f"{e['place']}: {e['excerpt'][:40]}"
                                                for e in link["evidence"]
                                            )
                                            confidence_display = (
                                                f" ({link['confidence']:.0%})"
                                                if link["confidence"]
                                                else ""
                                            )
                                            st.caption(
                                                f"📌 {link['relationship_type']} "
                                                f"({status_badge(link['verification_status'])})"
                                                f"{confidence_display}\n{evidence_text}"
                                            )

                        else:
                            st.info("No linked items yet")

                        # Suggestions
                        suggestions_response = requests.get(
                            f"{API_BASE_URL}/{project_id}/requirements/{selected_req['requirement_id']}/suggestions",
                            timeout=10,
                        )
                        if (
                            suggestions_response.status_code == 200
                            and suggestions_response.json()
                        ):
                            st.subheader("💡 Suggested Links")
                            suggestions = suggestions_response.json()
                            for s in suggestions:
                                st.info(
                                    f"**{s['to_title']}** ({s['to_id']}) - {s['reason']} "
                                    f"({s['confidence']:.0%})"
                                )

        except requests.exceptions.ConnectionError:
            st.error(
                "Cannot connect to API. Start the server with:\n"
                "`uvicorn app.api.main:app --reload`"
            )
        except Exception as e:
            st.error(f"Error: {str(e)}")

# ============================================================================
# TAB 3: ACCEPTANCE CRITERIA
# ============================================================================
with tabs[2]:
    st.subheader("Acceptance Criteria Verification")
    st.info(
        "💡 This section allows you to verify and track acceptance criteria "
        "for each requirement. Coming in the next Streamlit update."
    )

    st.write(
        """
    Future features:
    - View individual acceptance criteria for each requirement
    - Mark criteria as met or not met with evidence
    - See check history and outdated markers
    - Track who verified each criterion and when
    """
    )
