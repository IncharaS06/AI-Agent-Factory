# AI Agent Factory

Backend-only, local-first AI Agent Factory using FastAPI, SQLite, SQLAlchemy, JWT, local file storage, Sentence Transformers, ChromaDB, Ollama, LangChain, and LangGraph.

## Build Status

- Milestone 0: repository bootstrap and project skeleton.
- Milestone 1: FastAPI foundation, configuration, structured errors, request logging, health endpoint.
- Milestone 2: async SQLite + SQLAlchemy database foundation.
- Milestone 3: JWT authentication with register/login endpoints.
- Milestone 4: JWT-protected project lifecycle API.

## Local Setup — Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
python scripts/init_db.py
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/healthz
```

## Authentication

Register:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/auth/register -ContentType "application/json" -Body '{"email":"user@example.com","password":"super-secret-password"}'
```

Login:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/auth/login -ContentType "application/json" -Body '{"email":"user@example.com","password":"super-secret-password"}'
```

## Test and Lint

```powershell
ruff check .
pytest
```

## Check Database Data

Initialize the database:

```powershell
python scripts/init_db.py
```

List tables and row counts:

```powershell
python scripts/inspect_db.py
```

Or with the SQLite CLI:

```powershell
sqlite3 .\data\app.sqlite
.tables
SELECT * FROM users;
.quit
```

## Git History So Far

```powershell
git log --oneline
```

Expected commits:

```text
chore: bootstrap backend project structure
feat: add fastapi application foundation
feat: add async sqlite database setup
feat: add jwt authentication
feat: add project lifecycle api
```

## Project Rules

- Project-specific resources must live under `/projects/{project_id}/...`.
- Pattern KB is the only global domain resource.
- WebSockets are only for HITL, not chat.
- SSE is used for one-way run progress.


## Project Lifecycle

All project endpoints require JWT bearer authentication.

Create a project:

```powershell
$headers = @{ Authorization = "Bearer $token" }
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/projects -Headers $headers -ContentType "application/json" -Body '{"name":"Demo Project","description":"End-to-end demo"}'
```

List projects:

```powershell
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:8000/projects -Headers $headers
```
