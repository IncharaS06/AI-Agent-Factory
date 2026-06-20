import uuid
from pathlib import Path


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "planning-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_project(client, headers: dict[str, str]) -> dict:
    response = client.post(
        "/projects",
        json={"name": f"Planning Project {uuid.uuid4()}"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_document(client, project_id: str, headers: dict[str, str]) -> dict:
    content = b"""# Goals
Build an AI agent factory.
# Functional Requirements
- Requirement: Upload documents.
- Requirement: Select agentic patterns.
- Requirement: Generate code tasks.
# Non-Functional Requirements
- Requirement: Use JWT authentication.
- Requirement: Use project-scoped RAG.
"""
    response = client.post(
        f"/projects/{project_id}/documents",
        data={"kind": "BRD"},
        files={"file": ("planning_brd.md", content, "text/markdown")},
        headers=headers,
    )
    assert response.status_code == 202
    return response.json()


def approved_requirements_run(
    client,
    project_id: str,
    document_id: str,
    headers: dict[str, str],
) -> dict:
    response = client.post(
        f"/projects/{project_id}/workflows/requirements",
        json={"input": {"document_ids": [document_id]}},
        headers=headers,
    )
    assert response.status_code == 202
    run = response.json()
    approve_response = client.post(
        f"/projects/{project_id}/runs/{run['run_id']}/approve",
        headers=headers,
    )
    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "completed"
    return run


def test_planning_workflow_creates_plan_tasks_research_and_artifacts(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    document = upload_document(client, project["id"], headers)
    approved_requirements_run(client, project["id"], document["id"], headers)

    response = client.post(
        f"/projects/{project['id']}/workflows/planning",
        json={"input": {}},
        headers=headers,
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    run = client.get(f"/projects/{project['id']}/runs/{run_id}", headers=headers).json()
    assert run["status"] == "awaiting_approval"
    assert run["output_json"]["selected_patterns"]
    assert run["output_json"]["architecture"]
    assert run["output_json"]["critic_report"]["passed"] is True

    tasks_response = client.get(f"/projects/{project['id']}/runs/{run_id}/tasks", headers=headers)
    assert tasks_response.status_code == 200
    tasks = tasks_response.json()
    assert tasks["total"] == 3
    assert tasks["items"][0]["dependencies"] == []
    assert tasks["items"][1]["dependencies"] == [tasks["items"][0]["id"]]

    research_response = client.get(
        f"/projects/{project['id']}/runs/{run_id}/research",
        headers=headers,
    )
    assert research_response.status_code == 200
    research = research_response.json()
    assert research["total"] >= 2
    assert {item["source_kind"] for item in research["items"]} >= {"kb", "web", "llm"}

    run_root = Path("data/projects") / project["id"] / "runs" / run_id
    assert (run_root / "architecture.md").exists()
    assert (run_root / "task_list.json").exists()


def test_task_patch_validates_no_forward_dependencies(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    document = upload_document(client, project["id"], headers)
    approved_requirements_run(client, project["id"], document["id"], headers)
    run = client.post(
        f"/projects/{project['id']}/workflows/planning",
        json={"input": {}},
        headers=headers,
    ).json()
    tasks_response = client.get(
        f"/projects/{project['id']}/runs/{run['run_id']}/tasks",
        headers=headers,
    )
    tasks = tasks_response.json()["items"]

    response = client.patch(
        f"/projects/{project['id']}/runs/{run['run_id']}/tasks/{tasks[0]['id']}",
        json={"dependencies": [tasks[1]["id"]]},
        headers=headers,
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_task_dependencies"
