import uuid


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "run-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_project(client, headers: dict[str, str]) -> dict:
    response = client.post(
        "/projects",
        json={"name": f"Run Project {uuid.uuid4()}"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def trigger_requirements(client, project_id: str, auth_header: dict[str, str], **kwargs):
    return client.post(
        f"/projects/{project_id}/workflows/requirements",
        json={"input": {"document_ids": []}},
        headers={**auth_header, **kwargs.pop("headers", {})},
    )


def test_trigger_workflow_creates_run_and_event(client):
    headers = auth_headers(client)
    project = create_project(client, headers)

    response = trigger_requirements(client, project["id"], headers)

    assert response.status_code == 202
    body = response.json()
    assert body["workflow_name"] == "requirements"
    assert body["status"] == "queued"
    assert response.headers["location"] == body["run_url"]

    run_response = client.get(body["run_url"], headers=headers)
    assert run_response.status_code == 200
    assert run_response.json()["id"] == body["run_id"]

    events_response = client.get(f"{body['events_url']}?replay_only=true", headers=headers)
    assert events_response.status_code == 200
    assert "run_created" in events_response.text


def test_idempotency_key_returns_existing_run(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    idem_headers = {"Idempotency-Key": str(uuid.uuid4())}

    first = trigger_requirements(client, project["id"], headers, headers=idem_headers)
    second = trigger_requirements(client, project["id"], headers, headers=idem_headers)

    assert first.status_code == 202
    assert second.status_code == 202
    assert first.json()["run_id"] == second.json()["run_id"]


def test_active_run_blocks_new_workflow_for_same_project(client):
    headers = auth_headers(client)
    project = create_project(client, headers)

    first = trigger_requirements(client, project["id"], headers)
    second = client.post(
        f"/projects/{project['id']}/workflows/planning",
        json={"input": {}},
        headers=headers,
    )

    assert first.status_code == 202
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "active_run_exists"


def test_list_runs_is_project_scoped(client):
    owner_headers = auth_headers(client, "run-owner")
    other_headers = auth_headers(client, "run-other")
    owner_project = create_project(client, owner_headers)
    other_project = create_project(client, other_headers)

    owner_run = trigger_requirements(client, owner_project["id"], owner_headers).json()
    trigger_requirements(client, other_project["id"], other_headers)

    response = client.get(f"/projects/{owner_project['id']}/runs", headers=owner_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == owner_run["run_id"]


def test_approve_run_marks_completed_and_allows_next_run(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    run = trigger_requirements(client, project["id"], headers).json()

    approve_response = client.post(
        f"/projects/{project['id']}/runs/{run['run_id']}/approve",
        headers=headers,
    )
    next_response = client.post(
        f"/projects/{project['id']}/workflows/planning",
        json={"input": {}},
        headers=headers,
    )

    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "completed"
    assert next_response.status_code == 202


def test_reject_then_resume_run(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    run = trigger_requirements(client, project["id"], headers).json()

    reject_response = client.post(
        f"/projects/{project['id']}/runs/{run['run_id']}/reject",
        json={"feedback": "Need more detail"},
        headers=headers,
    )
    resume_response = client.post(
        f"/projects/{project['id']}/runs/{run['run_id']}/resume",
        headers=headers,
    )

    assert reject_response.status_code == 200
    assert reject_response.json()["status"] == "paused"
    assert resume_response.status_code == 200
    assert resume_response.json()["status"] == "queued"
