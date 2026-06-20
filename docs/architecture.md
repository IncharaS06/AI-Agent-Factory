# Architecture

The current implementation provides:

- FastAPI application shell
- Environment-based configuration
- Structured error envelope
- Request context middleware
- JSON logging
- Async SQLite database through SQLAlchemy
- SQLAlchemy models for project-scoped domain resources
- Health endpoint with SQLite and filesystem checks

## Database

Application data uses SQLite at `SQLITE_DB_PATH`, defaulting to:

```text
./data/app.sqlite
```

LangGraph checkpoints will use a separate SQLite database later at `CHECKPOINT_DB_PATH`.


## Local File Storage

`app/services/filestore.py` implements project-scoped filesystem storage. All project files are constrained to:

```text
{DATA_ROOT}/{project_id}/...
```

Path traversal protection is implemented in `app/utils/safe_paths.py`. The FileStore is the only supported abstraction for uploaded documents, generated artifacts, graph renders, and codegen workspaces.


## Vector Store

`app/services/embeddings.py` provides the Sentence Transformers embedding layer.

`app/services/chroma_client.py` provides the local ChromaDB persistent client with collections:

- `documents`
- `patterns`

`app/services/vector_store.py` indexes uploaded document chunks into ChromaDB with mandatory `project_id` metadata.

`app/services/rag.py` exposes project-scoped document retrieval for future workflows.


## LangGraph Infrastructure

Common graph infrastructure is in `app/workflows/common`. The hook layer wraps workflow nodes and is the single observability seam for:

- `node_started` SSE events
- `node_completed` SSE events
- `error` SSE events
- token/cost usage persistence
- structured node latency logging

The workflow graph PNG endpoint is `GET /workflows/{name}/graph.png`. Placeholder PNGs are returned until real compiled graphs are wired in workflow milestones.

## Observability and Traceability

Usage records are written through the node hook layer and exposed by `app/api/usage.py`.

Traceability is synthesized by `app/services/traceability_service.py` from requirements output, planning pattern selections, planning tasks, and generated file paths.
