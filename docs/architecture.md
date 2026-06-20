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
