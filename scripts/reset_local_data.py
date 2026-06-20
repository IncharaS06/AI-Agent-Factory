import shutil
from pathlib import Path

PATHS_TO_REMOVE = [
    Path("data/app.sqlite"),
    Path("data/checkpoints.sqlite"),
    Path("data/chroma"),
    Path("data/projects"),
    Path("generated/graph_png_cache"),
]

PATHS_TO_CREATE = [
    Path("data/chroma"),
    Path("data/projects"),
    Path("generated/graph_png_cache"),
]


if __name__ == "__main__":
    for path in PATHS_TO_REMOVE:
        if path.is_dir():
            shutil.rmtree(path)
            print(f"Removed directory: {path}")
        elif path.exists():
            path.unlink()
            print(f"Removed file: {path}")
    for path in PATHS_TO_CREATE:
        path.mkdir(parents=True, exist_ok=True)
        keep = path / ".gitkeep"
        keep.touch(exist_ok=True)
        print(f"Created directory: {path}")
    print("Local runtime data reset complete.")
