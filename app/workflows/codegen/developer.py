from app.db.models import Task
from app.workflows.codegen.schemas import GeneratedFile, TaskCodegenResult


def develop_task(task: Task) -> TaskCodegenResult:
    safe_name = task.title.lower().replace(" ", "_").replace("/", "_")[:40]
    file_path = f"generated/{task.ordinal:03d}_{safe_name}.md"
    content = _render_task_markdown(task)
    return TaskCodegenResult(
        task_id=task.id,
        files=[GeneratedFile(path=file_path, content=content)],
        explanation=f"Generated implementation notes for {task.id}: {task.title}",
    )


def _render_task_markdown(task: Task) -> str:
    return "\n".join(
        [
            f"# {task.id}: {task.title}",
            "",
            "## Description",
            task.description,
            "",
            "## Target Files",
            *[f"- {path}" for path in task.target_files_json],
            "",
            "## Acceptance Criteria",
            *[f"- {criterion}" for criterion in task.acceptance_criteria_json],
            "",
            "## Pattern References",
            *[f"- {pattern}" for pattern in task.pattern_refs_json],
            "",
            "## Requirement References",
            *[f"- {requirement}" for requirement in task.requirement_refs_json],
            "",
        ],
    )
