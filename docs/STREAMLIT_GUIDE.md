# Intelligent Requirement Traceability Navigator

DevContinuity AI's Streamlit UI for viewing requirement coverage, traceability links, and acceptance criteria.

## Getting Started

### Prerequisites

- Python 3.13
- PostgreSQL running with DevContinuity AI database loaded
- All migrations applied (at least `0003`)

### Installation

The Streamlit dependency is already in `requirements.txt`. If you haven't installed it:

```powershell
.\.venv\Scripts\python.exe -m pip install streamlit==1.41.1
```

## Running the Application

### Step 1: Start the API

The Streamlit UI calls the API on `localhost:8000`. Start the FastAPI server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --reload
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Step 2: Start Streamlit

In a new terminal, from the project root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/ui/streamlit_app.py
```

Streamlit will open automatically in your browser at `http://localhost:8501`.

## Tabs Overview

### 📊 Coverage Dashboard

Shows project-wide metrics and a filterable table of all requirements.

**Metrics:**
- Total Requirements
- Implementation Linked (commits/PRs)
- Tests Verified (test cases/results linked)
- Criteria Complete (all acceptance criteria checked)
- Need Review (requirements without a completion review)

**Filters:**
- Implementation status (Found / Missing)
- Test status (Found / Missing)
- Review status (Completed / Pending)

**What each status means:**
- ✅ **Found**: Evidence exists and is verified
- ⚠️ **Incomplete**: Some evidence exists but not all aspects are covered
- ❌ **Missing**: No evidence of this type

### 🔍 Requirement Navigator

Detailed view of a single requirement.

**How to use:**
1. Search by requirement ID (e.g., "REQ-001") or title text
2. Click "Search" or select from results if multiple matches
3. View detailed information:
   - **Basic info**: Priority, status, owner, creation date
   - **Description**: Full text (collapsible)
   - **Coverage Status**: Four indicators showing readiness
   - **Latest Review**: Person who completed it, date, and comments
   - **Linked Engineering Records**: All commits, PRs, tests, and decisions
   - **Suggested Links**: Unlinked commits/tasks that likely implement the requirement

**Evidence Panel:**
For each linked item, you see:
- **Relationship type** (e.g., "implements", "tested by")
- **Origin**: How the link was found (documented, suggested, manual)
- **Verification**: Whether a person confirmed the link
- **Confidence**: For suggested links, how confident the system is (0-100%)
- **Evidence**: Text excerpt showing why the link exists

### ✅ Acceptance Criteria (Future)

This tab will allow:
- View individual acceptance criteria
- Mark each criterion as met or not met
- Add evidence for each check
- See check history and outdated markers
- Track who verified each criterion

Currently a placeholder for Module 5.1.

## Understanding the Coverage Indicators

### Implementation Coverage
**Found**: At least one commit or PR is linked to the requirement.
**Incomplete**: Commits/PRs exist but may not be merged.
**Missing**: No implementation linked yet.

### Testing Coverage
**Found**: At least one test case or test result is linked.
**Incomplete**: Tests exist but results may not be recorded.
**Missing**: No tests linked yet.

### Criteria Coverage
**Found**: All acceptance criteria have been checked and verified (all marked "met").
**Incomplete**: Some criteria are checked or some checks are outdated.
**Missing**: No criteria have been verified yet.

### Verification Coverage
**Found**: All linked items have been verified by a person.
**Incomplete**: Some links are verified, others are still pending review.
**Missing**: No links have been created yet.

## Status Badges

| Badge | Meaning |
|-------|---------|
| ✅ | Found / Verified / Met / Complete |
| ⚠️ | Incomplete / Pending |
| ❌ | Missing / Not Met |
| ✓ Verified | Link confirmed by a person |
| ⏳ Unverified | Link created but not reviewed |
| ✗ Rejected | Link reviewed and rejected |

## Common Workflows

### Review a Requirement's Readiness

1. Go to **Coverage Dashboard**
2. Look at the metrics to see overall status
3. Filter to show only "Missing" implementation or tests
4. Click on a requirement ID to open **Requirement Navigator**
5. Review coverage indicators and linked items
6. See recommended next action in the dashboard

### Find Unlinked Requirements

1. Go to **Coverage Dashboard**
2. Filter by Implementation = "Missing"
3. These requirements have no linked commits or PRs yet
4. Open each one in **Requirement Navigator**
5. Look at "Suggested Links" to find likely implementations

### Verify a Suggested Link

1. Open a requirement in **Requirement Navigator**
2. Scroll to "Suggested Links" section
3. If a link is 95%+ confident, it likely is correct
4. The API endpoint can auto-accept high-confidence suggestions:
   ```powershell
   curl -X POST http://localhost:8000/api/projects/customer-analytics/suggest-links?confidence_threshold=0.90
   ```
5. Refresh the navigator to see the new links

### Track Acceptance Criteria

Coming in Module 5.1:
1. Open a requirement in **Requirement Navigator**
2. Go to **Acceptance Criteria** tab
3. View the individual criteria for the requirement
4. Mark each as "met" or "not met" with evidence
5. See check history and who verified them

## Tips and Troubleshooting

### API is not responding

Make sure the API server is running:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --reload
```

If the port is already in use, specify a different one:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --reload --port 8001
```

Then update the `API_BASE_URL` in `app/ui/streamlit_app.py`:
```python
API_BASE_URL = "http://localhost:8001/api/projects"
```

### Project not found

Make sure:
1. The project ID in the sidebar matches a project in your database
2. Data has been loaded for that project (use the API to check)
3. At least one requirement exists in the project

### Suggestions not appearing

Suggested links only appear for requirements **without documented links** (origin='documented'). If a requirement has any documented links, no suggestions will be shown.

To auto-create suggestions:
```powershell
curl -X POST http://localhost:8000/api/projects/customer-analytics/suggest-links
```

## Architecture

The UI is built with **Streamlit 1.41.1** and communicates with the **FastAPI backend**.

**Files:**
- `app/ui/streamlit_app.py` — Main application (three tabs)
- `app/ui/pages.py` — Shared UI components and helpers
- `app/ui/__init__.py` — Package marker

**Data flow:**
```
Streamlit UI
    ↓ (HTTP requests)
FastAPI API (localhost:8000)
    ↓ (SQL queries)
PostgreSQL Database
```

## Next Steps

### Module 5.1: Acceptance Criteria Tab
- View individual criteria for each requirement
- Mark criteria as met/not met with evidence
- See check history and outdated markers
- Track who verified each criterion

### Module 6: Code Change Intelligence
- Show what changed in each commit/PR
- Display the documented reason (PR description, commit message)
- Link changes to requirements and decisions

### Module 7: Duplicate Work Intelligence
- Semantic search across past solutions
- Find similar requirements and how they were solved
- Reranking with cross-encoder model

### Module 8: Knowledge Continuity
- Evidence-backed handover reports
- Show unfinished work and decisions
- Export handover as PDF or document

## Support

For issues or questions:
1. Check that the API is running and the database is connected
2. Look at the API logs for errors
3. Review the architecture documentation in `docs/ARCHITECTURE.md`
4. Check the learning notes in `learning/module-05.md`
