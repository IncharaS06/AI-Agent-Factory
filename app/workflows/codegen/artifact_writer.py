from app.services.filestore import FileStore
from app.workflows.codegen.schemas import GeneratedFile


def write_generated_files(
    *,
    project_id: str,
    run_id: str,
    files: list[GeneratedFile],
    store: FileStore | None = None,
) -> list[str]:
    store = store or FileStore()
    written: list[str] = []
    for file in files:
        path = store.workspace_file_path(project_id, run_id, file.path)
        store.write_text(path, file.content)
        written.append(store.project_relative_path(project_id, path))
    return written
