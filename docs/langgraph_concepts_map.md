# LangGraph Concepts Map

This file maps required concepts to implementation locations as they are added.

## Current Infrastructure

| Concept | File / Function |
|---|---|
| SQLite checkpoint factory | `app/workflows/common/checkpointer.py:get_sqlite_checkpointer` |
| Graph thread config | `app/workflows/common/graph_config.py:workflow_config` |
| Node hooks | `app/workflows/common/hooks.py:with_node_hooks` |
| Token tracing | `app/services/usage_tracer.py:TokenTracer` |
| Usage persistence | `app/db/repositories/usage.py:UsageRepository` |
| Tool error handling | `app/workflows/common/tool_nodes.py:safe_tool_result` |
| ToolNode factory | `app/workflows/common/tool_nodes.py:create_tool_node` |
| Graph PNG endpoint | `app/api/workflow_graphs.py:get_workflow_graph_png` |

## Workflow Concepts To Be Filled In Later

| Concept | Planned Location |
|---|---|
| Requirements StateGraph | `app/workflows/requirements/graph.py:build_requirements_graph` |
| Planning StateGraph | `app/workflows/planning/graph.py` |
| Codegen StateGraph | `app/workflows/codegen/graph.py` |
| Planning researcher subgraph | `app/workflows/planning/researcher_subgraph.py` |
| Codegen dynamic task subgraph | `app/workflows/codegen/task_subgraph_factory.py` |
| HITL interrupt resume | `app/workflows/common/interrupts.py` |


## Requirements Workflow Implemented

| Concept | File / Function |
|---|---|
| Requirements state schema with reducers | `app/workflows/requirements/state.py:RequirementsState` |
| Requirements graph shape | `app/workflows/requirements/graph.py:build_requirements_graph` |
| Conditional clarification route | `app/workflows/requirements/nodes.py:needs_clarification` |
| Reflection/self-critique | `app/workflows/requirements/nodes.py:self_critique_gap_analysis_node` |
| Artifact rendering | `app/workflows/requirements/artifact_renderer.py` |
| Requirements runner | `app/workflows/requirements/runner.py:run_requirements_workflow` |

## Planning Workflow Implemented

| Concept | File / Function |
|---|---|
| Planning state schema with reducers | `app/workflows/planning/state.py:PlanningState` |
| Planning graph shape | `app/workflows/planning/graph.py:build_planning_graph` |
| Complexity routing | `app/workflows/planning/nodes.py:route_complexity_node` |
| Pattern selector | `app/workflows/planning/nodes.py:select_patterns_node` |
| Researcher subgraph placeholder | `app/workflows/planning/nodes.py:research_node` |
| Architect agent | `app/workflows/planning/nodes.py:architect_node` |
| Planner agent | `app/workflows/planning/nodes.py:planner_node` |
| Critic loop condition | `app/workflows/planning/nodes.py:critic_passed` |
| Task endpoints | `app/api/tasks.py` |
| Research endpoint | `app/api/research.py` |

## Code Generation Workflow Implemented

| Concept | File / Function |
|---|---|
| Codegen state schema | `app/workflows/codegen/state.py:CodegenState` |
| Codegen graph shape | `app/workflows/codegen/graph.py:build_codegen_graph` |
| Developer scaffold | `app/workflows/codegen/developer.py:develop_task` |
| Reviewer scaffold | `app/workflows/codegen/reviewers.py:review_generated_files` |
| Workspace writer | `app/workflows/codegen/artifact_writer.py:write_generated_files` |
| Bundle builder | `app/workflows/codegen/bundle_builder.py:build_bundle` |
| Artifact download | `app/api/artifacts.py:download_run_artifact` |
