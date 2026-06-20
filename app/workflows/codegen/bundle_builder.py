import zipfile
from pathlib import Path

from app.services.filestore import FileStore
from app.workflows.codegen.schemas import BundleManifest


def build_bundle(
    *,
    project_id: str,
    run_id: str,
    planning_run_id: str,
    files_by_task: dict[str, list[str]],
    store: FileStore | None = None,
) -> dict[str, str | int]:
    store = store or FileStore()
    manifest = BundleManifest(
        run_id=run_id,
        planning_run_id=planning_run_id,
        files_by_task=files_by_task,
    )
    manifest_path = store.run_artifact_path(project_id, run_id, "MANIFEST.json")
    store.write_text(manifest_path, manifest.model_dump_json(indent=2))

    bundle_path = store.run_artifact_path(project_id, run_id, "bundle.zip")
    workspace_dir = store.workspace_dir(project_id, run_id)
    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(manifest_path, arcname="MANIFEST.json")
        for path in _iter_files(workspace_dir):
            archive.write(path, arcname=path.relative_to(workspace_dir).as_posix())

    return {
        "bundle_path": store.project_relative_path(project_id, bundle_path),
        "manifest_path": store.project_relative_path(project_id, manifest_path),
        "size_bytes": bundle_path.stat().st_size,
    }


def _iter_files(root: Path):
    for path in root.rglob("*"):
        if path.is_file():
            yield path
