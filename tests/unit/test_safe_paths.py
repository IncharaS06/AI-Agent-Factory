from pathlib import Path

import pytest

from app.core.errors import APIError
from app.utils.safe_paths import reject_unsafe_path_part, safe_join


def test_safe_join_allows_nested_relative_path(tmp_path: Path):
    result = safe_join(tmp_path, "project", "runs", "run-1", "artifact.json")

    assert result == (tmp_path / "project" / "runs" / "run-1" / "artifact.json").resolve()


@pytest.mark.parametrize("part", ["..", "../escape", "/absolute/path"])
def test_safe_join_rejects_unsafe_paths(tmp_path: Path, part: str):
    with pytest.raises(APIError) as exc_info:
        safe_join(tmp_path, part)

    assert exc_info.value.code == "unsafe_path"


@pytest.mark.parametrize("part", ["", ".", "..", "a/b", "a\\b", "C:drive"])
def test_reject_unsafe_path_part(part: str):
    with pytest.raises(APIError) as exc_info:
        reject_unsafe_path_part(part)

    assert exc_info.value.code == "unsafe_path"
