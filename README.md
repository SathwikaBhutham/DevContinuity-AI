# DevContinuity AI

**Engineering Knowledge & Project Intelligence Platform**

> Status: in development. Module 1 (Project Foundation) is in progress.

DevContinuity AI will connect project requirements, code changes, technical
decisions, past solutions and developer contributions in one place.

## Problems it addresses

1. Knowledge lost when a developer leaves or changes teams.
2. Requirements missed during development.
3. The same problem being investigated more than once.
4. Code changes whose reasons are hard to find.

## Planned features

- **Knowledge Continuity:** evidence-backed handover reports.
- **Requirement Traceability:** links from requirements to code and tests.
- **Duplicate Work Intelligence:** search across past solutions.
- **Code Change Intelligence:** what changed, and the documented reason.

## Setup (Windows PowerShell)

Requires Python 3.13 and Git.

```powershell
git clone https://github.com/SathwikaBhutham/DevContinuity-AI.git
cd DevContinuity-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Then open `.env` and replace the placeholder values with your own.

## Run the tests

```powershell
python -m pytest -v
```

## Demonstration data

Sample data in this project will be fictional and clearly labelled. It will not
describe real employees or companies.
