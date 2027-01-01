"""Intelligent Requirement Traceability Navigator page."""

import streamlit as st
from typing import Optional
from app.ui.components.metrics_cards import render_metrics_row, render_metric_card
from app.ui.components.empty_states import render_empty_state, render_no_data
from app.ui.components.error_states import render_error_state
from app.ui.components.loading_states import render_loading_spinner, render_skeleton_cards
from app.ui.utils.state_management import get_api_client
from app.ui.utils.formatters import (
    format_relative_time,
    format_status_badge,
    truncate_text,
)
from app.ui.styles import colors


def render_requirement_traceability_page() -> None:
    """Render the complete Requirement Traceability Navigator page."""

    # Page header
    _render_page_header()

    # Get API client
    api = get_api_client()

    try:
        # Section 1: Coverage Metrics
        with st.spinner("Loading coverage metrics..."):
            coverage_data = api.get_coverage()

        _render_coverage_metrics(coverage_data)
        st.divider()

        # Section 2: Search & Filters
        search_results = _render_search_and_filters(api)
        st.divider()

        # Section 3: Requirements List
        if search_results:
            _render_requirements_list(search_results, api)
        else:
            render_empty_state(
                title="No requirements found",
                description="No requirements match your search criteria.",
                icon="🔍",
                suggestion="Try adjusting your search or filters.",
            )

    except Exception as e:
        render_error_state(
            title="Error loading requirement data",
            message=str(e),
            suggestion="Check that the API is running and try refreshing the page.",
        )


def _render_page_header() -> None:
    """Render the page header with title and last sync info."""
    st.title("🔗 Intelligent Requirement Traceability Navigator")

    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(
            "**Understand what was required, what was implemented, "
            "what was tested and what still needs attention.**"
        )

    with col2:
        if st.button("🔄 Refresh", key="refresh_traceability"):
            st.rerun()

    # Sync status
    try:
        api = get_api_client()
        health = api.get_project_health()
        last_sync = health.get("last_sync")

        if last_sync:
            st.caption(f"✅ Last synced: {format_relative_time(last_sync)}")
        else:
            st.caption("⚠️ No synchronization data available")
    except:
        st.caption("⚠️ Could not load sync status")


def _render_coverage_metrics(coverage_data: list) -> None:
    """Render the coverage metrics section with 5 cards."""
    st.subheader("📊 Coverage Summary")

    if not coverage_data:
        st.info("No requirements found in this project.")
        return

    # Calculate metrics
    total = len(coverage_data)
    impl_found = sum(1 for c in coverage_data if c.get("implementation", {}).get("status") == "found")
    test_found = sum(1 for c in coverage_data if c.get("testing", {}).get("status") == "found")
    criteria_found = sum(1 for c in coverage_data if c.get("criteria", {}).get("status") == "found")
    needs_review = sum(1 for c in coverage_data if not c.get("latest_review"))

    # Create metric cards
    metrics = [
        {
            "label": "Total Requirements",
            "value": total,
            "icon": "📋",
            "description": f"Projects requirements",
            "status": "info",
        },
        {
            "label": "Implementation Linked",
            "value": f"{impl_found}/{total}",
            "icon": "✏️",
            "description": f"{(impl_found/total*100):.0f}% coverage",
            "status": "found" if impl_found > total * 0.8 else "incomplete" if impl_found > 0 else "missing",
        },
        {
            "label": "Tests Verified",
            "value": f"{test_found}/{total}",
            "icon": "✅",
            "description": f"{(test_found/total*100):.0f}% coverage",
            "status": "found" if test_found > total * 0.8 else "incomplete" if test_found > 0 else "missing",
        },
        {
            "label": "Criteria Complete",
            "value": f"{criteria_found}/{total}",
            "icon": "☑️",
            "description": f"{(criteria_found/total*100):.0f}% verified",
            "status": "found" if criteria_found > total * 0.8 else "incomplete" if criteria_found > 0 else "missing",
        },
        {
            "label": "Need Review",
            "value": needs_review,
            "icon": "⏳",
            "description": f"Pending completion",
            "status": "warning" if needs_review > 0 else "success",
        },
    ]

    render_metrics_row(metrics, cols=5)


