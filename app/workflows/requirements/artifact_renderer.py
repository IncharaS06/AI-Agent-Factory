import json

from app.services.filestore import FileStore
from app.workflows.requirements.schemas import RequirementsArtifact


def render_requirements_markdown(requirements: RequirementsArtifact) -> str:
    lines: list[str] = ["# Requirements Document", ""]
    _extend_section(lines, "Goals", requirements.goals)
    _extend_section(lines, "Personas", requirements.personas)
    _extend_requirements(lines, "Functional Requirements", requirements.functional_requirements)
    _extend_requirements(
        lines,
        "Non-Functional Requirements",
        requirements.non_functional_requirements,
    )
    _extend_section(lines, "Constraints", requirements.constraints)
    _extend_section(lines, "Out-of-Scope", requirements.out_of_scope)
    _extend_section(lines, "Open Questions", requirements.open_questions)
    return "\n".join(lines).strip() + "\n"


def write_requirements_artifacts(
    *,
    project_id: str,
    run_id: str,
    requirements: RequirementsArtifact,
    store: FileStore | None = None,
) -> dict[str, str]:
    store = store or FileStore()
    markdown = render_requirements_markdown(requirements)
    json_payload = requirements.model_dump(mode="json")

    md_path = store.run_artifact_path(project_id, run_id, "requirements.md")
    json_path = store.run_artifact_path(project_id, run_id, "requirements.json")
    store.write_text(md_path, markdown)
    store.write_text(json_path, json.dumps(json_payload, indent=2))

    return {
        "requirements_md": store.project_relative_path(project_id, md_path),
        "requirements_json": store.project_relative_path(project_id, json_path),
    }


def _extend_section(lines: list[str], title: str, items: list[str]) -> None:
    lines.extend([f"## {title}", ""])
    if not items:
        lines.extend(["- None identified", ""])
        return
    lines.extend([f"- {item}" for item in items])
    lines.append("")


def _extend_requirements(lines: list[str], title: str, items) -> None:
    lines.extend([f"## {title}", ""])
    if not items:
        lines.extend(["- None identified", ""])
        return
    for item in items:
        source_refs = ", ".join(item.source_section_ids) or "unknown-source"
        lines.append(f"- **{item.id}** {item.text} _(source: {source_refs})_")
    lines.append("")
