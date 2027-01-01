# DevContinuity AI — Complete UI Architecture Proposal

## Overview

This document proposes the complete UI/UX architecture for DevContinuity AI as a cohesive, project-independent SaaS platform.

**Key Principle:** One single application that dynamically adapts to any project structure, not hardcoded dashboards for specific projects.

---

## 1. Global Application Layout

### Structure

```
┌─────────────────────────────────────────────────────────────────┐
│                      TOP NAVIGATION BAR                          │
│  Logo  │  Global Search  │  Project Selector  │  Notifications  │
│        │                 │                    │  User  │ Sync    │
├──────────┬───────────────────────────────────────────────────────┤
│          │                                                        │
│  SIDEBAR │              MAIN CONTENT AREA                        │
│          │              (Dynamic per page)                       │
│          │                                                        │
│          │                                                        │
└──────────┴───────────────────────────────────────────────────────┘
```

### Sidebar (Collapsible)

```
WORKSPACE
├── Overview Dashboard
├── Projects
└── Repository & Sync

PROJECT INTELLIGENCE
├── Requirement Traceability ← MODULE 5 (NEXT)
├── Code Change Intelligence (Module 6)
├── Duplicate Work Intelligence (Module 7)
└── Knowledge Continuity (Module 8)

AI & KNOWLEDGE
├── AI Project Assistant (Module 9)
└── Documents & Knowledge

MANAGEMENT
├── Activity & Sync History
└── Settings
```

### Top Navigation Components

1. **Logo + App Name** — DevContinuity AI
2. **Global Project Selector** — Dropdown with all projects
3. **Global Search** — Quick search across projects
4. **Notifications** — Sync status, important findings
5. **User Profile** — Settings, logout (placeholder for now)
6. **Sync Status** — Last sync time, status indicator

---

## 2. Page Architecture

### Phase 1: Requirement Traceability Navigator (Module 5)

This is the **first fully-designed professional page** following the complete specification.

**Structure:**

```
┌─ Page Header ──────────────────────────────────┐
│ Requirement Traceability Navigator            │
│ "Understand what was required, implemented..." │
│ Last synced: 2 hours ago [Refresh]            │
└────────────────────────────────────────────────┘

┌─ Section 1: Coverage Metrics ──────────────────┐
│ [Total Reqs] [Implementation] [Test] [Verified] [Needs Review] │
└────────────────────────────────────────────────┘

┌─ Section 2: Search & Filters ──────────────────┐
│ [Search by ID/Title]  [Priority ▼] [Status ▼] [Clear Filters] │
│ Sort: [By Updated ▼]                           │
└────────────────────────────────────────────────┘

┌─ Section 3: Requirements List ─────────────────┐
│ ID  │ Title   │ Priority │ Impl │ Test │ Status │ Updated │
│ REQ-001 │ ... │ High   │ ✓  │ ✓  │ Needs Review │ 2d   │
│ REQ-002 │ ... │ Medium │ ✗  │ ✗  │ Not Started  │ 5d   │
└────────────────────────────────────────────────┘

When a requirement is selected:

┌─────────────────────────────────────┬──────────────────────────┐
│ Left Panel: Requirement Details     │ Right Panel: Evidence    │
├─────────────────────────────────────┼──────────────────────────┤
│ ID: REQ-001                         │ Commits (expandable)     │
│ Title: ...                          │ ├─ a82f31: Add feature  │
│ Description: ...                    │ └─ Verified             │
│ Priority: High                      │                          │
│ Owner: Jane Doe                     │ Pull Requests (expand)   │
│ Status: Needs Review                │ ├─ PR #24: Impl feature │
│ Created: 2025-01-01                 │ └─ Unverified           │
│ Updated: 2025-01-15                 │                          │
│                                     │ Test Cases (expand)      │
│ Acceptance Criteria:                │ └─ No tests linked       │
│ ☑ Generate monthly reports          │                          │
│ ☑ Include transactions              │ Technical Decisions      │
│ ☐ Include revenue summary           │ └─ ADR-004: Why choice  │
│ ☐ Validate report accuracy          │                          │
└─────────────────────────────────────┴──────────────────────────┘

┌─ Intelligent Findings ─────────────────────────┐
│ ⚠ Missing Evidence:                           │
│   This requirement has implementation but no  │
│   test evidence is linked.                    │
│   Recommended: Review test cases and attach   │
│   execution results.                          │
└────────────────────────────────────────────────┘
```

