# AI Agent Factory

Backend-only, local-first AI Agent Factory using FastAPI, SQLite, SQLAlchemy, JWT, local file storage, Sentence Transformers, ChromaDB, Ollama, LangChain, and LangGraph.

## Build Status

- Milestone 0: repository bootstrap and project skeleton.
- Milestone 1: FastAPI foundation, configuration, structured errors, request logging, health endpoint.
- Milestone 2: async SQLite + SQLAlchemy database foundation.
- Milestone 3: JWT authentication with register/login endpoints.
- Milestone 4: JWT-protected project lifecycle API.
- Milestone 5: project-scoped local FileStore.
- Milestone 6: document upload, parsing, sectioning, and chunking.
- Milestone 7: local embeddings and ChromaDB vector store.
- Milestone 8: Agentic Design Patterns Knowledge Base.
- Milestone 9: workflow run manager, SSE replay stream, and HITL foundation.
- Milestone 10: LangGraph common infrastructure, node hooks, usage tracing, graph PNG endpoint.
- Milestone 11: Requirements Gathering workflow with reflection gap analysis and approval HITL scaffold.
- Milestone 12: Planning workflow with pattern selection, research, architecture, task planning, and critic validation.
- Milestone 13: Code generation workflow with developer/reviewer scaffold and bundle artifacts.
- Milestone 14: Usage observability and traceability APIs.
- Milestone 15: End-to-end demo script, sample BRD, graph rendering helper, and manual test docs.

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
feat: add project-scoped local filestore
feat: add document upload and parsing
feat: add local embeddings and chroma vector store
feat: add pattern knowledge base api
feat: add workflow run manager and streaming foundation
feat: add langgraph workflow infrastructure
feat: add requirements gathering workflow
feat: add planning workflow
feat: add code generation workflow
feat: add observability and traceability api
docs: add end-to-end demo guide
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


## Local File Storage

Project-specific files are stored under:

```text
./data/projects/{project_id}/
```

The `FileStore` abstraction requires `project_id` for project-scoped paths and prevents path traversal.

Runtime layout:

```text
data/projects/{project_id}/
├── uploads/
├── documents/
├── runs/
└── graphs/
```


## Document Upload

Upload a document to a project:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/projects/$($project.id)/documents" -Headers $headers -Form @{ kind = "BRD"; file = Get-Item ".\sample_brd.txt" }
```

Check document status:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/documents/$documentId" -Headers $headers
```

Get parsed sections:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/documents/$documentId/sections" -Headers $headers
```

Supported document types for the current local stack:

```text
PDF, DOCX, XLSX, MD, TXT
```

PPTX support requires adding `python-pptx` and will be added if strict PPTX coverage is needed.


## Vector Store and RAG

Uploaded document chunks are indexed into the ChromaDB `documents` collection after parsing. Every indexed chunk contains project-scoped metadata:

```json
{
  "project_id": "...",
  "document_id": "...",
  "section_id": "...",
  "section_title": "...",
  "page": 1,
  "kind": "BRD"
}
```

All document retrieval must filter by `project_id`. The helper lives in:

```text
app/services/rag.py
```

The default embedding provider uses Sentence Transformers. A deterministic hash fallback exists only so tests remain hermetic when model weights are unavailable.


## Pattern Knowledge Base

The Pattern KB is the only global domain resource. It is still JWT-protected for the single-user assignment scope.

Seed canonical patterns manually:

```powershell
python scripts/seed_patterns.py
```

Create a pattern:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/patterns -Headers $headers -ContentType "application/json" -Body '{"name":"Custom Pattern","intent":"Solve a problem","structure":"Agent and tool","when_to_use":"Use when needed","when_not_to_use":"Avoid when simple","prerequisites":"Tools","references":[],"tags":["custom"],"source":"user"}'
```

Search patterns:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/patterns/search -Headers $headers -ContentType "application/json" -Body '{"query":"retrieval citations","tags":["retrieval"],"top_k":8}'
```

Seeded canonical patterns:

```text
ReAct
Reflection
Planner-Executor
Multi-Agent Debate
Router
RAG
Tool-Use
Hierarchical Agents
Critic-Refine
Map-Reduce / Parallel Workers
```


## Run Infrastructure and Streaming

Trigger a placeholder requirements run:

```powershell
$run = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/projects/$($project.id)/workflows/requirements" -Headers $headers -ContentType "application/json" -Body '{"input":{"document_ids":[]}}'
```

Check run status:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($run.run_id)" -Headers $headers
```

Replay persisted SSE events:

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($run.run_id)/events?replay_only=true" -Headers $headers
```

Approve a run through REST fallback:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($run.run_id)/approve" -Headers $headers
```

## WebSocket HITL Protocol

Endpoint:

