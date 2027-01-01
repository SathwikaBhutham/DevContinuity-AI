# Architecture

**Status key:** **Built (v0.5.0)** — Modules 1-5 complete with professional UI. **Planned** — Modules 6-10 designed but not written yet.

## 1. Purpose and users

DevContinuity AI links requirements, code changes, decisions and past solutions
so that project knowledge survives team changes.

| User | Main question |
|---|---|
| New developer | What was done here, and why? |
| Developer | Has this problem been solved before? |
| Team lead | Which requirements lack code or tests? |

## 2. Current status

| Component | Location | Status |
|---|---|---|
| Settings loader | `app/config.py` | Built |
| Engine, connection pool, transactions | `app/database/connection.py` | Built |
| Database, `core` schema, owner and app roles | `scripts/create_database.sql` | Built |
| Tests for the components above | `tests` | Built |
| Ingestion from GitHub, documents and task files | `app/ingestion` | Built. Each sync run is recorded in a file, so it works without the database |
| Silver, quality checks and Gold | `app/processing` | Built |
| ORM models, migrations, repositories | `app/database`, `migrations` | Built |
| Load job from the lake to PostgreSQL | `app/processing/publish.py` | Built |
| Requirement trace, reviews and run history | `app/services` | Built |
| **Module 5: Requirement Traceability** | `app/services/coverage.py`, `app/services/suggestions.py` | **Built** |
| Coverage analysis (implementation, test, criteria, verification) | `app/services/coverage.py` | Built |
| Missing evidence detection | `app/database/models.py` `MissingEvidenceFinding` | Built |
| Suggested links by ID matching | `app/services/suggestions.py` | Built |
| Acceptance criteria tracking | `app/database/models.py` `AcceptanceCriteriaCheck` | Built |
| Coverage and traceability API | `app/api/coverage.py` | Built |
| **Module 5 UI: Professional Theme** | `app/ui/components/theme.py`, `.streamlit/config.toml` | **Built (v0.5.0)** |
| Light theme configuration | `.streamlit/config.toml` | **Built** |
| Custom CSS styling | `app/ui/components/theme.py` | **Built** |
| **Module 6: Code Change Intelligence** | `app/services/change_intelligence.py`, `app/api/changes.py` | **Built (v0.6.0 in progress)** |
| Change tracking service | `app/services/change_intelligence.py` | **Built** |
| Change analysis API endpoints | `app/api/changes.py` | **Built** |
| Tests for change intelligence | `tests/test_api.py` | **Built** |
| **Module 7: Duplicate Work Intelligence** | `app/services/chunking.py`, `app/services/duplicate_detection.py`, `app/api/duplicates.py` | **Built (v0.7.0)** |
| Text chunking service | `app/services/chunking.py` | **Built** |
| Duplicate detection service | `app/services/duplicate_detection.py` | **Built** |
| BM25-like similarity scoring | `app/services/duplicate_detection.py` | **Built** |
| Duplicate detection API endpoints | `app/api/duplicates.py` | **Built** |
| Tests for duplicates | `tests/test_api.py` | **Built** |
| **Module 8: Knowledge Continuity** | `app/services/handover.py`, `app/api/handover.py` | **Built (v0.8.0)** |
| Handover report generation | `app/services/handover.py` | **Built** |
| Evidence aggregation & analysis | `app/services/handover.py` | **Built** |
| Lessons learned extraction | `app/services/handover.py` | **Built** |
| Recommendations & insights | `app/services/handover.py` | **Built** |
| Handover API endpoints | `app/api/handover.py` | **Built** |
| Tests for handover | `tests/test_api.py` | **Built** |
| **Module 9: AI Assistant (Ollama)** | `app/services/ai_assistant.py`, `app/api/assistant.py` | **Built (v0.9.0-dev)** |
| Local LLM with Mistral 7B | `app/services/ai_assistant.py` | **Built** |
| RAG pipeline (retrieval + generation) | `app/services/ai_assistant.py` | **Built** |
| Citation tracking & evidence | `app/services/ai_assistant.py` | **Built** |
| Ollama integration | `app/services/ai_assistant.py` | **Built** |
| Q&A API endpoints | `app/api/assistant.py` | **Built** |
| Ollama health check | `app/api/assistant.py` | **Built** |
| Tests for AI assistant | `tests/test_api.py` | **Built** |
| **Module 10: Full SaaS Application** | | Planned |
| Module 7: Duplicate Work Intelligence | | Planned |
| Module 8: Knowledge Continuity | | Planned |
| Module 9: AI Assistant (Ollama) | | Planned |
| Module 10: Full SaaS Application | | Planned |

