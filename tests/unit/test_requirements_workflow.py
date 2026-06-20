import uuid
from pathlib import Path


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "requirements-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_project(client, headers: dict[str, str]) -> dict:
    response = client.post(
        "/projects",
        json={"name": f"Requirements Project {uuid.uuid4()}"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_requirements_doc(client, project_id: str, headers: dict[str, str]) -> dict:
    content = b"""# Goals
Build a backend-only agent factory.
# Functional Requirements
- Requirement: Upload documents.
- Requirement: Search agentic patterns.
# Non-Functional Requirements
- Requirement: Use JWT authentication.
# Constraints
- No frontend.
"""
    response = client.post(
        f"/projects/{project_id}/documents",
        data={"kind": "BRD"},
        files={"file": ("brd.md", content, "text/markdown")},
        headers=headers,
    )
    assert response.status_code == 202
    return response.json()


def test_requirements_workflow_creates_artifacts_and_approval_request(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    document = upload_requirements_doc(client, project["id"], headers)

    response = client.post(
        f"/projects/{project['id']}/workflows/requirements",
        json={"input": {"document_ids": [document["id"]]}},
        headers=headers,
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]

    run_response = client.get(f"/projects/{project['id']}/runs/{run_id}", headers=headers)
    assert run_response.status_code == 200
    run = run_response.json()
    assert run["status"] == "awaiting_approval"
    assert "requirements" in run["output_json"]
    assert run["output_json"]["requirements"]["functional_requirements"]

    project_root = Path("data/projects") / project["id"] / "runs" / run_id
    assert (project_root / "requirements.md").exists()
    assert (project_root / "requirements.json").exists()

    events_response = client.get(
        f"/projects/{project['id']}/runs/{run_id}/events?replay_only=true",
        headers=headers,
    )
    assert "node_started" in events_response.text
    assert "approval_requested" in events_response.text


def test_requirements_workflow_pauses_for_clarification_without_documents(client):
    headers = auth_headers(client)
    project = create_project(client, headers)

    response = client.post(
        f"/projects/{project['id']}/workflows/requirements",
        json={"input": {"document_ids": []}},
        headers=headers,
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    run = client.get(f"/projects/{project['id']}/runs/{run_id}", headers=headers).json()
    assert run["status"] == "paused"

    events_response = client.get(
        f"/projects/{project['id']}/runs/{run_id}/events?replay_only=true",
        headers=headers,
    )
    assert "clarification_requested" in events_response.text