```text
WS /projects/{project_id}/runs/{run_id}/hitl?token={jwt}
```

Message envelope:

```json
{
  "type": "approval_response",
  "request_id": "uuid",
  "payload": {
    "decision": "approve"
  }
}
```

WebSockets are only for server-initiated HITL prompts and client responses. They are not a chat channel.

Current milestone provides the transport and fallback surfaces. LangGraph `interrupt` resume wiring is added in the workflow milestones.


## LangGraph Infrastructure

Common workflow infrastructure lives under:

```text
app/workflows/common/
```

Key files:

```text
checkpointer.py         SQLite checkpointer factory
graph_config.py        thread_id config helper
hooks.py               pre/post/error node hook wrapper
tool_nodes.py          ToolNode and safe tool error helpers
graph_visualization.py graph PNG rendering/cache helpers
```

Graph PNG endpoint:

```powershell
Invoke-WebRequest -Uri http://127.0.0.1:8000/workflows/requirements/graph.png -OutFile requirements_graph.png
```

Concept map:

```text
Node hooks: app/workflows/common/hooks.py:with_node_hooks
Checkpointing: app/workflows/common/checkpointer.py:get_sqlite_checkpointer
Tool error handling: app/workflows/common/tool_nodes.py:safe_tool_result
Graph PNG: app/api/workflow_graphs.py:get_workflow_graph_png
Token tracing: app/services/usage_tracer.py:TokenTracer
```


## Requirements Gathering Workflow

Trigger requirements gathering after uploading at least one ready document:

```powershell
$requirementsRun = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/projects/$($project.id)/workflows/requirements" -Headers $headers -ContentType "application/json" -Body "{`"input`":{`"document_ids`": [`"$documentId`"]}}"
```

Check run status:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($requirementsRun.run_id)" -Headers $headers
```

Expected status with clear requirements:

```text
awaiting_approval
```

Artifacts are written under:

```text
data/projects/{project_id}/runs/{run_id}/requirements.md
data/projects/{project_id}/runs/{run_id}/requirements.json
```

Approve through REST fallback:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($requirementsRun.run_id)/approve" -Headers $headers
```

If no usable document content is available, the workflow pauses and creates a clarification request. The WebSocket transport can re-send the pending request. Full LangGraph `interrupt`/`Command(resume=...)` wiring is expanded in later workflow refinements.


## Planning Workflow

After approving requirements, trigger planning:

```powershell
$planningRun = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/projects/$($project.id)/workflows/planning" -Headers $headers -ContentType "application/json" -Body '{"input":{}}'
```

Get generated tasks:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($planningRun.run_id)/tasks" -Headers $headers
```

Get cited research log:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($planningRun.run_id)/research" -Headers $headers
```

Artifacts are written under:

```text
data/projects/{project_id}/runs/{run_id}/selected_patterns.md
data/projects/{project_id}/runs/{run_id}/research_log.json
data/projects/{project_id}/runs/{run_id}/architecture.md
data/projects/{project_id}/runs/{run_id}/task_list.json
```


## Code Generation Workflow

After approving a planning run, trigger code generation:

```powershell
$codegenRun = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/projects/$($project.id)/workflows/codegen" -Headers $headers -ContentType "application/json" -Body '{"input":{}}'
```

Download generated bundle:

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($codegenRun.run_id)/artifacts" -Headers $headers -OutFile bundle.zip
```

Artifacts are written under:

```text
data/projects/{project_id}/runs/{run_id}/workspace/
data/projects/{project_id}/runs/{run_id}/MANIFEST.json
data/projects/{project_id}/runs/{run_id}/bundle.zip
```

The current deterministic developer writes implementation notes per task. The developer/reviewer boundaries are ready for an Ollama-backed code generator in later refinements.


## Observability and Traceability

Get per-run usage:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/runs/$($planningRun.run_id)/usage" -Headers $headers
```

Get project traceability:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/projects/$($project.id)/traceability" -Headers $headers
```

Traceability maps:

```text
document section -> requirement
requirement -> selected pattern
requirement -> task
task -> generated file
```


## End-to-End Demo Script

Start the API first:

```powershell
uvicorn app.main:app --reload
```

Then run the full local deterministic pipeline in another terminal:

```powershell
python scripts/run_pipeline.py --bundle-out demo_bundle.zip
```

The script uses:

```text
tests/samples/sample_brd.md
```

It performs:

```text
register/login -> project -> document upload -> requirements -> approve -> planning -> approve -> codegen -> bundle download -> traceability -> final approval
```

Render graph PNG placeholders:

```powershell
python scripts/render_graphs.py
```

Reset local runtime data:

```powershell
python scripts/reset_local_data.py
python scripts/init_db.py
python scripts/seed_patterns.py
```

Manual test guide:

```text
docs/manual_test.md
```
