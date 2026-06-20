# WebSocket HITL Protocol

Endpoint:

```text
WS /projects/{project_id}/runs/{run_id}/hitl?token={jwt}
```

WebSockets are used only for HITL request/response traffic. They are not a chat channel.

## Envelope

Every message uses:

```json
{
  "type": "approval_response",
  "request_id": "uuid",
  "payload": {}
}
```

Supported message types:

- `clarification_request`
- `clarification_response`
- `approval_request`
- `approval_response`
- `clarification_failed`
- `run_completed`
- `error`
- `ping`
- `pong`

## Error Semantics

The client must not send unsolicited messages. If no HITL request is pending, the server sends an `error` envelope and closes the socket.

Close codes used by this local implementation:

- `4401`: missing/invalid token
- `4403`: project not accessible
- `4404`: run not found
- `4409`: replaced by another subscriber

LangGraph `Command(resume=...)` integration is added in workflow milestones.