## 3. High-level architecture

```mermaid
flowchart TB
    SRC[GitHub, documents, task files] --> ING[Ingestion]

    subgraph LAKE[Data lake: files]
        B[Bronze: raw] --> S[Silver: cleaned]
        S --> G[Gold: analytical]
    end

    ING --> B
    S -->|entities| LOAD[Load job]
    G -->|summaries| LOAD
    LOAD --> PG[(PostgreSQL)]

    S -->|cleaned text| PREP[Retrieval preparation]
    PREP -->|chunks and metadata| PG
    PREP -->|embeddings| VEC[(FAISS index)]

    PG --> SVC[Services]
    VEC --> SVC
    SVC <--> LLM[Ollama: local LLM]
    SVC --> API[FastAPI]
    API --> UI[Streamlit]
```

Retrieval preparation reads cleaned text from **Silver, not Gold**. A commit
message or design document is searchable even if no Gold table uses it.

### Data lake and operational database

| | Data lake | PostgreSQL |
|---|---|---|
| Holds | Raw, cleaned and analytical datasets | Current application state |
| Examples | API responses, change history, activity trends | Entities, links, verification, feedback, job runs |
| Written by | Ingestion and processing jobs | Load job and application services |
| Read by | Processing jobs | The application |
| If lost | Bronze must be restored from backup or re-ingested | Must be restored from backup |

**Ownership rule:** imported fields come from the lake and may be refreshed.
Data entered by people, such as verification decisions and feedback, belongs to
PostgreSQL. The load job must never overwrite it.

### Load job (Built)

- Everything is saved in one transaction, so readers never see half of a load.
- Only changed rows are written. Loading the same data twice changes nothing.
- A row that disappears from the lake is marked with `removed_at`, not deleted.
- Each load is recorded in `import_runs`, in a separate transaction. A failed
  load is undone, but its record and reason remain.

### PostgreSQL tables (Built)

| Table | One row for each |
|---|---|
| `projects`, `developers`, `requirements`, `tasks` | Project, person, requirement, task |
| `commits`, `commit_files`, `pull_requests`, `issues` | Item from GitHub |
| `documents`, `decisions` | Document, and technical decision in it |
| `relationships` | Link between two items |
| `relationship_evidence` | Text that shows why a link exists |
| `requirement_reviews` | A person's decision about a requirement |
| `import_runs` | Attempt to load a project |

Imported tables use `project_id` and the item's own ID as the key. The app role
cannot change or delete reviews, and cannot delete run history.

## 4. Ingestion and Medallion flow

```mermaid
flowchart LR
    API[Source] --> F[Fetch pages with retry]
    F --> V{Response valid?}
    V -->|yes| B[Append to Bronze]
    V -->|no| E[Record failure]
    B --> C[Advance sync cursor]
    B --> S[Silver: clean and deduplicate]
    S --> Q{Quality checks pass?}
    Q -->|yes| G[Gold and load job]
    Q -->|no| R[Quarantine with reason]
```

| Layer | Responsibility |
|---|---|
| Bronze | Original records plus ingestion metadata. Append-only |
| Silver | One current, cleaned version of each record, with extracted requirement IDs |
| Gold | Analytical datasets, such as requirement status and developer activity |

### Tables

| Silver table | One row for each |
|---|---|
| `developers`, `tasks`, `requirements` | Person, task, requirement |
| `documents` | Page or heading of a document |
| `commits`, `commit_files` | Commit, and file changed in it |
| `pull_requests`, `pull_request_commits` | Pull request, and commit in it |
| `issues` | Issue |
| `requirement_mentions` | Place where a requirement ID appears, with the text as evidence |
| `quarantine`, `quality_results` | Rejected row, and result of a check |

| Gold table | Question |
|---|---|
| `requirements` | Which requirements have code and tests, and which need review? |
| `developer_activity` | What did each person do, and what is unfinished? |
| `code_changes` | What changed, who changed it, and why? |
| `decisions` | What was decided, and what else was considered? |
| `open_issues` | Which problems are not solved? |
| `knowledge_gaps` | What is missing or unexplained? |

### Requirement status

