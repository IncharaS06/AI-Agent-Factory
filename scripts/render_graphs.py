import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.workflows.common.graph_visualization import VALID_WORKFLOW_NAMES, render_graph_png

if __name__ == "__main__":
    for workflow_name in sorted(VALID_WORKFLOW_NAMES):
        path = render_graph_png(workflow_name)
        print(f"Rendered {workflow_name}: {path}")
