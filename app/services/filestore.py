from pathlib import Path

from app.core.config import Settings, get_settings
from app.core.errors import APIError
from app.utils.safe_paths import reject_unsafe_path_part, safe_join


class FileStore:
    """Project-scoped local filesystem storage.

    All methods require a project_id and ensure paths remain under:

        {DATA_ROOT}/{project_id}/...

    There is intentionally no global file namespace for project artifacts.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.data_root = Path(self.settings.data_root).resolve()
        self.data_root.mkdir(parents=True, exist_ok=True)

    def project_root(self, project_id: str) -> Path:
        reject_unsafe_path_part(project_id, label="project_id")
        root = safe_join(self.data_root, project_id)
        return root

    def ensure_project_dirs(self, project_id: str) -> Path:
        root = self.project_root(project_id)
        for child in ("uploads", "documents", "runs", "graphs"):
            safe_join(root, child).mkdir(parents=True, exist_ok=True)
        return root

    def uploads_dir(self, project_id: str) -> Path:
        directory = safe_join(self.project_root(project_id), "uploads")
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def documents_dir(self, project_id: str, document_id: str | None = None) -> Path:
        directory = safe_join(self.project_root(project_id), "documents")
        if document_id is not None:
            reject_unsafe_path_part(document_id, label="document_id")
            directory = safe_join(directory, document_id)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def runs_dir(self, project_id: str) -> Path:
        directory = safe_join(self.project_root(project_id), "runs")
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def run_root(self, project_id: str, run_id: str) -> Path:
        reject_unsafe_path_part(run_id, label="run_id")
        directory = safe_join(self.runs_dir(project_id), run_id)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def workspace_dir(self, project_id: str, run_id: str) -> Path:
        directory = safe_join(self.run_root(project_id, run_id), "workspace")
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def graphs_dir(self, project_id: str) -> Path:
        directory = safe_join(self.project_root(project_id), "graphs")
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def project_path(self, project_id: str, relative_path: str) -> Path:
        return safe_join(self.project_root(project_id), relative_path)

    def upload_path(self, project_id: str, document_id: str, extension: str) -> Path:
        reject_unsafe_path_part(document_id, label="document_id")
        clean_extension = extension.lstrip(".").lower()
        reject_unsafe_path_part(clean_extension, label="extension")
        return safe_join(self.uploads_dir(project_id), f"{document_id}.{clean_extension}")

    def document_artifact_path(self, project_id: str, document_id: str, filename: str) -> Path:
        reject_unsafe_path_part(filename, label="filename")
        return safe_join(self.documents_dir(project_id, document_id), filename)

    def run_artifact_path(self, project_id: str, run_id: str, filename: str) -> Path:
        reject_unsafe_path_part(filename, label="filename")
        return safe_join(self.run_root(project_id, run_id), filename)

    def workspace_file_path(self, project_id: str, run_id: str, relative_path: str) -> Path:
        if not relative_path or "\x00" in relative_path:
            raise APIError(code="unsafe_path", message="Unsafe workspace path", status_code=400)
        return safe_join(self.workspace_dir(project_id, run_id), relative_path)

    def write_bytes(self, path: Path, content: bytes) -> Path:
        self._assert_under_data_root(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def write_text(self, path: Path, content: str) -> Path:
        self._assert_under_data_root(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def read_bytes(self, path: Path) -> bytes:
        self._assert_under_data_root(path)
        return path.read_bytes()

    def read_text(self, path: Path) -> str:
        self._assert_under_data_root(path)
        return path.read_text(encoding="utf-8")

    def project_relative_path(self, project_id: str, path: Path) -> str:
        root = self.project_root(project_id)
        resolved_path = path.resolve()
        try:
            return resolved_path.relative_to(root).as_posix()
        except ValueError as exc:
            raise APIError(
                code="unsafe_path",
                message="Path is outside project root",
                status_code=400,
            ) from exc

    def _assert_under_data_root(self, path: Path) -> None:
        resolved_path = path.resolve()
        try:
            resolved_path.relative_to(self.data_root)
        except ValueError as exc:
            raise APIError(
                code="unsafe_path",
                message="Path is outside storage root",
                status_code=400,
            ) from exc