**Key Features:**
- ✅ Project-independent (parameterized with `project_id`)
- ✅ Dynamic metrics based on selected project
- ✅ Search and filter (scoped to project)
- ✅ Requirement details (left/right layout)
- ✅ Evidence panels (grouped by type)
- ✅ Acceptance criteria verification
- ✅ Intelligent findings
- ✅ No hardcoded data

---

## 3. Component Architecture

### Reusable Components

```
app/ui/
├── components/
│   ├── __init__.py
│   ├── sidebar.py          # Global sidebar navigation
│   ├── top_nav.py          # Top navigation bar
│   ├── project_selector.py # Project switching
│   ├── search_filter.py    # Search and filter components
│   ├── metrics_cards.py    # Metric display cards
│   ├── status_badge.py     # Status indicators
│   ├── evidence_panel.py   # Linked items display
│   ├── empty_states.py     # Empty state messages
│   ├── loading_states.py   # Loading indicators
│   └── error_states.py     # Error display
│
├── pages/
│   ├── __init__.py
│   ├── overview.py         # Overview Dashboard (placeholder)
│   ├── requirement_traceability.py  # Module 5 ← NEXT
│   ├── code_change.py      # Module 6 (placeholder)
│   ├── duplicate_work.py   # Module 7 (placeholder)
│   ├── knowledge_continuity.py # Module 8 (placeholder)
│   ├── ai_assistant.py     # Module 9 (placeholder)
│   ├── documents.py        # Knowledge management
│   ├── activity.py         # Activity & Sync history
│   └── settings.py         # Settings
│
├── styles/
│   ├── __init__.py
│   ├── colors.py           # Color palette (green, amber, red, blue, grey)
│   ├── typography.py       # Font sizes, weights
│   └── spacing.py          # Consistent spacing
│
├── utils/
│   ├── __init__.py
│   ├── api_client.py       # API calls (centralized)
│   ├── formatters.py       # Date, number formatting
│   ├── validators.py       # Input validation
│   └── state_management.py # Session state helpers
│
└── main_app.py            # Main application entry point
```

### Component Design

**Session State Management:**
```python
# Global state across all pages
st.session_state.selected_project_id  # Current project
st.session_state.current_page         # Current page
st.session_state.api_base_url         # API endpoint
st.session_state.sync_status          # Last sync info
```

**API Client Pattern:**
```python
# app/ui/utils/api_client.py
class DevContinuityAPI:
    def __init__(self, base_url, project_id):
        self.base_url = base_url
        self.project_id = project_id
    
    def get_coverage(self):
        # GET /api/projects/{project_id}/coverage
    
    def get_requirements(self, filters=None):
        # GET /api/projects/{project_id}/requirements
    
    def get_trace(self, requirement_id):
        # GET /api/projects/{project_id}/requirements/{id}/trace
```

---

## 4. Design System

