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