The first rule that fits is used.

| Status | Rule |
|---|---|
| `needs_review` | A task is done but no code is linked, or the requirement changed after the code |
| `evidence_complete` | Merged code and a test |
| `not_tested` | Merged code without a test |
| `in_progress` | An open pull request or an active task |
| `not_started` | None of these |

Gold never reports `completed`. Only a person can confirm that a test covers the
acceptance criteria. That decision is stored as a review (section 8).

### Updating

- The pipeline does nothing when Bronze, the developer list and the code are
  unchanged since the last successful run.
- Otherwise it recalculates the project and merges only changed rows.
- An error in a quality check stops the run before Gold is changed.
- Developer identities come from a reference file, not from Bronze.

### Reliability

| Capability | Design |
|---|---|
| Pagination | Follow the next-page links that GitHub returns until none remain |
| Rate limits | Read the limit headers and wait until the reset time |
| Retry | Exponential backoff with random jitter, for temporary errors only |
| Incremental sync | One saved cursor per project and source type, with a small time overlap |
| Idempotency | Running the same sync twice leaves the same result |
| Duplicate prevention | Unique key: `project_id`, `source_type`, `source_id` |
| Changed records | A new content hash adds a Bronze version. Silver keeps the latest |
| Recovery | The cursor advances only after Bronze is written, so a failed run resumes safely |

### Provenance

Every record keeps `project_id`, `source_type`, `source_id`, `source_url` where
available, `source_updated_at`, `ingested_at`, `content_hash` and `run_id`.

A run ends as `succeeded`, `partial` or `failed`. The application shows when a
project's latest sync was partial or failed, so incomplete data is never
presented as complete.

## 5. Retrieval and RAG

### Preparation (runs after each sync)

```mermaid
flowchart LR
    S[Silver text] --> C[Extract and clean]
    C --> K[Split into chunks]
    K --> M[(PostgreSQL: chunk text and metadata)]
    K --> E[Sentence Transformers]
    E --> F[(FAISS: embeddings)]
    K --> W[BM25 keyword index]
```

Sources: commits, pull requests, issues, review comments, technical decisions
and uploaded documents. Chunks follow natural boundaries, such as a document
heading or a single comment, instead of a fixed length alone.

### Answering a question

```mermaid
flowchart LR
    Q[Question] --> R{Question type}
    R -->|structured| SQL[Repository query]
    R -->|knowledge| SEM[Semantic search]
    R -->|knowledge| KEY[BM25 search]
    SEM --> RRF[Reciprocal Rank Fusion]
    KEY --> RRF
    RRF --> CE[Cross-Encoder reranking]
    CE --> EV{Enough evidence?}
    SQL --> LLM[Ollama]
    EV -->|yes| LLM
    EV -->|no| NO[State what is missing]
    LLM --> A[Answer with citations]
```

Questions such as "Which requirements are incomplete?" go directly to
PostgreSQL, because search cannot count or filter reliably.

### Chunk metadata

| Field | Purpose |
|---|---|
| `chunk_id` | Links a FAISS vector to its text and source |
| `project_id`, `repository` | Filtering and access control |
| `source_type`, `source_id` | Identifies the commit, PR, issue, decision or document |
| `file_path`, `author_id` | Stored where available |
| `source_url`, `source_updated_at` | Citations and recency |
| `content_hash`, `embedding_model` | Re-embed only when the text or model changes |

### FAISS and PostgreSQL

- **FAISS** stores embeddings and `chunk_id` values only.
- **PostgreSQL** stores chunk text, metadata and source relationships.
- The FAISS and BM25 indexes are derived data. Both can be rebuilt from
  PostgreSQL at any time.
- `pgvector` is a possible future replacement for FAISS, for example if keeping
  two stores in sync becomes a problem. The two will not be used together.

### Answer rules

1. Use only the retrieved evidence, and cite the source of each claim.
2. Check that every cited `chunk_id` was actually retrieved.
3. Label inferred explanations as inferred.
4. Treat retrieved text as data. Instructions inside a document are not followed.

## 6. Application layers

```mermaid
flowchart LR
    UI[Streamlit] --> A[API routes]
    A --> S[Services]
    S --> R[Repositories]
    R --> D[Database layer]
    D --> PG[(PostgreSQL)]
```

