# SSE Events

Endpoint:

```text
GET /projects/{project_id}/runs/{run_id}/events
```

Events are persisted to `run_events` and replayable using `Last-Event-ID`.

Current event types include:

- `run_created`
- `run_resumed`
- `approval_requested`
- `clarification_answered`
- `run_approved`
- `run_rejected`

SSE payload format:

```text
id: {event_id}
event: {event_type}
data: {json}
```
