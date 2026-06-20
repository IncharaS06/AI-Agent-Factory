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

## Workflow 2: Combined Project & Code Planning

Implemented files:

- `app/workflows/planning/state.py`
- `app/workflows/planning/schemas.py`
- `app/workflows/planning/nodes.py`
- `app/workflows/planning/graph.py`
- `app/workflows/planning/runner.py`
- `app/workflows/planning/artifact_renderer.py`

Current graph shape:

```text
load_requirements
  -> complexity_router
  -> pattern_selector
  -> researcher_subgraph
  -> architect
  -> planner
  -> critic
  -> persist_plan
  -> approval_interrupt
```

Implemented concepts:

- Orchestrator-worker style node sequence
- Pattern selection from Pattern KB
- Research from document RAG, Pattern KB, web placeholder, and LLM placeholder
- Architecture artifact
- Plan-and-execute task list
- Critic validation loop shape
- Approval request scaffold