| Layer | Responsible for | Must not |
|---|---|---|
| API routes | HTTP requests, validation, responses | Contain business logic or SQL |
| Services | Business rules and intelligence | Contain SQL |
| Repositories | Queries and saving data | Make business decisions |
| Database | Engine, sessions, ORM models | Know about business rules |

### Dependency rules

1. The frontend calls the API. It never queries the database directly.
2. Each layer calls only the layer below it, and repositories work inside the
   caller's transaction. The API opens one per request and saves it before it
   answers. Jobs open their own with `session_scope`.
3. PostgreSQL queries live in repositories. The exceptions are migrations, the
   setup script and the connection health check.
4. Only `app/database` creates engines and sessions.
5. Only `app/config.py` reads environment variables.
6. Bronze records are never edited. Silver and Gold are rebuilt from them.
7. Processing jobs may use Spark SQL on lake files, but write to PostgreSQL only
   through repositories.

### API (Built)

All addresses except health start with `/api/projects/{project_id}`.

| Address | Purpose |
|---|---|
| `GET /requirements` | List requirements, optionally by evidence status |
| `GET /requirements/{requirement_id}/trace` | Everything linked to a requirement, with evidence |
| `GET /coverage` | **Module 5:** Implementation, test, criteria and verification coverage for all requirements |
| `GET /requirements/{requirement_id}/suggestions` | **Module 5:** Suggested links for requirements without documented evidence |
| `POST /suggest-links` | **Module 5:** Auto-create high-confidence suggested links |
| `POST /requirements/{requirement_id}/reviews` | Record a person's review |
| `PUT /links/{relationship_id}/verification` | Confirm or reject a link, or undo that |
| `GET /runs` | Latest data loads |
| `GET /health/live`, `GET /health/ready` | Is the program running, and can it reach the database? |

A trace follows links up to three steps from the requirement and ignores
rejected links.

## 7. Intelligence modules

| Module | Built | Uses | Produces |
|---|---|---|---|
| **Module 5: Requirement Traceability** | **v0.5.0** | Requirements, commits, PRs, tasks, test cases | Coverage analysis, missing evidence findings, suggested links |
| Module 6: Code Change Intelligence | Planned | Commits, diffs, PRs, decisions | What changed and why |
| Module 7: Duplicate Work Intelligence | Planned | Retrieval over past fixes, issues and documents | Similar solutions with semantic reranking |
| Module 8: Knowledge Continuity | Planned | Activity, open work, decisions, gaps | Evidence-backed handover reports |
| Module 9: AI Assistant | Planned | All above + local LLM (Ollama) | Answers with citations |

Module 5 (Requirement Traceability) builds:
- **Coverage service:** Analyzes implementation (code linked?), testing (tests linked?), acceptance criteria (verified?), and evidence (verified?).
- **Missing evidence findings:** Auto-detects gaps like "no test linked", "implementation unverified", "partial criteria coverage".
- **Suggested links:** Finds unlinked commits and tasks by requirement ID matching. Module 7 will add semantic matching.
- **Acceptance criteria checks:** Tracks individual criterion verification with history, and marks checks outdated when requirements change.

All modules use the same entities, relationships and retrieval services. None keeps a private copy of the data.

## 8. Evidence and relationships

Relationships connect requirements, tasks, commits, pull requests, decisions,
test cases and developers.

| Field | Meaning |
|---|---|
| `relationship_type` | For example `implemented_by` or `tested_by` |
| `origin` | How the link was found |
| `confidence` | 0 to 1 for suggested links. Empty when not applicable |
| `verification_status` | `unverified`, `verified` or `rejected` |
| `verified_by`, `verified_at` | Who checked it, and when |
| `created_at`, `updated_at` | Record history |

Each relationship has one or more **evidence** records holding a short excerpt
and a source reference.

### Origin and verification are separate

| Origin | Example | Starts as |
|---|---|---|
| `documented` | A PR description contains `REQ-024` | `unverified` |
| `suggested` | Semantic matching finds similar text | `unverified` |
| `manual` | A person creates the link | `verified` |

A person can verify or reject any link without losing how it was first found.
Rejected links are kept so they are not suggested again.

### Reviews (Built)

- A review says `completed` or `not_completed`, with a name and an optional
  comment. Reviews are only added, so earlier ones remain as history.
- Completing a requirement without full evidence needs a comment.
- A review never changes the evidence status. Both are shown.
- A review is marked `outdated` when the code or the requirement changed after it.