### Colors
- **Green (#10b981)** — Verified, Complete, Passed
- **Amber (#f59e0b)** — Needs Review, Incomplete, Warning
- **Red (#ef4444)** — Missing, Failed, Blocked
- **Blue (#3b82f6)** — Informational, Suggested, Action
- **Grey (#6b7280)** — Pending, Unavailable, Disabled
- **Neutral (#f3f4f6)** — Background
- **Dark (#1f2937)** — Text

### Typography
- **Heading 1** — 32px, Bold (page title)
- **Heading 2** — 24px, Bold (section title)
- **Heading 3** — 20px, Semibold (subsection)
- **Body** — 16px, Regular (content)
- **Caption** — 14px, Regular (helper text)
- **Code** — 12px, Monospace (technical details)

### Spacing
- **xs** — 4px
- **sm** — 8px
- **md** — 16px
- **lg** — 24px
- **xl** — 32px

### Icons
- Use **Lucide icons** consistently
- Status: CheckCircle, AlertCircle, XCircle
- Actions: Search, Filter, RefreshCw, Link, Download
- Navigation: Menu, Home, Settings, LogOut

---

## 5. Implementation Sequence

### Phase 1: Foundation (Week 1)
1. Create sidebar navigation component
2. Create top navigation bar
3. Create project selector
4. Set up session state management
5. Set up API client utility
6. Create color/typography system

### Phase 2: Requirement Traceability Navigator (Week 2)
1. Page header with project context
2. Coverage metrics cards
3. Search and filter components
4. Requirements table
5. Requirement details panel (left)
6. Evidence panels (right)
7. Acceptance criteria verification
8. Intelligent findings panel
9. Empty states and loading states
10. Error handling

### Phase 3: Other Pages (Placeholders)
1. Overview Dashboard
2. Code Change Intelligence (Module 6)
3. Duplicate Work Intelligence (Module 7)
4. Knowledge Continuity (Module 8)
5. AI Assistant (Module 9)
6. Documents & Knowledge
7. Activity & Sync History
8. Settings

### Phase 4: Polish & Testing
1. Responsive layout verification
2. Performance optimization
3. Cross-project testing
4. Edge case handling
5. Documentation

---

## 6. API Integration Requirements

### Existing Endpoints (Module 5)
- ✅ `GET /api/projects/{project_id}/requirements`
- ✅ `GET /api/projects/{project_id}/requirements/{id}/trace`
- ✅ `GET /api/projects/{project_id}/coverage`
- ✅ `GET /api/projects/{project_id}/requirements/{id}/suggestions`
- ✅ `POST /api/projects/{project_id}/reviews`
- ✅ `PUT /api/projects/{project_id}/links/{id}/verification`
- ✅ `GET /api/projects/{project_id}/runs`

### New Endpoints Needed

**For multi-project support:**
```
GET /api/projects
→ [{project_id, name, description, created_at, last_sync}, ...]

GET /api/projects/{project_id}
→ {project_id, name, description, created_at, updated_at, 
   requirements_count, commits_count, last_sync}

GET /api/projects/{project_id}/health
→ {database: "ok", last_sync: "2025-01-15T10:30:00"}
```

---

## 7. Project Independence Verification Checklist

- ✅ No hardcoded project IDs in UI code
- ✅ Project selector as primary navigation
- ✅ All API calls parameterized with `project_id`
- ✅ Metrics calculated from API (not hardcoded)
- ✅ Component titles generic (not "Customer Analytics")
- ✅ Empty states when data unavailable (not fake data)
- ✅ Works with projects having different:
  - Requirements count
  - Commit count
  - Test structure
  - Team size
  - Documentation types
- ✅ No assumptions about data (e.g., all requirements have commits)

---

## 8. File Structure Plan

```
app/ui/
├── __init__.py
├── main_app.py                    # Entry point
├── components/
│   ├── __init__.py
│   ├── sidebar.py
│   ├── top_nav.py
│   ├── project_selector.py
│   ├── metrics_cards.py
│   ├── status_badge.py
│   ├── evidence_panel.py
│   ├── search_filter.py
│   ├── empty_states.py
│   ├── loading_states.py
│   └── error_states.py
├── pages/
│   ├── __init__.py
│   ├── overview.py
│   ├── requirement_traceability.py
│   ├── code_change.py
│   ├── duplicate_work.py
│   ├── knowledge_continuity.py
│   ├── ai_assistant.py
│   ├── documents.py
│   ├── activity.py
│   └── settings.py
├── styles/
│   ├── __init__.py
│   ├── colors.py
│   ├── typography.py
│   └── spacing.py
└── utils/
    ├── __init__.py
    ├── api_client.py
    ├── formatters.py
    ├── validators.py
    └── state_management.py
```

---

## Next Steps

1. **Review this architecture** — Does it align with your vision?
2. **Approve the layout** — Should we proceed with this structure?
3. **Confirm API endpoints** — Should I add the project listing endpoints?
4. **Begin Phase 1** — Create foundation components
5. **Then Phase 2** — Implement Requirement Traceability Navigator

---

**Questions for you:**

1. Does this overall architecture match your vision?
2. Should I create the projects listing API endpoint?
3. Any adjustments to the page structure or component organization?
4. Should I start with Phase 1 (foundation) or Phase 2 (Requirement Traceability)?

Wait for your approval before proceeding with implementation.
