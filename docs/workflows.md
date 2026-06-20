# Workflows

## Workflow 1: Requirements Gathering

Implemented files:

- `app/workflows/requirements/state.py`
- `app/workflows/requirements/schemas.py`
- `app/workflows/requirements/nodes.py`
- `app/workflows/requirements/graph.py`
- `app/workflows/requirements/runner.py`
- `app/workflows/requirements/artifact_renderer.py`

Current graph shape:

```text
load_documents
  -> extract_requirements
  -> self_critique_gap_analysis
  -> clarification_interrupt OR render_requirements_artifacts
  -> approval_interrupt
```

Implemented concepts:

- State schema with reducers
- Reflection / self-critique gap analysis
- Conditional route to clarification vs render
- Requirements Markdown and JSON artifacts
- HITL clarification request scaffold
- Approval request scaffold
- Node hooks for SSE and usage tracing

The current implementation uses deterministic extraction so tests are hermetic. LLM-backed extraction can be added behind the same node schemas later.