**Current limits:**

- There is no login, so the name is what the person typed, not proof of identity.
- A link keeps only its latest decision, not a history.
- Rejecting a link does not recalculate the evidence status.

### Rules

1. A documented reference proves that someone stated a link. It does not prove
   that the work is finished.
2. Semantic similarity alone never proves implementation or testing.
3. A requirement is completed only when its implementation **and** test evidence
   has been verified against its acceptance criteria.
4. If a requirement changes after verification, it returns to review.
5. When evidence is missing or conflicting, the system says so.

## 9. Security

| Area | MVP | Before multiple users |
|---|---|---|
| Access | Single user, services listen on `localhost` only | Login and roles |
| Project isolation | Every repository query requires a `project_id` | Project membership checked in services and before retrieval |
| GitHub token | Read-only, limited to chosen repositories, kept in `.env` | Encrypted secret storage and rotation |
| Secrets | `.env` ignored by Git (**Built**) | Managed secret store |
| Database | App role cannot create or drop tables (**Built**) | Separate read-only role for reporting |
| Uploads | Check type, size and file name. Never execute content | Malware scanning |
| Logs | IDs and counts only. No tokens, passwords or document text | Access audit log |

- **Confidential code:** embeddings and answers are generated locally, so source
  content is not sent to an external AI service.
- **Employee information:** contribution data supports handovers. It is not used
  to score or rank people.
- **Public demonstrations** use fictional data only.

## 10. Observability

| What | How |
|---|---|
| Application logs | Structured logs with a `run_id` or `request_id` |
| Sync from sources | One file per run: status, start, end, counts, errors (**Built**) |
| Load into PostgreSQL | The `import_runs` table: status, start, end, changes, error (**Built**) |
| Data quality | Quarantined records with reasons |
| API errors | Logged with the request ID. Users see a safe message |
| Retrieval and LLM | Retrieved chunk IDs, scores, model name and duration |
| Metrics | Job duration, response time and failure counts |
| Health | `/health/live`: the process is running. `/health/ready`: the database responds (**Built**) |

A sync `run_id` stays with each Bronze record. A load has its own number, and the
two are not connected yet. The MVP uses logs and PostgreSQL tables, not
a separate monitoring platform.

## 11. Technology decisions

| Decision | Reason | Trade-off |
|---|---|---|
| One application, not microservices | All features share the same data | Parts cannot be scaled separately |
| PostgreSQL | Relational links, recursive queries, JSONB | Needs a running server |
| Sync runs in files, loads in a table | Collecting data works when the database is off | Run history is in two places |
| Separate owner and app roles | The app cannot change or drop tables | Two passwords to manage |
| Synchronous database access | Simpler code and easier debugging | A thread waits during each query |
| PySpark and Delta Lake | Versioned tables and merges, and a path to larger data | More setup than demonstration volumes need |
| Spark in WSL, not Windows | Saving files on Windows needs unofficial programs | Two environments to maintain |
| FAISS | Fast, free and runs locally | Must be kept in sync with PostgreSQL |
| Hybrid search with reranking | Finds both similar meaning and exact IDs | Slower than a single search |
| Local LLM through Ollama | No API cost, data stays local | Quality and speed depend on hardware |

**Synchronous access and concurrency:** synchronous access does not itself set a
limit on simultaneous requests. Actual concurrency depends on server workers and
threads, the connection pool (currently 5 connections plus 5 overflow per
process) and the workload. Async access would be reconsidered only if
measurements show that waiting threads are the bottleneck.

## 12. Open decisions

| Question | Options | Decide by |
|---|---|---|
| How are deleted GitHub records detected? Incremental sync does not see them | Accepted as a limitation for now | Revisit after Module 10 |
| How large is the sync overlap window? | Decided: 10 minutes | Done |
| Where are quarantined records stored? | Decided: a Delta table | Done |
| How do `Implemented` and `Not tested` differ? The planned meanings overlap | Decided: merged into `not_tested` | Done |
| Who may verify evidence? | For now, anyone using the app. Team leads only is possible after login exists | Module 10 |
| Which embedding model and chunk size? | Compare on evaluation questions | Module 7 |
| One FAISS index per project, or one shared index? | Per project isolates access. Shared is simpler | Module 7 |
| Which Ollama model? | Depends on available memory and evaluation | Module 9 |
| Which login method? | Decide when multiple users are needed | Module 10 |
