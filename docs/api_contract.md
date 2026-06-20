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
