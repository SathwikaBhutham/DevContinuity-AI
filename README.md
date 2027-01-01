# DevContinuity AI

**Engineering Knowledge & Project Intelligence Platform**

> **Status: v0.9.0-dev - Module 9 Complete**
> 
> ✅ Modules 1-5: Data pipeline, database, traceability intelligence, professional UI  
> ✅ Module 6: Code change tracking and analysis  
> ✅ Module 7: Duplicate work detection with BM25 search  
> ✅ Module 8: Evidence-backed handover reports  
> ✅ Module 9: AI Assistant with local Ollama (Mistral 7B)  
> ⏳ Module 10: Full SaaS Application with UI

DevContinuity AI will connect project requirements, code changes, technical
decisions, past solutions and developer contributions in one place.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the design and the status
of each component.

## Problems it addresses

1. Knowledge lost when a developer leaves or changes teams.
2. Requirements missed during development.
3. The same problem being investigated more than once.
4. Code changes whose reasons are hard to find.

## Module 5: Complete (v0.5.0)

### ✅ Data Collection & Storage
- Collects commits, pull requests, issues, documents and tasks with incremental sync.
- Cleans, deduplicates and maintains version history.
- Records all load attempts with timestamps and error details.

### ✅ Requirement Traceability Intelligence
- **Coverage Analysis:** Implementation, test, criteria and verification coverage per requirement
- **Trace Links:** Everything linked to a requirement with source evidence
- **Suggested Links:** Auto-finds unlinked commits/tasks by requirement ID
- **Missing Evidence Detection:** Identifies gaps (no test, unverified, partial coverage)
- **Acceptance Criteria Tracking:** Criterion-level verification with history

### ✅ Reviews & Decisions
- Requirement completion reviews with evidence
- Link verification decisions (verified/rejected/unverified)
- Full decision history and audit trail

### ✅ Professional UI (Phase 2)
- **Requirement Traceability Navigator** — SaaS-quality interface
  - Coverage metrics dashboard (5 cards)
  - Search & filter by ID, status, priority
  - Requirements list table
  - Requirement details workspace (left/right layout)
  - Linked items grouped by type
  - Suggested links panel
  - Empty states and error handling
- **Professional Theme** — Light, clean, minimal aesthetic
  - Light backgrounds with professional cards
  - Green, amber, red, blue status colors
  - Clean typography and spacing
  - Smooth interactions and hover effects
  - Professional scrollbars and borders

## Module 6: Code Change Intelligence (Foundation)

### ✅ Change Tracking Service
- **What changed:** Track all commits with context (author, size, affected files)
- **Linked changes:** Show commits linked to requirements and decisions
- **Orphaned commits:** Find commits without documented reasons
- **File-level history:** See all changes to a specific file
- **Change statistics:** Overall metrics (total commits, additions/deletions, top authors)
- **Significant changes:** Identify commits with large modifications

### ✅ API Endpoints
- `GET /api/projects/{project_id}/requirements/{requirement_id}/changes` — Commits linked to a requirement
- `GET /api/projects/{project_id}/changes/unlinked` — Orphaned commits without linked reasons
- `GET /api/projects/{project_id}/files/{file_path}/changes` — All commits affecting a file
- `GET /api/projects/{project_id}/changes/stats` — Project-wide change statistics
- `GET /api/projects/{project_id}/changes/significant` — Commits with large modifications

### ✅ Test Coverage
- Tests for requirement-linked changes
- Tests for unlinked changes detection
- All 112 tests passing

## Module 7: Duplicate Work Detection (Foundation)

### ✅ Text Chunking Service
- **Smart chunking:** Split requirements, commits, documents by logical boundaries
- **Context preservation:** Keep metadata (source type, ID, title, authors)
- **Configurable sizing:** Target chunk size ~300-500 words with overlap
- **Support for:** Requirements, commits, documents, decisions, tasks

