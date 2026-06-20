import uuid
import zipfile
from pathlib import Path


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "codegen-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_project(client, headers: dict[str, str]) -> dict:
    response = client.post(
        "/projects",
        json={"name": f"Codegen Project {uuid.uuid4()}"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_document(client, project_id: str, headers: dict[str, str]) -> dict:
    content = b"""# Goals
Build an AI agent factory.
# Functional Requirements
- Requirement: Upload documents.
- Requirement: Select patterns.
- Requirement: Generate a code bundle.
# Non-Functional Requirements
- Requirement: Use JWT authentication.
"""
    response = client.post(
        f"/projects/{project_id}/documents",
        data={"kind": "BRD"},
        files={"file": ("codegen_brd.md", content, "text/markdown")},
        headers=headers,
    )
    assert response.status_code == 202
    return response.json()


def prepare_approved_plan(
    client,
    project_id: str,
    document_id: str,
    headers: dict[str, str],
) -> dict:
    requirements_run = client.post(
        f"/projects/{project_id}/workflows/requirements",
        json={"input": {"document_ids": [document_id]}},
        headers=headers,
    ).json()
    client.post(
        f"/projects/{project_id}/runs/{requirements_run['run_id']}/approve",
        headers=headers,
    )
    planning_run = client.post(
        f"/projects/{project_id}/workflows/planning",
        json={"input": {}},
        headers=headers,
    ).json()
    approval = client.post(
        f"/projects/{project_id}/runs/{planning_run['run_id']}/approve",
        headers=headers,
    )
    assert approval.status_code == 200
    return planning_run


def test_codegen_workflow_creates_workspace_bundle_and_artifact(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    document = upload_document(client, project["id"], headers)
    planning_run = prepare_approved_plan(client, project["id"], document["id"], headers)

    response = client.post(
        f"/projects/{project['id']}/workflows/codegen",
        json={"input": {}},
        headers=headers,
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    run = client.get(f"/projects/{project['id']}/runs/{run_id}", headers=headers).json()
    assert run["status"] == "awaiting_approval"
    assert run["output_json"]["planning_run_id"] == planning_run["run_id"]
    assert run["output_json"]["task_results"]
    assert run["output_json"]["reviewer_reports"]

    run_root = Path("data/projects") / project["id"] / "runs" / run_id
    bundle_path = run_root / "bundle.zip"
    manifest_path = run_root / "MANIFEST.json"
    assert bundle_path.exists()
    assert manifest_path.exists()

    with zipfile.ZipFile(bundle_path) as archive:
        names = set(archive.namelist())
    assert "MANIFEST.json" in names
    assert any(name.startswith("generated/") for name in names)

    artifact_response = client.get(
        f"/projects/{project['id']}/runs/{run_id}/artifacts",
        headers=headers,
    )
    assert artifact_response.status_code == 200
    assert artifact_response.headers["content-type"] == "application/zip"
    assert artifact_response.content.startswith(b"PK")

    tasks_response = client.get(
        f"/projects/{project['id']}/runs/{planning_run['run_id']}/tasks",
        headers=headers,
    )
    assert all(task["status"] == "completed" for task in tasks_response.json()["items"])
    assert all(task["generated_files"] for task in tasks_response.json()["items"])


def test_codegen_requires_approved_planning_run(client):
    headers = auth_headers(client)
    project = create_project(client, headers)

    response = client.post(
        f"/projects/{project['id']}/workflows/codegen",
        json={"input": {}},
        headers=headers,
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    run = client.get(f"/projects/{project['id']}/runs/{run_id}", headers=headers).json()
    assert run["status"] == "failed"
    assert "No approved planning run found" in run["last_error"]
