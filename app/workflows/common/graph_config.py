def workflow_thread_id(project_id: str, run_id: str) -> str:
    return f"{project_id}:{run_id}"


def workflow_config(project_id: str, run_id: str) -> dict:
    return {"configurable": {"thread_id": workflow_thread_id(project_id, run_id)}}
