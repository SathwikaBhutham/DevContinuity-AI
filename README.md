# DevContinuity AI

**Engineering Knowledge & Project Intelligence Platform**

> Status: in development. Foundation, data pipeline, database and traceability 
> API (Modules 1-5) are built. Intelligent UI and knowledge features (Modules 6-10) 
> are planned.

DevContinuity AI will connect project requirements, code changes, technical
decisions, past solutions and developer contributions in one place.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the design and the status
of each component.

## Problems it addresses

1. Knowledge lost when a developer leaves or changes teams.
2. Requirements missed during development.
3. The same problem being investigated more than once.
4. Code changes whose reasons are hard to find.

## What works today

### Data Collection & Storage
- Collects commits, pull requests, issues, documents and tasks, with incremental sync.
- Cleans and checks the data, deduplicates, and maintains version history.
- Records every data load attempt, even failed ones, with timestamps and error details.

### Requirement Traceability (Module 5)
- **Coverage Analysis:** Shows implementation coverage (commits/PRs), test coverage, acceptance criteria verification and evidence verification for each requirement.
- **Trace Links:** Returns everything linked to a requirement (up to 3 steps deep), with source evidence.
- **Suggested Links:** Auto-finds unlinked commits and tasks by requirement ID matching.
- **Missing Evidence Detection:** Identifies gaps such as "no test linked" or "implementation unverified".
- **Acceptance Criteria Checks:** Tracks individual criterion verification with history and outdated markers.

### Reviews & Decisions
- Records people's requirement completion reviews (with/without evidence) and keeps history.
- Tracks link verification decisions (verified, rejected, unverified).
- All decisions kept when data is reloaded.

## Planned features

- **Duplicate Work Intelligence:** Search across past solutions with embeddings and semantic reranking.
- **Code Change Intelligence:** Explains what changed and why, linked to requirements and decisions.
- **Knowledge Continuity:** Evidence-backed handover reports showing open work and decisions.
- **AI Assistant:** Answers questions with citations from code, documents and decisions.
- **Intelligent UI:** Streamlit dashboard with coverage views, evidence panels and actionable findings.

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