def _render_search_and_filters(api) -> list:
    """Render search and filter section. Return filtered results."""
    st.subheader("🔍 Find Requirements")

    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])

    with col1:
        search_term = st.text_input(
            "Search by ID or title",
            placeholder="e.g., REQ-001 or 'customer reporting'",
            label_visibility="collapsed",
        )

    with col2:
        status_filter = st.selectbox(
            "Evidence Status",
            ["All", "not_started", "in_progress", "not_tested", "evidence_complete", "needs_review"],
            label_visibility="collapsed",
        )

    with col3:
        impl_filter = st.selectbox(
            "Implementation",
            ["All", "found", "incomplete", "missing"],
            label_visibility="collapsed",
        )

    with col4:
        if st.button("Clear Filters", key="clear_filters"):
            st.session_state.search_term = ""
            st.session_state.status_filter = "All"
            st.session_state.impl_filter = "All"
            st.rerun()

    # Get requirements
    try:
        if status_filter != "All":
            all_requirements = api.get_requirements(status=status_filter)
        else:
            all_requirements = api.get_requirements()
    except:
        return []

    # Apply filters
    filtered = all_requirements

    if search_term:
        filtered = [
            r for r in filtered
            if search_term.lower() in r.get("requirement_id", "").lower()
            or search_term.lower() in r.get("title", "").lower()
        ]

    if impl_filter != "All":
        # This would need to come from coverage data
        pass

    return filtered


def _render_requirements_list(requirements: list, api) -> None:
    """Render the requirements list as a table with selection."""
    st.subheader(f"📋 Requirements ({len(requirements)})")

    if not requirements:
        render_empty_state(
            title="No requirements found",
            description="No requirements match your filters.",
            icon="📭",
        )
        return

    # Create table data
    table_data = []
    for req in requirements:
        table_data.append({
            "ID": req.get("requirement_id", ""),
            "Title": truncate_text(req.get("title", ""), 40),
            "Priority": req.get("priority", "").upper(),
            "Status": format_status_badge(req.get("evidence_status", "unknown")),
            "Owner": req.get("owner", "—"),
            "Updated": format_relative_time(req.get("changed_on", req.get("created_on", ""))),
        })

    # Display as dataframe (selectable)
    st.dataframe(
        table_data,
        use_container_width=True,
        hide_index=True,
        column_config={
            "ID": st.column_config.TextColumn(width="small"),
            "Title": st.column_config.TextColumn(width="medium"),
            "Priority": st.column_config.TextColumn(width="small"),
            "Status": st.column_config.TextColumn(width="small"),
            "Owner": st.column_config.TextColumn(width="small"),
            "Updated": st.column_config.TextColumn(width="small"),
        },
    )

    st.divider()

    # Selection for detail view
    st.subheader("📌 Select a requirement to view details")

    selected_id = st.selectbox(
        "Choose requirement",
        options=[r.get("requirement_id", "") for r in requirements],
        format_func=lambda x: next(
            (r.get("title", "") for r in requirements if r.get("requirement_id") == x),
            x,
        ),
        label_visibility="collapsed",
        key="selected_requirement",
    )

    if selected_id:
        selected_req = next(
            (r for r in requirements if r.get("requirement_id") == selected_id),
            None,
        )
        if selected_req:
            _render_requirement_details(selected_req, api)


