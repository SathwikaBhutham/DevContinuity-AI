# DevContinuity AI

**Engineering Knowledge & Project Intelligence Platform**

> **Status: v0.7.0-dev - Module 7 Foundation Complete**
> 
> ✅ Modules 1-5: Data pipeline, database, traceability intelligence, professional UI  
> ✅ Module 6: Code change tracking and analysis  
> ✅ Module 7 (Foundation): Duplicate work detection with BM25 search  
> ⏳ Modules 8-10: Knowledge Continuity, AI Assistant, Full Application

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

## Modules 8-10 (Planned)

| Module | Feature | Status |
|--------|---------|--------|
| 8 | Knowledge Continuity | Planned |
| 9 | AI Assistant (Ollama) | Planned |
| 10 | Full SaaS Application | Planned |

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