### ✅ Duplicate Detection Service
- **BM25-like similarity:** Keyword-based matching with TF-IDF-like scoring
- **Jaccard similarity:** Set-based comparison for semantic overlap
- **Title weighting:** 30% title similarity + 70% full-text similarity
- **Stop word filtering:** Ignore common words, focus on meaningful terms
- **Grouping:** Cluster related duplicates into related sets

### ✅ API Endpoints
- `GET /api/projects/{project_id}/requirements/{requirement_id}/duplicates` — Similar requirements (top 20)
- `GET /api/projects/{project_id}/duplicates` — All duplicates with grouping
- `GET /api/projects/{project_id}/duplicates/stats` — Confidence breakdown (high/medium/low)

### ✅ Similarity Scoring
- High confidence: ≥0.8 (very similar titles and descriptions)
- Medium confidence: 0.7-0.8 (significant overlap in content)
- Low confidence: 0.6-0.7 (similar keywords and topics)
- Configurable threshold (default: 0.6)

### ✅ Test Coverage
- Tests for duplicate detection API
- All 113 tests passing

## Module 8: Knowledge Continuity (Foundation)

### ✅ Handover Report Generation
- **Comprehensive reports:** Evidence-backed summary of project status
- **Period filtering:** Customizable lookback (1-365 days, default: 90)
- **Area-specific reports:** Handover reports for specific code areas
- **Automatic generation:** Pull all available intelligence into one view

### ✅ Knowledge Aggregation
- **Completed items:** Requirements with evidence coverage
- **In-progress tracking:** Current work and blockers
- **Open issues:** Items needing attention
- **Evidence counting:** Track evidence items per requirement

### ✅ Lessons & Recommendations
- **Lessons learned:** Extract from review comments
- **Recommendations:** Auto-generated from project state
  - Link unlinked commits for better traceability
  - Add tests for untested requirements
  - Identify high-churn areas for refactoring

### ✅ Contributor Tracking
- **Top contributors:** Who worked on what
- **Expertise mapping:** Team member knowledge distribution
- **Code change metrics:** Additions, deletions, commit counts
- **Activity trends:** Temporal patterns

### ✅ API Endpoints
- `GET /api/projects/{project_id}/handover` — Full handover report (customizable days)
- `GET /api/projects/{project_id}/handover/areas/{file_path}` — Area-specific report
- `GET /api/projects/{project_id}/handover/summary` — Quick summary (one-page view)

### ✅ Test Coverage
- Tests for handover report generation
- Tests for handover summary endpoint
- All 115 tests passing

## Module 9: AI Assistant (Ollama)

### ✅ Local LLM Integration
- **Mistral 7B:** Efficient local model (~5 GB, no cloud dependency)
- **RAG Pipeline:** Retrieval-Augmented Generation for accurate answers
- **Evidence-backed:** Every answer includes citations with sources
- **No API costs:** Runs entirely locally

### ✅ Retrieval System
- **BM25 search:** Find relevant requirements, commits, decisions, documents
- **Context window:** Top 5 chunks per question for context
- **Relevance scoring:** Jaccard similarity + overlap ranking
- **Stop word filtering:** Focus on meaningful terms

### ✅ Answer Generation
- **Ollama integration:** HTTP API to local Mistral model
- **Context building:** Structure retrieved chunks for LLM
- **Citation extraction:** Track which sources provided evidence
- **Error handling:** Graceful fallback if Ollama unavailable

### ✅ API Endpoints
- `POST /api/projects/{project_id}/ask` — Ask a question (returns answer + citations)
- `GET /api/projects/{project_id}/ai/health` — Check if Ollama is running
- `GET /api/projects/{project_id}/ai/info` — Get AI assistant information

### ✅ Test Coverage
- Tests for AI health check
- Tests for AI information endpoint
- All 117 tests passing

### 🚀 How to Use

