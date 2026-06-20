from pathlib import Path

import pytest

from app.core.config import Settings
from app.core.errors import APIError
from app.services.filestore import FileStore


def make_settings(tmp_path: Path) -> Settings:
    return Settings(DATA_ROOT=str(tmp_path / "projects"))


def test_filestore_creates_project_directories(tmp_path: Path):
    store = FileStore(make_settings(tmp_path))

    root = store.ensure_project_dirs("project-1")

    assert root.exists()
    assert (root / "uploads").is_dir()
    assert (root / "documents").is_dir()
    assert (root / "runs").is_dir()
    assert (root / "graphs").is_dir()


def test_filestore_upload_path_is_project_scoped(tmp_path: Path):
    store = FileStore(make_settings(tmp_path))

    path = store.upload_path("project-1", "document-1", ".pdf")
    store.write_bytes(path, b"pdf bytes")

    assert path.read_bytes() == b"pdf bytes"
    assert "project-1" in path.as_posix()
    assert path.name == "document-1.pdf"


def test_filestore_run_artifact_read_write(tmp_path: Path):
    store = FileStore(make_settings(tmp_path))

    path = store.run_artifact_path("project-1", "run-1", "requirements.md")
    store.write_text(path, "# Requirements")

    assert store.read_text(path) == "# Requirements"
    assert store.project_relative_path("project-1", path) == "runs/run-1/requirements.md"


def test_filestore_workspace_path_allows_nested_files(tmp_path: Path):
    store = FileStore(make_settings(tmp_path))

    path = store.workspace_file_path("project-1", "run-1", "app/main.py")
    store.write_text(path, "print('hello')")

    assert path.exists()
    assert store.read_text(path) == "print('hello')"


@pytest.mark.parametrize(
    ("project_id", "run_id", "relative_path"),
    [
        ("../bad", "run-1", "app/main.py"),
        ("project-1", "../bad", "app/main.py"),
        ("project-1", "run-1", "../escape.py"),
        ("project-1", "run-1", "/absolute.py"),
    ],
)
def test_filestore_rejects_path_traversal(
    tmp_path: Path,
    project_id: str,
    run_id: str,
    relative_path: str,
):
    store = FileStore(make_settings(tmp_path))

    with pytest.raises(APIError) as exc_info:
        store.workspace_file_path(project_id, run_id, relative_path)

    assert exc_info.value.code == "unsafe_path"


def test_filestore_refuses_to_write_outside_data_root(tmp_path: Path):
    store = FileStore(make_settings(tmp_path))

    with pytest.raises(APIError) as exc_info:
        store.write_text(tmp_path / "outside.txt", "bad")

    assert exc_info.value.code == "unsafe_path"
