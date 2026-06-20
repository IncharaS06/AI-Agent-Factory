# AI Agent Factory

Backend-only, local-first AI Agent Factory using FastAPI, SQLite, SQLAlchemy, JWT, local file storage, Sentence Transformers, ChromaDB, Ollama, LangChain, and LangGraph.

## Build Status

- Milestone 0: repository bootstrap and project skeleton.

## Local Setup — Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

## Test and Lint

```powershell
ruff check .
pytest
```

## Project Rules

- Project-specific resources must live under `/projects/{project_id}/...`.
- Pattern KB is the only global domain resource.
- WebSockets are only for HITL, not chat.
- SSE is used for one-way run progress.