**Prerequisites:**
- Ollama installed: https://ollama.ai
- Mistral model downloaded: `ollama pull mistral`
- Ollama running: `ollama serve` (on port 11434)

**Example Query:**
```bash
curl -X POST http://localhost:8000/api/projects/customer-analytics/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What authentication methods are implemented?"}'

# Response:
{
  "question": "What authentication methods are implemented?",
  "answer": "Based on the project documentation, several authentication methods...",
  "citations": [
    {
      "source_id": "REQ-001",
      "source_type": "requirement",
      "source_title": "User Authentication",
      "relevance_score": 0.95,
      "excerpt": "Implement secure login flow..."
    }
  ],
  "model": "mistral",
  "generation_time_ms": 2450,
  "retrieval_time_ms": 145
}
```

## Module 10: Full SaaS Application (Planned)

### 📌 **IMPORTANT: UI DESIGN REQUIRED**
Before building the UI for Module 10, **ask the owner for design recommendations:**
- Layout and page structure
- Colors and styling (reference professional SaaS if needed)
- Which features to showcase
- Examples of designs they like

Offer 2-3 short layout options and wait for approval before implementing.

## Setup (Windows PowerShell)

Requires Python 3.13, Git and PostgreSQL 18.

### 1. Install the project

```powershell
git clone https://github.com/SathwikaBhutham/DevContinuity-AI.git
cd DevContinuity-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### 2. Create the database

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -h localhost -U postgres -f scripts\create_database.sql
```

The script asks you to choose passwords for two accounts:

- `devcontinuity_owner` creates and changes tables.
- `devcontinuity_app` is used by the application. Put this password in `.env`
  as `DB_PASSWORD`.

Then create the tables. This asks for the owner password:

```powershell
python -m alembic upgrade head
```

Run the same command after an update that adds a new migration.

## Collect project data

Create a fine-grained GitHub token with read-only access to Contents, Issues and
Pull requests. Put it in `.env` as `GITHUB_TOKEN`, then run:

```powershell
python -m app.ingestion.sync --project customer-analytics --repository owner/name --documents data\sample\customer-analytics\documents --tasks data\sample\customer-analytics\tasks.csv
```

Each source is optional. Running the command again collects only what changed.
Collected data is stored in `data/bronze`, which Git ignores.

## Build the Silver and Gold tables

PySpark runs in Linux. On Windows, use WSL with Ubuntu 24.04 and Java 17:

```bash
sudo apt install -y openjdk-17-jre-headless python3-venv
python3 -m venv ~/.venvs/devcontinuity
source ~/.venvs/devcontinuity/bin/activate
pip install -r requirements-spark.txt
```

Then run the pipeline from the project folder:

```bash
python -m app.processing.pipeline --project customer-analytics --developers data/sample/customer-analytics/developers.csv
```

It cleans the data, checks it, and builds the Gold tables only if there are no
errors. Ask questions in SQL:

```bash
python -m app.processing.query "SELECT requirement_id, status FROM gold_requirements"
```

## Load the results into PostgreSQL

In Windows PowerShell:

```powershell
python -m app.processing.publish --project customer-analytics --name "Customer Analytics"
```

It prints how many rows were added, updated and removed. Running it again
without new data changes nothing.

## Start the API

```powershell
python -m uvicorn app.api.main:app --reload
```

Open <http://127.0.0.1:8000/docs> to try each address. For example,
`GET /api/projects/customer-analytics/requirements/REQ-024/trace` shows
everything linked to a requirement. Press Ctrl + C to stop.

There is no login yet, so run it only on your own computer.

## Run the tests

In Windows, the Spark tests are skipped. In Linux, run
`python -m pytest -m "not integration"` to include them.

```powershell
python -m pytest -v
```

Without a database, run only the unit tests:

```powershell
python -m pytest -m "not integration"
```

## Demonstration data

Sample data in this project will be fictional and clearly labelled. It will not
describe real employees or companies.
