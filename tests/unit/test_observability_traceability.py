import uuid


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "observability-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_project(client, headers: dict[str, str]) -> dict:
    response = client.post(
        "/projects",
        json={"name": f"Trace Project {uuid.uuid4()}"},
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
        files={"file": ("trace_brd.md", content, "text/markdown")},
        headers=headers,
    )
    assert response.status_code == 202
    return response.json()


def run_full_pipeline_to_codegen(
    client,
    project_id: str,
    document_id: str,
    headers: dict[str, str],
):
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
    client.post(f"/projects/{project_id}/runs/{planning_run['run_id']}/approve", headers=headers)
    codegen_run = client.post(
        f"/projects/{project_id}/workflows/codegen",
        json={"input": {}},
        headers=headers,
    ).json()
    return requirements_run, planning_run, codegen_run


def test_usage_endpoint_returns_node_breakdown(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    document = upload_document(client, project["id"], headers)
    _requirements_run, planning_run, _codegen_run = run_full_pipeline_to_codegen(
        client,
        project["id"],
        document["id"],
        headers,
    )

    response = client.get(
        f"/projects/{project['id']}/runs/{planning_run['run_id']}/usage",
        headers=headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["run_id"] == planning_run["run_id"]
    assert body["records"]
    assert body["by_node"]
    assert body["total_tokens"] >= 0


def test_traceability_endpoint_maps_docs_requirements_patterns_tasks_and_files(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    document = upload_document(client, project["id"], headers)
    _requirements_run, _planning_run, _codegen_run = run_full_pipeline_to_codegen(
        client,
        project["id"],
        document["id"],
        headers,
    )

    response = client.get(f"/projects/{project['id']}/traceability", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["project_id"] == project["id"]
    assert body["document_sections_to_requirements"]
    assert body["requirements_to_patterns"]
    assert body["requirements_to_tasks"]
    assert body["tasks_to_files"]
