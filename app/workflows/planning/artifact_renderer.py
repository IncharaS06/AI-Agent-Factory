import json

from app.services.filestore import FileStore
from app.workflows.planning.schemas import (
    ArchitectureArtifact,
    PlannedTask,
    ResearchFinding,
    SelectedPattern,
)


def render_selected_patterns(patterns: list[SelectedPattern]) -> str:
    lines = ["# Selected Agentic Design Patterns", ""]
    for pattern in patterns:
        lines.extend(
            [
                f"## {pattern.name}",
                "",
                pattern.rationale,
                "",
                f"Requirements: {', '.join(pattern.requirement_refs) or 'general'}",
                f"Citations: {', '.join(pattern.citations)}",
                "",
            ],
        )
    return "\n".join(lines).strip() + "\n"


def render_architecture(architecture: ArchitectureArtifact) -> str:
    lines = ["# Architecture", ""]
    sections = {
        "Components": architecture.components,
        "Data Flow": architecture.data_flow,
        "Agent Topology": architecture.agent_topology,
        "Tool Inventory": architecture.tool_inventory,
        "Deployment Considerations": architecture.deployment_considerations,
        "Risks": architecture.risks,
        "Selected Patterns": architecture.selected_patterns,
    }
    for title, items in sections.items():
        lines.extend([f"## {title}", ""])
        lines.extend([f"- {item}" for item in items] or ["- None identified"])
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_task_list(tasks: list[PlannedTask]) -> str:
    lines = ["# Code-Ready Task List", ""]
    for task in tasks:
        lines.extend(
            [
                f"## {task.id}: {task.title}",
                "",
                task.description,
                "",
                f"Target files: {', '.join(task.target_files)}",
                f"Dependencies: {', '.join(task.dependencies) or 'none'}",
                f"Patterns: {', '.join(task.pattern_refs) or 'none'}",
                f"Requirements: {', '.join(task.requirement_refs) or 'none'}",
                "",
                "Acceptance criteria:",
            ],
        )
        lines.extend([f"- {criterion}" for criterion in task.acceptance_criteria])
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def write_planning_artifacts(
    *,
    project_id: str,
    run_id: str,
    selected_patterns: list[SelectedPattern],
    findings: list[ResearchFinding],
    architecture: ArchitectureArtifact,
    tasks: list[PlannedTask],
    store: FileStore | None = None,
) -> dict[str, str]:
    store = store or FileStore()
    artifacts = {
        "selected_patterns.md": render_selected_patterns(selected_patterns),
        "architecture.md": render_architecture(architecture),
        "task_list.md": render_task_list(tasks),
        "selected_patterns.json": json.dumps([p.model_dump() for p in selected_patterns], indent=2),
        "research_log.json": json.dumps([f.model_dump() for f in findings], indent=2),
        "architecture.json": architecture.model_dump_json(indent=2),
        "task_list.json": json.dumps([task.model_dump() for task in tasks], indent=2),
    }
    paths: dict[str, str] = {}
    for filename, content in artifacts.items():
        path = store.run_artifact_path(project_id, run_id, filename)
        store.write_text(path, content)
        paths[filename] = store.project_relative_path(project_id, path)
    return paths