def _render_requirement_details(requirement: dict, api) -> None:
    """Render detailed view of a selected requirement."""
    st.divider()
    st.subheader(f"🔗 {requirement.get('requirement_id')}: {requirement.get('title')}")

    # Left/Right layout
    col_left, col_right = st.columns([1, 1.2])

    # LEFT PANEL: Requirement Information
    with col_left:
        st.markdown("### 📋 Requirement Details")

        with st.container(border=True):
            st.markdown(f"**ID:** `{requirement.get('requirement_id')}`")
            st.markdown(f"**Priority:** {requirement.get('priority', 'N/A').upper()}")
            st.markdown(f"**Owner:** {requirement.get('owner', 'Unassigned')}")
            st.markdown(f"**Status:** {requirement.get('evidence_status', 'N/A')}")
            st.markdown(f"**Created:** {requirement.get('created_on', 'N/A')}")

            if requirement.get("description"):
                with st.expander("📝 Full Description"):
                    st.write(requirement.get("description"))

            # Acceptance Criteria
            criteria = requirement.get("acceptance_criteria", [])
            if criteria:
                st.markdown("**Acceptance Criteria:**")
                for i, criterion in enumerate(criteria, 1):
                    st.write(f"{i}. {criterion}")

    # RIGHT PANEL: Traceability Evidence
    with col_right:
        st.markdown("### 🔗 Linked Engineering Records")

        try:
            trace = api.get_requirement_trace(requirement.get("requirement_id"))

            # Coverage indicators
            st.markdown("**Coverage Status:**")
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                impl = trace.get("requirement", {}).get("implementation", {})
                status_icon = "✅" if impl.get("status") == "found" else "⚠️" if impl.get("status") == "incomplete" else "❌"
                st.metric("Implementation", status_icon, impl.get("details", ""))

            with col2:
                test = trace.get("requirement", {}).get("testing", {})
                status_icon = "✅" if test.get("status") == "found" else "⚠️" if test.get("status") == "incomplete" else "❌"
                st.metric("Testing", status_icon, test.get("details", ""))

            with col3:
                crit = trace.get("requirement", {}).get("criteria", {})
                status_icon = "✅" if crit.get("status") == "found" else "⚠️" if crit.get("status") == "incomplete" else "❌"
                st.metric("Criteria", status_icon, crit.get("details", ""))

            with col4:
                verif = trace.get("requirement", {}).get("verification", {})
                status_icon = "✅" if verif.get("status") == "found" else "⚠️" if verif.get("status") == "incomplete" else "❌"
                st.metric("Verification", status_icon, verif.get("details", ""))

            # Latest review
            latest_review = trace.get("latest_review")
            if latest_review:
                review_text = (
                    f"✅ **Latest Review:** {latest_review.get('decision', '').upper()} "
                    f"by {latest_review.get('reviewed_by')} "
                    f"({latest_review.get('reviewed_at', 'N/A')[:10]})"
                )
                if latest_review.get("comment"):
                    review_text += f" - {latest_review.get('comment')}"
                st.success(review_text)

            # Linked items
            items = trace.get("items", [])
            if items:
                st.markdown("**Linked Items:**")

                # Group by type
                by_type = {}
                for item in items:
                    item_type = item.get("type", "unknown")
                    if item_type not in by_type:
                        by_type[item_type] = []
                    by_type[item_type].append(item)

                for item_type in sorted(by_type.keys()):
                    with st.expander(f"{item_type.title()} ({len(by_type[item_type])})"):
                        for item in by_type[item_type]:
                            st.markdown(f"**{item.get('id')}**: {item.get('title')[:50]}")

                            # Evidence
                            for link in item.get("links", []):
                                evidence_text = " | ".join(
                                    f"{e.get('place')}: {e.get('excerpt')[:40]}"
                                    for e in link.get("evidence", [])
                                )
                                confidence = f" ({link.get('confidence', 0):.0%})" if link.get("confidence") else ""
                                st.caption(
                                    f"📌 {link.get('relationship_type')} "
                                    f"({format_status_badge(link.get('verification_status'))})"
                                    f"{confidence}\n{evidence_text}"
                                )
            else:
                render_empty_state(
                    title="No linked items",
                    description="No engineering records are linked to this requirement yet.",
                    icon="🔗",
                    suggestion="Link commits, PRs, or tests to build traceability.",
                )

            # Suggestions
            try:
                suggestions = api.get_requirement_suggestions(requirement.get("requirement_id"))
                if suggestions:
                    st.markdown("**💡 Suggested Links:**")
                    for s in suggestions:
                        st.info(
                            f"**{s.get('to_title')}** ({s.get('to_id')}) - "
                            f"{s.get('reason')} ({s.get('confidence', 0):.0%})"
                        )
            except:
                pass

        except Exception as e:
            render_error_state(
                title="Error loading trace",
                message=str(e),
                suggestion="Check that the requirement exists and try again.",
            )
