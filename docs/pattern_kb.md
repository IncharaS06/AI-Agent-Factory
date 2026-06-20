# Pattern Knowledge Base

The Pattern KB is a global, JWT-protected reference library. It is the only global domain resource.

## Endpoints

- `POST /patterns`
- `POST /patterns/bulk`
- `GET /patterns`
- `GET /patterns/{id}`
- `PATCH /patterns/{id}`
- `DELETE /patterns/{id}`
- `POST /patterns/search`

## Vector Index

Patterns are embedded into the ChromaDB `patterns` collection using:

```text
name + intent + when_to_use + structure + tags
```

## Seed Patterns

Seed data lives in `app/seeds/canonical_patterns.py`. Seeding is idempotent and runs at app startup. It can also be triggered with:

```powershell
python scripts/seed_patterns.py
```
