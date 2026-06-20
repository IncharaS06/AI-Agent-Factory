from pathlib import Path

from app.core.errors import APIError


def reject_unsafe_path_part(value: str, *, label: str = "path") -> None:
    """Reject path segments that could escape a project-scoped directory."""
    if not value or value in {".", ".."}:
        raise APIError(code="unsafe_path", message=f"Unsafe {label}", status_code=400)
    if "\x00" in value:
        raise APIError(code="unsafe_path", message=f"Unsafe {label}", status_code=400)
    if "/" in value or "\\" in value:
        raise APIError(code="unsafe_path", message=f"Unsafe {label}", status_code=400)
    if ":" in value:
        raise APIError(code="unsafe_path", message=f"Unsafe {label}", status_code=400)


def safe_join(base_dir: Path, *parts: str | Path) -> Path:
    """Join path parts and guarantee the result stays inside base_dir.

    The function works for files that may not exist yet by resolving parents
    without requiring strict existence.
    """
    base_resolved = base_dir.resolve()
    candidate = base_resolved

    for raw_part in parts:
        part = Path(raw_part)
        if part.is_absolute():
            raise APIError(
                code="unsafe_path",
                message="Absolute paths are not allowed",
                status_code=400,
            )
        if any(segment in {"", ".", ".."} for segment in part.parts):
            raise APIError(code="unsafe_path", message="Unsafe relative path", status_code=400)
        if any("\x00" in segment for segment in part.parts):
            raise APIError(code="unsafe_path", message="Unsafe relative path", status_code=400)
        candidate = candidate / part

    resolved_candidate = candidate.resolve()
    try:
        resolved_candidate.relative_to(base_resolved)
    except ValueError as exc:
        raise APIError(
            code="unsafe_path",
            message="Path escapes storage root",
            status_code=400,
        ) from exc

    return resolved_candidate
