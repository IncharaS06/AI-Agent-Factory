# API Contract

Current endpoints:

## `GET /healthz`

Returns application status and dependency checks.

Example response:

```json
{
  "status": "ok",
  "app_name": "AI Agent Factory",
  "app_version": "0.1.0",
  "environment": "dev",
  "checks": {
    "sqlite": "ok",
    "filesystem": "ok"
  }
}
```


## `POST /auth/register`

Creates a single-user account for local/dev usage.

Request:

```json
{
  "email": "user@example.com",
  "password": "super-secret-password"
}
```

## `POST /auth/login`

Returns a JWT bearer token.

Request:

```json
{
  "email": "user@example.com",
  "password": "super-secret-password"
}
```

Response:

```json
{
  "access_token": "...",
  "token_type": "bearer",
  "expires_in_seconds": 86400,
  "user": {
    "id": "...",
    "email": "user@example.com",
    "is_active": true
  }
}
```


## `POST /projects`

Creates a project for the current authenticated user. Requires `Authorization: Bearer <token>`.

Request:

```json
{
  "name": "Demo Project",
  "description": "End-to-end demo"
}
```

## `GET /projects`

Lists projects owned by the current authenticated user.

## `GET /projects/{project_id}`

Returns one owned project. If the project does not exist or belongs to another user, returns `404`.

## `PATCH /projects/{project_id}`

Updates project name, description, or status. If the project does not exist or belongs to another user, returns `404`.


## `POST /projects/{project_id}/documents`

Uploads a BRD/PRD/TRD/other document. Requires `Authorization: Bearer <token>`.

Multipart form fields:

- `file`: PDF, DOCX, XLSX, MD, or TXT
- `kind`: `BRD`, `PRD`, `TRD`, or `other`

Returns `202 Accepted` for a new upload and starts a background parse job. Returns `200 OK` if the same content hash already exists in the project.

## `GET /projects/{project_id}/documents/{document_id}`

Returns parse status, section count, and chunk count. A document outside the path project returns `404`.

## `GET /projects/{project_id}/documents/{document_id}/sections`

Returns the parsed document outline.


## Pattern Knowledge Base

All Pattern KB endpoints require `Authorization: Bearer <token>`.

### `POST /patterns`

Creates one pattern.

### `POST /patterns/bulk`

Creates many patterns from a JSON array. Existing names are returned unchanged, making bulk seeding idempotent.

### `GET /patterns`

Lists active patterns.

### `GET /patterns/{id}`

Returns one active pattern.

### `PATCH /patterns/{id}`

Updates one pattern and increments its version.

### `DELETE /patterns/{id}`

Soft-deletes one pattern.

### `POST /patterns/search`

Search request:

```json
{
  "query": "retrieval citations",
  "tags": ["retrieval"],
  "top_k": 8
}
```


## Workflow Run Foundation

### `POST /projects/{project_id}/workflows/requirements`

Creates a placeholder requirements workflow run and returns `202 Accepted`.

### `POST /projects/{project_id}/workflows/planning`

Creates a placeholder planning workflow run and returns `202 Accepted`.

### `POST /projects/{project_id}/workflows/codegen`

Creates a placeholder codegen workflow run and returns `202 Accepted`.

### `GET /projects/{project_id}/runs`

Lists project-scoped runs. Optional query: `status`.

### `GET /projects/{project_id}/runs/{run_id}`

Returns run status, current node, token/cost totals, and last error.

### `GET /projects/{project_id}/runs/{run_id}/events`

Streams SSE events. Events are persisted to `run_events` for replay.

### `POST /projects/{project_id}/runs/{run_id}/approve`

REST fallback for approval.

### `POST /projects/{project_id}/runs/{run_id}/reject`

REST fallback for rejection with feedback.

### `POST /projects/{project_id}/runs/{run_id}/clarifications`

REST fallback for clarification answers.
